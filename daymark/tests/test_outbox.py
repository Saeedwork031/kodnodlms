from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.commands import enqueue, stable_id
from daymark.core.context import authorize
from daymark.jobs.outbox import deliver
from daymark.tests.fixtures import school_fixtures


class TestOutbox(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)

    def event(self, campus=None, key=None):
        campus = campus or self.school["campus"]
        key = key or str(uuid4())
        access = authorize(campus)
        enqueue(
            access,
            "test.event",
            key,
            {"recipients": [access.user], "title": "A local update", "body": "Synthetic event"},
        )
        return stable_id(campus, key)

    def test_delivery_retry_creates_one_notification(self):
        name = self.event()
        self.assertTrue(deliver(name))
        self.assertFalse(deliver(name))
        self.assertEqual(
            frappe.db.count("Daymark Notification", {"campus": self.school["campus"]}), 1
        )
        self.assertEqual(frappe.db.get_value("Daymark Outbox", name, "state"), "Delivered")

    def test_campus_event_identifiers_do_not_collide(self):
        one = self.event(key="same-key")
        two = self.event(self.school["other_campus"], key="same-key")
        self.assertTrue(deliver(one))
        self.assertTrue(deliver(two))
        self.assertNotEqual(one, two)

    def test_failure_rolls_back_notifications_and_keeps_business_event(self):
        name = self.event()
        with patch(
            "daymark.jobs.outbox.insert_owned",
            side_effect=RuntimeError("sensitive payload must not be stored"),
        ):
            self.assertFalse(deliver(name))
        doc = frappe.get_doc("Daymark Outbox", name)
        self.assertEqual(doc.state, "Failed")
        self.assertEqual(doc.attempts, 1)
        self.assertNotIn("sensitive payload", doc.last_error)
        self.assertEqual(
            frappe.db.count("Daymark Notification", {"campus": self.school["campus"]}), 0
        )
        frappe.db.set_value("Daymark Outbox", name, "next_attempt", None)
        self.assertTrue(deliver(name))

    def test_revoked_recipient_is_skipped(self):
        name = self.event()
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.school["owner"]},
            "active",
            0,
        )
        self.assertTrue(deliver(name))
        self.assertEqual(
            frappe.db.count("Daymark Notification", {"campus": self.school["campus"]}), 0
        )

    def test_preferences_read_state_and_role_revocation_are_enforced(self):
        from daymark.core.errors import DomainError
        from daymark.notifications.schemas import PreferenceCommand, ReadCommand
        from daymark.notifications.services import mark_read, notices, preferences

        access = authorize(self.school["campus"])
        preferences(
            PreferenceCommand(
                campus=access.campus,
                idempotency_key=str(uuid4()),
                muted_topics=["attendance.saved"],
            )
        )
        key = str(uuid4())
        enqueue(
            access,
            "attendance.saved",
            key,
            {"recipients": [access.user], "title": "Optional register update"},
        )
        event = stable_id(access.campus, key)
        self.assertTrue(deliver(event))
        self.assertEqual(
            frappe.db.get_value("Daymark Outbox", event, ["delivered_count", "suppressed_count"]),
            (0, 1),
        )
        key = str(uuid4())
        enqueue(
            access,
            "accounting.requested",
            key,
            {
                "recipients": [access.user],
                "required_roles": ["Owner", "Principal"],
                "title": "Independent review required",
            },
        )
        self.assertTrue(deliver(stable_id(access.campus, key)))
        notice = notices(access.campus)[0]
        data = ReadCommand(
            campus=access.campus, idempotency_key=str(uuid4()), notification=notice.name
        )
        self.assertTrue(mark_read(data)["read"])
        self.assertTrue(notices(access.campus)[0].read)
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            mark_read(data.model_copy(update={"idempotency_key": str(uuid4())}))
        frappe.set_user(access.user)
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": access.campus, "user": access.user},
            "school_role",
            "Teacher",
        )
        self.assertEqual(notices(access.campus), [])
        with self.assertRaises(DomainError):
            mark_read(data.model_copy(update={"idempotency_key": str(uuid4())}))

    def test_absence_targets_verified_guardian_once_and_revocation_hides_notice(self):
        from daymark.attendance.schemas import RegisterCommand
        from daymark.attendance.services import get_register, submit
        from daymark.core.documents import insert_owned
        from daymark.notifications.services import notices, workspace
        from daymark.tests.fixtures import user

        campus = self.school["campus"]
        guardian = user(f"guardian-notice-{uuid4().hex[:8]}@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {"campus": campus, "user": guardian, "school_role": "Guardian", "active": 1},
        )
        register = get_register(campus, self.school["school_class"], self.school["day"])
        student = register["entries"][0]["student"]
        link = insert_owned(
            "Daymark Guardian Link",
            {
                "campus": campus,
                "guardian_user": guardian,
                "student": student,
                "verified": 1,
                "verified_by": self.school["owner"],
            },
        )
        command = RegisterCommand(
            campus=campus,
            idempotency_key=str(uuid4()),
            school_class=self.school["school_class"],
            school_date=self.school["day"],
            entries=[
                {
                    "student": r["student"],
                    "attendance": "Absent-unexcused" if r["student"] == student else "Present",
                }
                for r in register["entries"]
            ],
        )
        self.assertEqual(submit(command), submit(command))
        events = frappe.get_all(
            "Daymark Outbox",
            filters={"campus": campus, "topic": "attendance.absence"},
            pluck="name",
        )
        self.assertEqual(len(events), 1)
        self.assertTrue(deliver(events[0]))
        self.assertFalse(deliver(events[0]))
        frappe.set_user(guardian)
        self.assertEqual(len(notices(campus)), 1)
        self.assertEqual(workspace(campus)["approvals"], [])
        self.assertTrue(
            all(
                value == "Not configured"
                for value in workspace(campus)["external_channels"].values()
            )
        )
        frappe.db.set_value("Daymark Guardian Link", link.name, "verified", 0)
        self.assertEqual(notices(campus), [])
