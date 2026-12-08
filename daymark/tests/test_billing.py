from datetime import date
from decimal import Decimal
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.admissions.schemas import ApplicationCommand, DecisionCommand
from daymark.admissions.services import apply, decide
from daymark.core.errors import DomainError
from daymark.core.money import money
from daymark.fees.schemas import BillingCommand, FinanceSetup, PlanCommand, PolicyCommand
from daymark.fees.services import (
    assign_plan,
    billing_preview,
    create_policy,
    demo_setup,
    post_billing,
)
from daymark.tests.fixtures import school_fixtures


class TestBilling(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        suffix = uuid4().hex[:6].upper()
        demo_setup(
            FinanceSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                company_name=f"Billing {suffix}",
                abbreviation=suffix,
            )
        )
        cls.students = frappe.get_all(
            "Daymark Enrollment", filters={"campus": cls.school["campus"]}, pluck="student"
        )
        cls.start = cls.school["day"].replace(day=1)
        for row in frappe.get_all(
            "Daymark Enrollment", filters={"campus": cls.school["campus"]}, pluck="name"
        ):
            frappe.db.set_value("Daymark Enrollment", row, "start_date", cls.start)
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        self.period = self.start.strftime("%Y-%m")
        self.policy = create_policy(
            PolicyCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                school_class=self.school["school_class"],
                title="Approved test tuition and admission",
                billing_calendar="Monthly",
                manual_discount_limit=100,
                effective_from=self.start,
                lines=[
                    {"label": "Tuition", "amount": "1000"},
                    {
                        "label": "Admission",
                        "amount": "2000",
                        "frequency": "Admission",
                        "discountable": False,
                    },
                ],
            )
        )["policy"]

    def plan(self, student):
        return assign_plan(
            PlanCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=student,
                policy=self.policy,
                effective_from=self.start,
                discount_percent=10,
                discount_reason="Principal-approved fixture discount",
                existing_student=False,
            )
        )

    def batch(self, preview):
        return BillingCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            period=self.period,
            preview_fingerprint=preview["fingerprint"],
        )

    def test_existing_student_cannot_acquire_admission_fee_via_client_flag(self):
        self.plan(self.students[0])
        preview = billing_preview(self.school["campus"], self.period)
        self.assertEqual(preview["total"], "900.00")
        self.assertEqual([r["label"] for r in preview["rows"][0]["lines"]], ["Tuition"])
        posted = post_billing(self.batch(preview))
        self.assertEqual(
            money(frappe.db.get_value("Sales Invoice", posted["invoices"][0], "grand_total")),
            Decimal("900"),
        )

    def test_new_admission_is_billed_once_and_item_discount_is_respected(self):
        app = apply(
            ApplicationCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                school_class=self.school["school_class"],
                first_name="New",
                last_name="Learner",
                date_of_birth=date(self.start.year - 12, 1, 1),
                application_date=self.start,
                joining_date=self.start,
                b_form_status="Received",
            )
        )
        result = decide(
            DecisionCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                application=app["application"],
                expected_revision=1,
                decision="Approve",
            )
        )
        self.plan(result["student"])
        preview = billing_preview(self.school["campus"], self.period)
        self.assertEqual(preview["total"], "2900.00")
        command = self.batch(preview)
        first = post_billing(command)
        self.assertEqual(post_billing(command), first)
        self.assertEqual(billing_preview(self.school["campus"], self.period)["rows"], [])
        self.assertEqual(
            frappe.db.count("Daymark Billing Charge", {"campus": self.school["campus"]}), 2
        )

    def test_supplemental_batch_is_allowed_without_rebilling_prior_students(self):
        self.plan(self.students[0])
        first = post_billing(self.batch(billing_preview(self.school["campus"], self.period)))
        self.plan(self.students[1])
        preview = billing_preview(self.school["campus"], self.period)
        self.assertEqual([r["student"] for r in preview["rows"]], [self.students[1]])
        second = post_billing(self.batch(preview))
        self.assertNotEqual(first["invoices"], second["invoices"])
        self.assertEqual(
            frappe.db.count(
                "Daymark Billing Run", {"campus": self.school["campus"], "period": self.period}
            ),
            2,
        )

    def test_stale_preview_and_ambiguous_midmonth_policy_are_rejected_atomically(self):
        self.plan(self.students[0])
        old = billing_preview(self.school["campus"], self.period)
        self.plan(self.students[1])
        with self.assertRaises(DomainError):
            post_billing(self.batch(old))
        plan = frappe.db.get_value("Daymark Fee Plan", {"student": self.students[1]}, "name")
        frappe.db.set_value("Daymark Fee Plan", plan, "effective_from", self.start.replace(day=2))
        preview = billing_preview(self.school["campus"], self.period)
        self.assertEqual(len(preview["exceptions"]), 1)
        with self.assertRaises(DomainError):
            post_billing(self.batch(preview))
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_campus": self.school["campus"]}), 0
        )

    def policy_fixture(self, **values):
        """Explicit approved fixture policies; production editing uses create_policy versions."""
        from daymark.core.documents import save_owned

        doc = frappe.get_doc("Daymark Fee Policy", self.policy)
        doc.update(values)
        save_owned(doc)
        return doc

    def test_security_liability_and_zero_waiver_reconcile_without_revenue_inflation(self):
        from daymark.fees.configuration import settings_for
        from daymark.integrations.erpnext.finance import service_item

        policy = frappe.get_doc("Daymark Fee Policy", self.policy)
        policy.append(
            "lines",
            {
                "item": service_item(self.school["campus"], "Security deposit"),
                "label": "Security deposit",
                "amount": 500,
                "frequency": "Annual",
                "billable_months": str(self.start.month),
                "category": "Security",
                "discountable": 0,
                "waivable": 0,
            },
        )
        waiver = service_item(self.school["campus"], "Activity waiver")
        policy.append(
            "lines",
            {
                "item": waiver,
                "label": "Activity waiver",
                "amount": 200,
                "frequency": "Monthly",
                "billable_months": str(self.start.month),
                "category": "Fee",
                "waivable": 1,
            },
        )
        self.policy_fixture(
            lines=policy.lines, security_treatment="Refundable Deposit", security_waiver="Forbidden"
        )
        assign_plan(
            PlanCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=self.students[0],
                policy=self.policy,
                effective_from=self.start,
                waived_items=[waiver],
                discount_percent=10,
                discount_reason="Approved hardship activity waiver",
            )
        )
        preview = billing_preview(self.school["campus"], self.period)
        self.assertEqual(preview["exceptions"], [])
        self.assertEqual(money(preview["total"]), 1400)
        result = post_billing(self.batch(preview))
        self.assertEqual(result["waived"], 1)
        settings = settings_for(self.school["campus"])
        rows = frappe.get_all(
            "GL Entry",
            filters={"voucher_no": result["invoices"][0], "is_cancelled": 0},
            fields=["account", "debit", "credit"],
        )
        self.assertEqual(sum(money(r.debit) - money(r.credit) for r in rows), 0)
        self.assertEqual(
            sum(money(r.credit) for r in rows if r.account == settings.deposit_account), 500
        )
        self.assertEqual(
            sum(money(r.credit) for r in rows if r.account == settings.income_account), 900
        )
        self.assertEqual(
            frappe.db.count("Daymark Billing Charge", {"campus": self.school["campus"]}), 3
        )
        self.assertEqual(billing_preview(self.school["campus"], self.period)["rows"], [])

    def test_unconfigured_calendar_security_rule_and_forbidden_waiver_block_posting(self):
        self.plan(self.students[0])
        self.policy_fixture(billing_calendar="Unconfigured")
        preview = billing_preview(self.school["campus"], self.period)
        self.assertIn("calendar", preview["exceptions"][0]["reason"])
        with self.assertRaises(DomainError):
            post_billing(self.batch(preview))
        doc = self.policy_fixture(billing_calendar="Monthly")
        doc.lines[0].category = "Security"
        self.policy_fixture(lines=doc.lines)
        self.assertIn(
            "security-charge",
            billing_preview(self.school["campus"], self.period)["exceptions"][0]["reason"],
        )
        self.policy_fixture(security_treatment="Fee Income", security_waiver="Forbidden")
        self.assertIn(
            "forbids",
            billing_preview(self.school["campus"], self.period)["exceptions"][0]["reason"],
        )
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_campus": self.school["campus"]}), 0
        )

    def test_sibling_eligibility_rechecks_active_enrollment_and_shared_guardian(self):
        from daymark.core.documents import insert_owned

        self.policy_fixture(sibling_discount=20)

        def command():
            return PlanCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=self.students[0],
                policy=self.policy,
                effective_from=self.start,
                discount_kind="Sibling",
                sibling=self.students[1],
                discount_reason="Shared verified guardian reviewed",
            )

        with self.assertRaises(DomainError):
            assign_plan(command())
        for student in self.students[:2]:
            insert_owned(
                "Daymark Guardian Link",
                {
                    "campus": self.school["campus"],
                    "student": student,
                    "guardian_user": self.school["owner"],
                    "verified": 1,
                    "verified_by": self.school["owner"],
                },
            )
        assign_plan(command())
        self.assertEqual(money(billing_preview(self.school["campus"], self.period)["total"]), 800)
        frappe.db.set_value(
            "Daymark Guardian Link",
            {"campus": self.school["campus"], "student": self.students[1]},
            "verified",
            0,
        )
        self.assertEqual(len(billing_preview(self.school["campus"], self.period)["exceptions"]), 1)

    def test_staff_parent_uses_scoped_employment_dates_and_approved_rate(self):
        from daymark.core.documents import insert_owned
        from daymark.fees.configuration import settings_for

        self.policy_fixture(staff_discount=40)
        employee = frappe.get_doc(
            {
                "doctype": "Employee",
                "first_name": "Staff parent",
                "date_of_birth": date(1990, 1, 1),
                "date_of_joining": self.start,
                "gender": "Female",
                "company": settings_for(self.school["campus"]).company,
                "status": "Active",
                "custom_daymark_campus": self.school["campus"],
            }
        ).insert(ignore_permissions=True, set_name="DM-FEE-EMP-" + uuid4().hex[:16])
        command = PlanCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            student=self.students[0],
            policy=self.policy,
            effective_from=self.start,
            discount_kind="Staff",
            staff_parent=employee.name,
            discount_reason="Owner verified employee parent relationship",
        )
        with self.assertRaises(DomainError):
            assign_plan(command)
        insert_owned(
            "Daymark Employee Profile",
            {
                "campus": self.school["campus"],
                "employee": employee.name,
                "manager": self.school["owner"],
            },
        )
        assign_plan(command)
        self.assertEqual(money(billing_preview(self.school["campus"], self.period)["total"]), 600)
        frappe.db.set_value(
            "Employee",
            employee.name,
            "relieving_date",
            self.start.replace(year=self.start.year - 1),
        )
        self.assertEqual(len(billing_preview(self.school["campus"], self.period)["exceptions"]), 1)

    def test_future_policy_and_waiver_versions_preserve_posted_history_and_reject_overlap(self):
        from frappe.utils import add_months, getdate, today

        self.plan(self.students[0])
        initial = post_billing(self.batch(billing_preview(self.school["campus"], self.period)))
        future = getdate(add_months(today(), 1)).replace(day=1)
        fields = dict(
            campus=self.school["campus"],
            school_class=self.school["school_class"],
            title="Future tariff",
            effective_from=future,
            billing_calendar="Monthly",
            manual_discount_limit=50,
            lines=[{"label": "Tuition", "amount": 2000}],
            reason="Approved future annual tariff revision",
        )
        with self.assertRaises(DomainError):
            create_policy(PolicyCommand(idempotency_key=str(uuid4()), **fields))
        next_policy = create_policy(
            PolicyCommand(
                idempotency_key=str(uuid4()), supersedes=self.policy, expected_version=1, **fields
            )
        )["policy"]
        old_plan = frappe.db.get_value(
            "Daymark Fee Plan",
            {"student": self.students[0], "campus": self.school["campus"]},
            "name",
        )
        assign_plan(
            PlanCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=self.students[0],
                policy=next_policy,
                effective_from=future,
                discount_percent=20,
                discount_reason="Future hardship concession approved",
                supersedes=old_plan,
                expected_revision=1,
            )
        )
        preview = billing_preview(self.school["campus"], str(future)[:7])
        self.assertEqual(money(preview["total"]), 1600)
        self.assertFalse(preview["can_post"])
        self.assertEqual(
            money(frappe.db.get_value("Sales Invoice", initial["invoices"][0], "grand_total")), 900
        )
        with self.assertRaises(DomainError):
            post_billing(
                BillingCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    period=str(future)[:7],
                    preview_fingerprint=preview["fingerprint"],
                )
            )

    def test_partial_month_calendar_days_and_waiver_are_explained_and_round_once(self):
        from datetime import timedelta

        self.policy_fixture(proration="Calendar Days")
        day = self.start + timedelta(days=9)
        assign_plan(
            PlanCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=self.students[0],
                policy=self.policy,
                effective_from=day,
                discount_percent=10,
                discount_reason="Approved joining-month discount",
            )
        )
        preview = billing_preview(self.school["campus"], self.period)
        line = preview["rows"][0]["lines"][0]
        self.assertEqual(line["eligible_days"], line["month_days"] - 9)
        expected_gross = money(Decimal(1000) * (line["month_days"] - 9) / line["month_days"])
        self.assertEqual(
            money(line["net"]), expected_gross - money(expected_gross * Decimal(".10"))
        )
        self.assertEqual(preview["rows"][0]["posting_date"], str(day))

    def test_two_partial_plans_cannot_create_the_same_monthly_obligation(self):
        from datetime import timedelta

        assign_plan(
            PlanCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=self.students[0],
                policy=self.policy,
                effective_from=self.start,
                effective_to=self.start + timedelta(days=9),
            )
        )
        with self.assertRaises(DomainError):
            assign_plan(
                PlanCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    student=self.students[0],
                    policy=self.policy,
                    effective_from=self.start + timedelta(days=10),
                )
            )
        self.assertEqual(
            frappe.db.count(
                "Daymark Fee Plan", {"campus": self.school["campus"], "student": self.students[0]}
            ),
            1,
        )
