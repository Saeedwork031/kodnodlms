from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.accounting.policies import configure
from daymark.accounting.schemas import (
    AllocationCommand,
    DecisionCommand,
    PolicyCommand,
    RequestCommand,
)
from daymark.accounting.services import allocate, create, decide
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.core.money import money
from daymark.fees.configuration import scoped_student, settings_for
from daymark.fees.schemas import FinanceSetup, InvoiceCommand, PaymentCommand, ReverseCommand
from daymark.fees.services import collect_payment, create_invoice, demo_setup, reverse
from daymark.integrations.erpnext.finance import account_read_scope
from daymark.tests.fixtures import school_fixtures, user


class TestAccounting(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        suffix = uuid4().hex[:5].upper()
        demo_setup(
            FinanceSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                company_name=f"Accounting fixture {suffix}",
                abbreviation=suffix,
            )
        )
        cls.config = settings_for(cls.school["campus"])
        cls.principal = user(f"accounting-review-{suffix.lower()}@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": cls.school["campus"],
                "user": cls.principal,
                "school_role": "Principal",
                "active": 1,
            },
        )
        accounts = frappe.get_all(
            "Account",
            filters={"company": cls.config.company, "is_group": 0},
            fields=["name", "root_type", "account_type"],
        )
        cls.expense = next(
            a.name
            for a in accounts
            if a.root_type == "Expense" and a.account_type not in {"Stock", "Cost of Goods Sold"}
        )
        cls.opening = next(a.name for a in accounts if a.account_type == "Temporary")
        configure(
            PolicyCommand(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                principal_limit="10000",
                approval_days=7,
                journal_accounts=[cls.config.cash_account, cls.config.income_account, cls.expense],
                opening_account=cls.opening,
                reason="Approved synthetic fixture policy",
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

    def request(self, kind, **fields):
        return RequestCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            entry={
                "kind": kind,
                "posting_date": self.school["day"],
                "source_reference": str(uuid4()),
                "reason": "Reviewed local accounting fixture",
                **fields,
            },
        )

    def approve(self, result):
        frappe.set_user(self.principal)
        command = DecisionCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            request=result["request"],
            revision=result["revision"],
            decision="Approve",
            reason="Checked against the approved source",
        )
        result = decide(command)
        self.assertEqual(result, decide(command))
        frappe.set_user(self.school["owner"])
        return result

    def invoice(self, amount="5000"):
        return create_invoice(
            InvoiceCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=self.students[0],
                label="Tuition",
                amount=amount,
                posting_date=self.school["day"],
                due_date=self.school["day"],
                charge_reference=str(uuid4()),
            )
        )

    def advance(self, amount="2000"):
        return collect_payment(
            PaymentCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=self.students[0],
                amount=amount,
                posting_date=self.school["day"],
            )
        )

    def ledger(self, voucher):
        rows = frappe.get_all(
            "GL Entry",
            filters={"voucher_no": voucher, "is_cancelled": 0},
            fields=["account", "debit", "credit"],
        )
        self.assertEqual(sum(money(r.debit) for r in rows), sum(money(r.credit) for r in rows))
        return {r.account: r for r in rows}

    def test_advance_partial_allocation_retry_no_new_cash_and_scope(self):
        invoice, receipt = self.invoice(), self.advance()
        before = frappe.db.count("GL Entry", {"voucher_no": receipt["receipt"]})
        data = AllocationCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            student=self.students[0],
            receipt=receipt["receipt"],
            invoice=invoice.name,
            amount="1500",
            reason="Allocate the earlier advance",
        )
        result = allocate(data)
        self.assertEqual((result["outstanding"], result["unallocated"]), ("3500.00", "500.00"))
        self.assertEqual(result, allocate(data))
        self.assertEqual(frappe.db.count("GL Entry", {"voucher_no": receipt["receipt"]}), before)
        for update in [{"student": self.students[1]}, {"amount": Decimal("501")}]:
            with self.assertRaises(DomainError):
                allocate(data.model_copy(update={"idempotency_key": str(uuid4()), **update}))

    def test_advance_refund_reconciles_and_approved_reverse_restores_balance(self):
        receipt = self.advance()
        posted = self.approve(
            create(
                self.request(
                    "AdvanceRefund",
                    student=self.students[0],
                    source_document=receipt["receipt"],
                    amount="700",
                )
            )
        )
        self.assertEqual(
            money(frappe.db.get_value("Payment Entry", receipt["receipt"], "unallocated_amount")),
            Decimal("1300.00"),
        )
        rows = self.ledger(posted["document"])
        self.assertEqual(money(rows[self.config.cash_account].credit), Decimal("700.00"))
        self.assertEqual(money(rows[self.config.receivable_account].debit), Decimal("700.00"))
        with self.assertRaises(DomainError):
            reverse(
                ReverseCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    document_type="Payment Entry",
                    document_name=receipt["receipt"],
                    reason="Cannot bypass refund review",
                )
            )
        result = self.approve(create(self.request("Reverse", source_document=posted["request"])))
        self.assertEqual(result["document"], posted["document"])
        self.assertEqual(frappe.db.get_value("Journal Entry", posted["document"], "docstatus"), 2)
        self.assertEqual(
            money(frappe.db.get_value("Payment Entry", receipt["receipt"], "unallocated_amount")),
            Decimal("2000.00"),
        )

    def test_opening_receivable_uses_temporary_account_original_date_and_no_admission(self):
        payload = self.request(
            "Opening",
            student=self.students[0],
            amount="2500",
            posting_date=self.school["day"] - timedelta(days=10),
            due_date=self.school["day"],
        )
        request = create(payload)
        self.assertEqual(request, create(payload))
        with self.assertRaises(DomainError):
            create(payload.model_copy(update={"idempotency_key": str(uuid4())}))
        posted = self.approve(request)
        invoice = frappe.get_doc("Sales Invoice", posted["document"])
        self.assertEqual(invoice.is_opening, "Yes")
        self.assertEqual(invoice.posting_date, self.school["day"] - timedelta(days=10))
        self.assertEqual(money(invoice.outstanding_amount), Decimal("2500.00"))
        ledger = self.ledger(invoice.name)
        self.assertEqual(money(ledger[self.opening].credit), Decimal("2500.00"))
        self.assertNotIn(self.config.income_account, ledger)
        self.assertEqual(frappe.db.count("Daymark Billing Charge", {"invoice": invoice.name}), 0)
        self.assertEqual(frappe.db.count("Stock Ledger Entry", {"voucher_no": invoice.name}), 0)
        with self.assertRaises(DomainError):
            reverse(
                ReverseCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    document_type="Sales Invoice",
                    document_name=invoice.name,
                    reason="Cannot bypass approved reversal",
                )
            )

    def test_expense_journal_and_reversal_balance_and_remain_independently_approved(self):
        expense = self.approve(create(self.request("Expense", account=self.expense, amount="800")))
        rows = self.ledger(expense["document"])
        self.assertEqual(money(rows[self.expense].debit), Decimal("800.00"))
        self.assertEqual(money(rows[self.config.cash_account].credit), Decimal("800.00"))
        journal = self.approve(
            create(
                self.request(
                    "Journal",
                    lines=[
                        {"account": self.expense, "debit": "120"},
                        {"account": self.config.income_account, "credit": "120"},
                    ],
                )
            )
        )
        self.assertEqual(
            money(self.ledger(journal["document"])[self.expense].debit), Decimal("120.00")
        )
        self.approve(create(self.request("Reverse", source_document=expense["request"])))
        self.assertEqual(
            frappe.db.get_value("Daymark Finance Request", expense["request"], "state"), "Reversed"
        )

    def test_self_approval_limit_expiry_and_closed_period_are_denied(self):
        request = create(self.request("Expense", account=self.expense, amount="11000"))
        decision = DecisionCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            request=request["request"],
            revision=1,
            decision="Approve",
            reason="A second approver is required",
        )
        with self.assertRaises(DomainError):
            decide(decision)
        frappe.set_user(self.principal)
        with self.assertRaises(DomainError):
            decide(decision)
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            create(self.request("Expense", account=self.expense, amount="1"))
        frappe.set_user(self.school["owner"])
        request = create(self.request("Expense", account=self.expense, amount="100"))
        decision.request = request["request"]
        frappe.db.set_value(
            "Daymark Finance Request",
            decision.request,
            "expires_at",
            self.school["day"] - timedelta(days=1),
        )
        frappe.set_user(self.principal)
        with self.assertRaises(DomainError):
            decide(decision)
        frappe.set_user(self.school["owner"])
        frappe.db.set_value(
            "Company", self.config.company, "accounts_frozen_till_date", self.school["day"]
        )
        with self.assertRaises(DomainError):
            create(self.request("Expense", account=self.expense, amount="1"))

    def test_revoked_requester_and_other_campus_control_accounts_are_denied(self):
        request = create(self.request("Expense", account=self.expense, amount="100"))
        membership = frappe.db.get_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.school["owner"], "school_role": "Owner"},
            "name",
        )
        frappe.db.set_value("Daymark Campus Membership", membership, "active", 0)
        frappe.set_user(self.principal)
        with self.assertRaises(DomainError):
            self.approve(request)
        self.assertEqual(
            frappe.db.get_value("Daymark Finance Request", request["request"], "state"), "Pending"
        )
        frappe.db.set_value("Daymark Campus Membership", membership, "active", 1)
        frappe.set_user(self.school["owner"])
        parent = frappe.db.get_value("Account", self.config.deposit_account, "parent_account")
        deposit = frappe.get_doc(
            {
                "doctype": "Account",
                "account_name": "Other campus deposits " + uuid4().hex[:6],
                "company": self.config.company,
                "parent_account": parent,
                "root_type": "Liability",
                "report_type": "Balance Sheet",
                "account_currency": "PKR",
            }
        ).insert(ignore_permissions=True)
        insert_owned(
            "Daymark Finance Settings",
            {
                "campus": self.school["other_campus"],
                "company": self.config.company,
                "cost_center": self.config.cost_center,
                "receivable_account": self.config.receivable_account,
                "income_account": self.config.income_account,
                "cash_account": self.config.cash_account,
                "deposit_account": deposit.name,
                "approved_by": self.school["owner"],
                "enabled": 1,
            },
        )
        with self.assertRaises(DomainError):
            configure(
                PolicyCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    principal_limit=10000,
                    approval_days=7,
                    journal_accounts=[deposit.name],
                    reason="A generic journal cannot bypass another campus subledger",
                )
            )

    def test_credit_refund_consumes_only_available_credit_and_cannot_cross_student(self):
        from daymark.core.context import authorize

        invoice = self.invoice()
        student = scoped_student(authorize(self.school["campus"], "fees"), self.students[0])
        with account_read_scope(
            self.school["campus"], self.config.company, [invoice.name], student.customer
        ):
            source = frappe.get_doc("Sales Invoice", invoice.name)
            credit = frappe.copy_doc(source)
            credit.docstatus, credit.is_return, credit.return_against = 0, 1, source.name
            for line, original in zip(credit.items, source.items, strict=True):
                line.qty = -original.qty
                line.sales_invoice_item = original.name
            credit.custom_daymark_campus = self.school["campus"]
            credit.custom_daymark_student = self.students[0]
            credit.update_outstanding_for_self = 1
            credit.insert(ignore_permissions=True)
            credit.flags.ignore_permissions = True
            credit.submit()
        with self.assertRaises(DomainError):
            create(
                self.request(
                    "CreditRefund",
                    student=self.students[1],
                    source_document=credit.name,
                    amount="1000",
                )
            )
        posted = self.approve(
            create(
                self.request(
                    "CreditRefund",
                    student=self.students[0],
                    source_document=credit.name,
                    amount="1000",
                )
            )
        )
        self.assertEqual(
            money(frappe.db.get_value("Sales Invoice", credit.name, "outstanding_amount")),
            Decimal("-4000.00"),
        )
        self.assertEqual(
            money(self.ledger(posted["document"])[self.config.cash_account].credit),
            Decimal("1000.00"),
        )
        with self.assertRaises(DomainError):
            create(
                self.request(
                    "CreditRefund",
                    student=self.students[0],
                    source_document=credit.name,
                    amount="4001",
                )
            )
