from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.api.v1.school import overview
from daymark.attendance.schemas import RegisterCommand
from daymark.attendance.services import get_register, submit
from daymark.core.context import authorize
from daymark.core.errors import DomainError
from daymark.students.services import class_roster
from daymark.tests.fixtures import school_fixtures


class TestAttendance(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        rows = class_roster(
            authorize(self.school["campus"], "attendance"),
            self.school["school_class"],
            self.school["day"],
        )
        self.data = RegisterCommand(
            campus=self.school["campus"],
            school_class=self.school["school_class"],
            school_date=self.school["day"],
            idempotency_key=str(uuid4()),
            expected_revision=0,
            entries=[
                {
                    "student": row["student"],
                    "attendance": "Present" if i < 7 else "Absent-unexcused",
                }
                for i, row in enumerate(rows)
            ],
        )

    def test_submit_persists_native_records_and_dashboard(self):
        before = overview(self.data.campus, str(self.data.school_date))["data"]
        self.assertIsNone(before["attendance"])
        result = submit(self.data)
        self.assertEqual((result["totals"]["present"], result["totals"]["absent"]), (7, 1))
        self.assertEqual(
            frappe.db.count(
                "Student Attendance", {"custom_daymark_campus": self.data.campus, "docstatus": 1}
            ),
            8,
        )
        self.assertEqual(
            get_register(self.data.campus, self.data.school_class, self.data.school_date)[
                "revision"
            ],
            1,
        )
        self.assertEqual(
            overview(self.data.campus, str(self.data.school_date))["data"]["attendance"]["present"],
            7,
        )

    def test_lost_response_retry_has_one_effect(self):
        first = submit(self.data)
        second = submit(self.data)
        self.assertEqual(first, second)
        self.assertEqual(frappe.db.count("Daymark Register", {"campus": self.data.campus}), 1)
        self.assertEqual(
            frappe.db.count(
                "Daymark Audit Event",
                {"campus": self.data.campus, "action": "attendance.submitted"},
            ),
            1,
        )
        self.assertEqual(frappe.db.count("Daymark Outbox", {"campus": self.data.campus}), 1)

    def test_key_reuse_with_changed_input_is_conflict(self):
        submit(self.data)
        changed = self.data.model_copy(deep=True)
        changed.entries[0].attendance = "Late"
        with self.assertRaises(DomainError) as error:
            submit(changed)
        self.assertEqual(error.exception.code, "CONFLICT")

    def test_stale_revision_is_conflict(self):
        submit(self.data)
        changed = self.data.model_copy(
            update={"idempotency_key": str(uuid4()), "correction_reason": "Corrected after review"}
        )
        with self.assertRaises(DomainError) as error:
            submit(changed)
        self.assertEqual(error.exception.code, "CONFLICT")

    def test_correction_cancels_only_changed_upstream_row_and_audits(self):
        first = submit(self.data)
        changed = self.data.model_copy(deep=True)
        changed.idempotency_key = str(uuid4())
        changed.expected_revision = 1
        changed.correction_reason = "Guardian supplied approved absence note"
        changed.entries[-1].attendance = "Absent-excused"
        second = submit(changed)
        self.assertEqual(second["revision"], 2)
        self.assertEqual(second["totals"]["excused"], 1)
        self.assertEqual(
            frappe.db.count(
                "Student Attendance", {"custom_daymark_campus": self.data.campus, "docstatus": 2}
            ),
            1,
        )
        self.assertEqual(
            frappe.db.count(
                "Student Attendance", {"custom_daymark_campus": self.data.campus, "docstatus": 1}
            ),
            8,
        )
        event = frappe.get_all(
            "Daymark Audit Event",
            filters={"reference_name": first["name"], "action": "attendance.corrected"},
            fields=["actor", "details"],
        )[0]
        details = frappe.parse_json(event.details)
        self.assertEqual(details["before"][changed.entries[-1].student], "Absent-unexcused")
        self.assertEqual(event.actor, self.school["owner"])

    def test_assigned_teacher_can_submit_but_cannot_correct(self):
        frappe.set_user(self.school["teacher"])
        submit(self.data)
        changed = self.data.model_copy(
            update={
                "idempotency_key": str(uuid4()),
                "expected_revision": 1,
                "correction_reason": "Teacher correction requested",
            }
        )
        with self.assertRaises(DomainError) as error:
            submit(changed)
        self.assertEqual(error.exception.code, "FORBIDDEN")

    def test_other_campus_and_foreign_student_are_denied(self):
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            get_register(self.data.campus, self.data.school_class, self.data.school_date)
        frappe.set_user(self.school["owner"])
        changed = self.data.model_copy(deep=True)
        foreign = class_roster(
            authorize(self.school["other_campus"], "attendance"),
            self.school["other_class"],
            self.data.school_date,
        )
        changed.entries[0].student = foreign[0]["student"]
        with self.assertRaises(DomainError):
            submit(changed)
        self.assertEqual(frappe.db.count("Daymark Register", {"campus": self.data.campus}), 0)

    def test_exam_register_does_not_overwrite_daily_native_attendance(self):
        from datetime import time

        from daymark.academics.schemas import MasterCommand
        from daymark.academics.services import master
        from daymark.assessments.authoring import create, create_policy
        from daymark.assessments.schemas import ExamCommand, GradePolicyCommand

        def base():
            return {"campus": self.data.campus, "idempotency_key": str(uuid4())}

        course = master(MasterCommand(**base(), kind="Course", title="Reading"))["name"]
        room = master(MasterCommand(**base(), kind="Room", title="Exam room"))["name"]
        policy = create_policy(
            GradePolicyCommand(
                **base(),
                title="Fixture scale",
                effective_from=self.data.school_date,
                effective_to=self.data.school_date,
                absent_handling="Zero",
                bands=[{"grade": "Pass", "threshold": 50}, {"grade": "Review", "threshold": 0}],
            )
        )["policy"]
        target = create(
            ExamCommand(
                **base(),
                title="Reading test",
                school_class=self.data.school_class,
                teacher=self.school["teacher"],
                course=course,
                room=room,
                policy=policy,
                exam_date=self.data.school_date,
                starts_at=time(14),
                ends_at=time(15),
                criteria=[{"label": "Reading", "maximum": 100}],
            )
        )["exam"]
        submit(self.data)
        exam = self.data.model_copy(
            update={"idempotency_key": str(uuid4()), "register_kind": "Exam", "slot": target}
        )
        submit(exam)
        self.assertEqual(frappe.db.count("Daymark Register", {"campus": self.data.campus}), 2)
        self.assertEqual(
            frappe.db.count(
                "Student Attendance", {"custom_daymark_campus": self.data.campus, "docstatus": 1}
            ),
            8,
        )

    def test_forged_exam_slot_is_rejected_before_any_write(self):
        bad = self.data.model_copy(update={"register_kind": "Exam", "slot": "forged"})
        with self.assertRaises(DomainError):
            submit(bad)
        with self.assertRaises(DomainError):
            get_register(
                self.data.campus, self.data.school_class, self.data.school_date, "Exam", "forged"
            )
        self.assertEqual(frappe.db.count("Daymark Register", {"campus": self.data.campus}), 0)

    def test_monthly_report_excludes_drafts_holidays_and_preserves_unmarked(self):
        from daymark.attendance.reports import monthly

        month = self.data.school_date.strftime("%Y-%m")
        draft = monthly(self.data.campus, self.data.school_class, month)
        self.assertTrue(
            all(
                row["present"] == 0 and row["unmarked"] == row["eligible_days"]
                for row in draft["students"]
            )
        )
        submit(self.data)
        result = monthly(self.data.campus, self.data.school_class, month)
        self.assertEqual(sum(row["present"] for row in result["students"]), 7)
        self.assertEqual(sum(row["absent"] for row in result["students"]), 1)
        self.assertTrue(all(frappe.utils.getdate(day).weekday() < 5 for day in result["days"]))
        self.assertTrue(
            all(
                row["present"] + row["absent"] + row["unmarked"] == row["eligible_days"]
                for row in result["students"]
            )
        )

    def test_daily_register_cannot_smuggle_a_period_reference(self):
        bad = self.data.model_copy(update={"course_schedule": "forged"})
        with self.assertRaises(DomainError):
            submit(bad)
        self.assertEqual(frappe.db.count("Daymark Register", {"campus": self.data.campus}), 0)
