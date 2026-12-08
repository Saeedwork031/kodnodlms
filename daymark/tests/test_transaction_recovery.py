"""Native financial effects must roll back before a bounded transaction replay."""

from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.api.response import endpoint
from daymark.fees.schemas import FinanceSetup, InvoiceCommand
from daymark.fees.services import create_invoice, demo_setup
from daymark.tests.fixtures import school_fixtures


class TestTransactionRecovery(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        code = uuid4().hex[:6].upper()
        demo_setup(
            FinanceSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                company_name="Recovery test " + code,
                abbreviation=code,
            )
        )
        cls.student = frappe.db.get_value(
            "Daymark Enrollment", {"campus": cls.school["campus"]}, "student"
        )
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        self.invoice = InvoiceCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            student=self.student,
            label="Recovery tuition",
            amount=5000,
            posting_date=self.school["day"],
            due_date=self.school["day"],
            charge_reference=str(uuid4()),
        )

    def test_rolled_back_financial_attempt_replays_once_without_duplicate_gl(self):
        attempts = []

        @endpoint
        def post():
            result = create_invoice(self.invoice)
            attempts.append(result.name)
            if len(attempts) == 1:
                raise frappe.QueryDeadlockError("Synthetic transaction contention after posting")
            return result

        result = post()
        self.assertTrue(result["ok"])
        self.assertEqual(len(attempts), 2)
        self.assertEqual(
            frappe.db.count(
                "Sales Invoice", {"custom_daymark_campus": self.school["campus"], "docstatus": 1}
            ),
            1,
        )
        self.assertEqual(
            frappe.db.count("GL Entry", {"voucher_no": result["data"].name, "is_cancelled": 0}), 2
        )
        self.assertEqual(
            frappe.db.count(
                "Daymark Command", {"campus": self.school["campus"], "operation": "fee.invoice"}
            ),
            1,
        )

    def test_exhausted_contention_is_visible_and_leaves_no_posting(self):
        attempts = []

        @endpoint
        def post():
            result = create_invoice(self.invoice)
            attempts.append(result.name)
            raise frappe.QueryDeadlockError("Synthetic repeated contention")

        result = post()
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["code"], "TEMPORARILY_UNAVAILABLE")
        self.assertEqual(frappe.local.response.http_status_code, 503)
        self.assertEqual(len(attempts), 3)
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_campus": self.school["campus"]}), 0
        )
