from datetime import timedelta
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.attendance.schemas import RegisterCommand
from daymark.attendance.services import get_register, submit
from daymark.core.context import authorize
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.fees.schemas import (
    FinanceSetup,
    InvoiceCommand,
    PaymentCommand,
    PlanCommand,
    PolicyCommand,
)
from daymark.fees.services import (
    assign_plan,
    billing_preview,
    collect_payment,
    create_invoice,
    create_policy,
    demo_setup,
)
from daymark.students import exit_adjustments as exits
from daymark.students.lifecycle import profile
from daymark.students.schemas import ExitRequest, ExitReview
from daymark.students.services import class_roster
from daymark.tests.fixtures import school_fixtures, user


class TestExitAdjustments(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        suffix = uuid4().hex[:8]
        demo_setup(
            FinanceSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                company_name="Exit review " + suffix,
                abbreviation=suffix.upper(),
            )
        )
        cls.principal = user("exit-review-" + suffix + "@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": cls.school["campus"],
                "user": cls.principal,
                "school_role": "Principal",
                "active": 1,
            },
        )
        cls.student = frappe.db.get_value(
            "Daymark Enrollment", {"school_class": cls.school["school_class"]}, "student"
        )
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.school["owner"])
        self.campus = self.school["campus"]
        self.day = self.school["day"]
        self.exit_day = self.day - timedelta(days=1)
        self.invoice = create_invoice(
            InvoiceCommand(
                **self.base(),
                student=self.student,
                posting_date=self.day,
                due_date=self.day + timedelta(days=7),
                amount="5000",
                label="Approved tuition",
                charge_reference=str(uuid4()),
            )
        )

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def request(self):
        preview = exits.preview(self.campus, self.student, self.exit_day)
        command = ExitRequest(
            **self.base(),
            student=self.student,
            effective_date=self.exit_day,
            preview_fingerprint=preview["fingerprint"],
            retain_posted_dues=True,
            reason="Recorded departure after receiving reviewed school documents",
        )
        result = exits.request(command)
        self.assertEqual(result, exits.request(command))
        return result

    def review(self, request, action="Approve"):
        return ExitReview(
            **self.base(),
            request=request["request"],
            expected_revision=request["revision"],
            action=action,
            retain_posted_dues=True,
            reason="Reviewed original records and approved retention of posted dues",
        )

    def test_reviewed_backdated_exit_retains_invoice_attendance_and_stops_future_billing(self):
        policy = create_policy(
            PolicyCommand(
                **self.base(),
                school_class=self.school["school_class"],
                title="Reviewed monthly tuition",
                billing_calendar="Monthly",
                effective_from=self.day.replace(month=1, day=1),
                lines=[{"label": "Tuition", "amount": "5000"}],
            )
        )
        assign_plan(
            PlanCommand(
                **self.base(),
                student=self.student,
                policy=policy["policy"],
                effective_from=self.day.replace(month=1, day=1),
                existing_student=True,
            )
        )
        rows = class_roster(authorize(self.campus), self.school["school_class"], self.day)
        register = submit(
            RegisterCommand(
                **self.base(),
                school_class=self.school["school_class"],
                school_date=self.day,
                expected_revision=0,
                entries=[{"student": r["student"], "attendance": "Present"} for r in rows],
            )
        )
        before = frappe.get_doc("Sales Invoice", self.invoice.name).as_dict()
        request = self.request()
        with self.assertRaises(DomainError):
            exits.review(self.review(request))
        frappe.set_user(self.principal)
        command = self.review(request)
        result = exits.review(command)
        self.assertEqual(result, exits.review(command))
        self.assertEqual(result["state"], "Approved")
        self.assertEqual(frappe.get_doc("Sales Invoice", self.invoice.name).as_dict(), before)
        saved = get_register(self.campus, self.school["school_class"], self.day)
        self.assertEqual(saved["revision"], register["revision"])
        self.assertEqual(
            frappe.db.count("Student Attendance", {"student": self.student, "docstatus": 1}), 1
        )
        self.assertEqual(
            len(class_roster(authorize(self.campus), self.school["school_class"], self.day)), 7
        )
        self.assertEqual(billing_preview(self.campus, str(self.day)[:7])["total"], "0.00")
        self.assertEqual(len(profile(self.campus, self.student)["attendance"]), 1)
        receipt = collect_payment(
            PaymentCommand(
                **self.base(),
                student=self.student,
                invoice=self.invoice.name,
                amount="3000",
                posting_date=self.day,
            )
        )
        self.assertEqual(receipt["outstanding"], "2000.00")
        self.assertEqual(
            frappe.db.count(
                "Daymark Student Event", {"student": self.student, "event_type": "Left"}
            ),
            1,
        )

    def test_changed_financial_snapshot_requires_new_review_and_rejection_preserves_enrollment(
        self,
    ):
        request = self.request()
        collect_payment(
            PaymentCommand(
                **self.base(),
                student=self.student,
                invoice=self.invoice.name,
                amount="100",
                posting_date=self.day,
            )
        )
        frappe.set_user(self.principal)
        with self.assertRaises(DomainError):
            exits.review(self.review(request))
        self.assertEqual(exits.review(self.review(request, "Reject"))["state"], "Rejected")
        self.assertIsNone(
            frappe.db.get_value(
                "Daymark Enrollment", {"campus": self.campus, "student": self.student}, "end_date"
            )
        )

    def test_foreign_teacher_and_missing_acknowledgement_are_denied(self):
        from pydantic import ValidationError

        with self.assertRaises(DomainError):
            exits.preview(self.school["other_campus"], self.student, self.exit_day)
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            exits.preview(self.campus, self.student, self.exit_day)
        with self.assertRaises(DomainError):
            exits.history(self.campus, self.student)
        with self.assertRaises(ValidationError):
            ExitRequest(
                **self.base(),
                student=self.student,
                effective_date=self.exit_day,
                preview_fingerprint="a" * 64,
                retain_posted_dues=False,
                reason="Missing acknowledgement",
            )
