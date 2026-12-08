from datetime import timedelta
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.context import authorize
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.onboarding.schemas import ClassSetup
from daymark.onboarding.services import create_class
from daymark.students.lifecycle import profile, transition
from daymark.students.schemas import Transition
from daymark.students.services import class_roster
from daymark.tests.fixtures import school_fixtures


class TestStudentLifecycle(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        self.enrollment = frappe.get_doc(
            "Daymark Enrollment", {"school_class": self.school["school_class"]}
        )
        self.day = self.school["day"] + timedelta(days=1)

    def data(self, **updates):
        return Transition(
            **(
                dict(
                    campus=self.school["campus"],
                    student=self.enrollment.student,
                    idempotency_key=str(uuid4()),
                    action="Transfer",
                    effective_date=self.day,
                    current_enrollment=self.enrollment.name,
                    target_campus=self.school["other_campus"],
                    target_class=self.school["other_class"],
                    reason="Family moved to the other campus",
                )
                | updates
            )
        )

    def test_transfer_keeps_origin_and_effective_rosters(self):
        origin = frappe.db.get_value("Student", self.enrollment.student, "custom_daymark_campus")
        command = self.data()
        result = transition(command)
        self.assertEqual(transition(command), result)
        original = authorize(self.school["campus"], "students")
        target = authorize(self.school["other_campus"], "students")
        self.assertEqual(
            len(class_roster(original, self.school["school_class"], self.day - timedelta(days=1))),
            8,
        )
        self.assertEqual(len(class_roster(original, self.school["school_class"], self.day)), 7)
        self.assertEqual(len(class_roster(target, self.school["other_class"], self.day)), 9)
        self.assertEqual(
            frappe.db.get_value("Student", self.enrollment.student, "custom_daymark_campus"), origin
        )
        self.assertEqual(
            frappe.db.count(
                "Program Enrollment", {"student": self.enrollment.student, "docstatus": 1}
            ),
            1,
        )

    def test_exit_then_readmission_uses_same_student_and_preserves_history(self):
        transition(self.data(action="Leave", target_campus=None, target_class=None))
        result = transition(
            self.data(
                action="Readmit",
                effective_date=self.day + timedelta(days=1),
                current_enrollment=None,
            )
        )
        self.assertEqual(result["student"], self.enrollment.student)
        self.assertEqual(
            frappe.db.count("Daymark Enrollment", {"student": self.enrollment.student}), 2
        )
        self.assertEqual(len(profile(self.school["campus"], self.enrollment.student)["events"]), 2)

    def test_stale_transition_and_capacity_are_rejected(self):
        frappe.db.set_value("Daymark Class", self.school["other_class"], "capacity", 8)
        with self.assertRaises(DomainError):
            transition(self.data())
        frappe.db.set_value("Daymark Class", self.school["other_class"], "capacity", 9)
        transition(self.data())
        with self.assertRaises(DomainError):
            transition(self.data())

    def test_native_class_identity_uses_full_scope_not_short_campus_prefix(self):
        source = frappe.get_doc("Daymark Campus", self.school["campus"])
        groups = []
        for _ in range(2):
            campus = insert_owned(
                "Daymark Campus",
                {
                    field: source.get(field)
                    for field in [
                        "school_name",
                        "campus_name",
                        "abbreviation",
                        "academic_year",
                        "holiday_list",
                        "working_days",
                        "timezone",
                        "currency",
                        "active",
                        "is_demo",
                    ]
                },
                name="cafe" + uuid4().hex[:28],
            )
            insert_owned(
                "Daymark Campus Membership",
                {
                    "campus": campus.name,
                    "user": self.school["owner"],
                    "school_role": "Owner",
                    "active": 1,
                },
            )
            from daymark.academics.calendar import retain_current

            retain_current(campus.name)
            result = create_class(
                ClassSetup(
                    campus=campus.name,
                    idempotency_key=str(uuid4()),
                    class_name="Grade 7 A",
                    program="Grade 7",
                )
            )
            groups.append(
                frappe.db.get_value("Daymark Class", result["school_class"], "student_group")
            )
        self.assertNotEqual(groups[0], groups[1])

    def test_teacher_cannot_move_student_or_see_foreign_profile(self):
        frappe.set_user(self.school["teacher"])
        result = profile(self.school["campus"], self.enrollment.student)
        self.assertEqual(result["guardians"], [])
        self.assertIsNone(result["balances"])
        with self.assertRaises(DomainError):
            transition(self.data())
        with self.assertRaises(DomainError):
            profile(self.school["other_campus"], self.enrollment.student)
