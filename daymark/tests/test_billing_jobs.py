from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_to_date, now_datetime

from daymark.fees import jobs
from daymark.fees.billing import billing_preview, post_billing
from daymark.fees.configuration import demo_setup
from daymark.fees.policies import assign_plan, create_policy
from daymark.fees.schemas import BillingCommand, FinanceSetup, PlanCommand, PolicyCommand
from daymark.tests.fixtures import school_fixtures


class WorkerInterruption(BaseException):
    pass


class TestBillingJobs(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        self.school = school_fixtures()
        code = uuid4().hex[:6].upper()
        base = {"campus": self.school["campus"], "idempotency_key": str(uuid4())}
        demo_setup(FinanceSetup(**base, company_name="Billing recovery " + code, abbreviation=code))
        self.start = self.school["day"].replace(day=1)
        student = frappe.db.get_value(
            "Daymark Enrollment", {"campus": self.school["campus"]}, "student"
        )
        frappe.db.set_value(
            "Daymark Enrollment",
            {"campus": self.school["campus"], "student": student},
            "start_date",
            self.start,
        )
        policy = create_policy(
            PolicyCommand(
                **base,
                school_class=self.school["school_class"],
                title="Recovery tuition",
                effective_from=self.start,
                billing_calendar="Monthly",
                lines=[{"label": "Tuition", "amount": 1000}],
            )
        )["policy"]
        assign_plan(PlanCommand(**base, student=student, policy=policy, effective_from=self.start))
        preview = billing_preview(self.school["campus"], str(self.start)[:7])
        self.command = BillingCommand(
            **base, period=preview["period"], preview_fingerprint=preview["fingerprint"]
        )
        with patch("frappe.enqueue"):
            self.job = jobs.create(self.command)["job"]
            self.assertEqual(jobs.create(self.command)["job"], self.job)
        frappe.db.commit()
        self.addCleanup(frappe.db.rollback)

    def test_interrupted_native_batch_rolls_back_then_expired_lease_recovers_once(self):
        def interrupted(data):
            post_billing(data)
            raise WorkerInterruption()

        with patch("daymark.fees.jobs.post_billing", side_effect=interrupted):
            with self.assertRaises(WorkerInterruption):
                jobs.process(self.job)
        # Simulate the database connection closing before its commit. The
        # preceding claim is durable, while native posting and charge rows roll back.
        frappe.db.rollback()
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_campus": self.school["campus"]}), 0
        )
        self.assertEqual(frappe.db.get_value("Daymark Billing Job", self.job, "state"), "Running")
        frappe.db.set_value(
            "Daymark Billing Job", self.job, "started_at", add_to_date(now_datetime(), minutes=-11)
        )
        frappe.db.commit()
        self.assertTrue(jobs.process(self.job))
        self.assertFalse(jobs.process(self.job))
        status = jobs.status(self.school["campus"], self.job)
        self.assertEqual(status["state"], "Completed")
        self.assertEqual(len(status["result"]["invoices"]), 1)
        self.assertEqual(
            frappe.db.count("Daymark Billing Charge", {"campus": self.school["campus"]}), 1
        )
        invoice = status["result"]["invoices"][0]
        self.assertEqual(frappe.db.count("GL Entry", {"voucher_no": invoice, "is_cancelled": 0}), 2)

    def test_revoked_requester_cannot_post_queued_charges(self):
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.school["owner"]},
            "active",
            0,
        )
        frappe.db.commit()
        self.assertFalse(jobs.process(self.job))
        self.assertEqual(frappe.db.get_value("Daymark Billing Job", self.job, "state"), "Failed")
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_campus": self.school["campus"]}), 0
        )
