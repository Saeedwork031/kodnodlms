from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.errors import DomainError
from daymark.core.money import money
from daymark.fees.schemas import FinanceSetup, InvoiceCommand, PaymentCommand, ReverseCommand
from daymark.fees.services import collect_payment, create_invoice, demo_setup, reverse, settings_for
from daymark.tests.fixtures import school_fixtures


class TestFinance(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        suffix = uuid4().hex[:5].upper()
        demo_setup(
            FinanceSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                company_name=f"Daymark Finance Test {suffix}",
                abbreviation=suffix,
            )
        )
        cls.students = frappe.get_all(
            "Daymark Enrollment", filters={"campus": cls.school["campus"]}, pluck="student"
        )
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        self.settings = settings_for(self.school["campus"])
        self.invoice_data = InvoiceCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            student=self.students[0],
            label="Tuition fee",
            amount=Decimal("5000"),
            posting_date=self.school["day"],
            due_date=self.school["day"] + timedelta(days=7),
            charge_reference=str(uuid4()),
        )

    def payment(self, invoice, amount="3000", **kwargs):
        return PaymentCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            student=self.students[0],
            invoice=invoice,
            amount=amount,
            posting_date=self.school["day"],
            **kwargs,
        )

    def ledger(self, voucher):
        return frappe.get_all(
            "GL Entry",
            filters={"voucher_no": voucher, "is_cancelled": 0},
            fields=["account", "debit", "credit", "party", "cost_center"],
        )

    def test_5000_invoice_3000_receipt_2000_due_balances_ledger(self):
        invoice = create_invoice(self.invoice_data)
        receipt = collect_payment(self.payment(invoice.name))
        self.assertEqual(receipt["outstanding"], "2000.00")
        self.assertEqual(
            money(frappe.db.get_value("Sales Invoice", invoice.name, "outstanding_amount")),
            Decimal("2000.00"),
        )
        for voucher, amount in [
            (invoice.name, Decimal("5000.00")),
            (receipt["receipt"], Decimal("3000.00")),
        ]:
            entries = self.ledger(voucher)
            self.assertEqual(sum(money(r.debit) for r in entries), amount)
            self.assertEqual(sum(money(r.credit) for r in entries), amount)
        invoice_gl = {r.account: r for r in self.ledger(invoice.name)}
        payment_gl = {r.account: r for r in self.ledger(receipt["receipt"])}
        self.assertEqual(
            money(invoice_gl[self.settings.receivable_account].debit), Decimal("5000.00")
        )
        self.assertEqual(money(invoice_gl[self.settings.income_account].credit), Decimal("5000.00"))
        self.assertEqual(money(payment_gl[self.settings.cash_account].debit), Decimal("3000.00"))
        self.assertEqual(
            money(payment_gl[self.settings.receivable_account].credit), Decimal("3000.00")
        )
        self.assertEqual(frappe.db.count("Stock Ledger Entry", {"voucher_no": invoice.name}), 0)

    def test_payment_retry_creates_one_receipt(self):
        invoice = create_invoice(self.invoice_data)
        payload = self.payment(invoice.name)
        first = collect_payment(payload)
        second = collect_payment(payload)
        self.assertEqual(first, second)
        self.assertEqual(
            frappe.db.count(
                "Payment Entry", {"custom_daymark_campus": payload.campus, "docstatus": 1}
            ),
            1,
        )
        changed = payload.model_copy(update={"amount": Decimal("3001")})
        with self.assertRaises(DomainError):
            collect_payment(changed)

    def test_duplicate_charge_reference_cannot_create_second_invoice(self):
        create_invoice(self.invoice_data)
        changed = self.invoice_data.model_copy(update={"idempotency_key": str(uuid4())})
        with self.assertRaises(DomainError):
            create_invoice(changed)

    def test_overpayment_and_cross_student_allocation_are_rejected(self):
        invoice = create_invoice(self.invoice_data)
        with self.assertRaises(DomainError):
            collect_payment(self.payment(invoice.name, "5001"))
        other = self.payment(invoice.name)
        other.student = self.students[1]
        with self.assertRaises(DomainError):
            collect_payment(other)
        self.assertEqual(
            frappe.db.count("Payment Entry", {"custom_daymark_campus": other.campus}), 0
        )

    def test_advance_is_unallocated_and_can_be_reversed(self):
        receipt = collect_payment(self.payment(None, "2000"))
        self.assertEqual(receipt["unallocated"], "2000.00")
        result = reverse(
            ReverseCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                document_type="Payment Entry",
                document_name=receipt["receipt"],
                reason="Duplicate cash entry found during review",
            )
        )
        self.assertEqual(result["state"], "Cancelled")
        self.assertEqual(frappe.db.get_value("Payment Entry", receipt["receipt"], "docstatus"), 2)

    def test_closed_period_and_teacher_posting_are_rejected(self):
        frappe.db.set_value(
            "Company", self.settings.company, "accounts_frozen_till_date", self.school["day"]
        )
        with self.assertRaises(DomainError):
            create_invoice(self.invoice_data)
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            create_invoice(self.invoice_data)

    def test_native_account_item_invoice_access_is_denied_outside_posting(self):
        invoice = create_invoice(self.invoice_data)
        item = frappe.db.get_value("Sales Invoice Item", {"parent": invoice.name}, "item_code")
        customer = frappe.db.get_value("Sales Invoice", invoice.name, "customer")
        for doctype, name in [
            ("Account", self.settings.cash_account),
            ("Item", item),
            ("Sales Invoice", invoice.name),
            ("Customer", customer),
        ]:
            self.assertFalse(frappe.has_permission(doctype, "read", name))
            self.assertEqual(frappe.get_list(doctype, filters={"name": name}, pluck="name"), [])
        self.assertIsNone(frappe.flags.get("daymark_account_read"))
