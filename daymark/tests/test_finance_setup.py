from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.errors import DomainError
from daymark.core.money import money
from daymark.fees.schemas import InvoiceCommand, PaymentCommand
from daymark.fees.setup import configure, create_company, create_cost_center, options
from daymark.fees.setup_schemas import CompanyCommand, CostCenterCommand, MappingCommand
from daymark.fees.transactions import collect_payment, create_invoice
from daymark.tests.fixtures import school_fixtures


class TestFinanceSetup(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.set_user("Administrator")
        key = uuid4().hex[:7].upper()
        cls.company_command = CompanyCommand(
            campus=cls.school["campus"],
            idempotency_key=str(uuid4()),
            company_name="Explicit Finance Setup " + key,
            abbreviation=key,
            country="Pakistan",
            currency="PKR",
            fiscal_start=date(date.today().year, 1, 1),
            fiscal_end=date(date.today().year, 12, 31),
            reason="Approved synthetic legal company and fiscal period",
        )
        result = create_company(cls.company_command)
        assert create_company(cls.company_command) == result
        cls.company = result["company"]
        cls.student = frappe.db.get_value(
            "Daymark Enrollment", {"campus": cls.school["campus"]}, "student"
        )
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.school["owner"])
        company = frappe.get_doc("Company", self.company)
        self.mapping = MappingCommand(
            **self.base(),
            company=self.company,
            cost_center=company.cost_center,
            receivable_account=company.default_receivable_account,
            income_account=company.default_income_account,
            cash_account=company.default_cash_account,
            deposit_account=frappe.db.get_value(
                "Account",
                {"company": self.company, "account_name": "School security deposits"},
                "name",
            ),
            expected_revision=0,
            reason="Owner reviewed the legal company and campus accounts",
        )

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def invoice(self):
        return create_invoice(
            InvoiceCommand(
                **self.base(),
                student=self.student,
                label="Tuition fee",
                amount=5000,
                posting_date=self.school["day"],
                due_date=self.school["day"] + timedelta(days=7),
                charge_reference=str(uuid4()),
            )
        )

    def test_explicit_mapping_retry_and_native_invoice_receipt(self):
        choice = options(self.school["campus"], self.company)
        self.assertIsNone(choice["current"])
        self.assertFalse(frappe.db.exists("Sales Invoice", {"company": self.company}))
        result = configure(self.mapping)
        self.assertEqual(configure(self.mapping), result)
        invoice = self.invoice()
        receipt = collect_payment(
            PaymentCommand(
                **self.base(),
                student=self.student,
                invoice=invoice.name,
                amount=3000,
                posting_date=self.school["day"],
            )
        )
        self.assertEqual(receipt["outstanding"], "2000.00")
        gl = frappe.get_all(
            "GL Entry",
            filters={"voucher_no": invoice.name, "is_cancelled": 0},
            fields=["account", "debit", "credit", "cost_center"],
        )
        self.assertEqual(sum(money(row.debit) for row in gl), Decimal(5000))
        self.assertEqual(sum(money(row.credit) for row in gl), Decimal(5000))
        self.assertTrue(all(row.cost_center == self.mapping.cost_center for row in gl))
        self.assertFalse(frappe.db.exists("Stock Ledger Entry", {"voucher_no": invoice.name}))
        self.assertEqual(options(self.school["campus"], self.company)["current"]["revision"], 1)

    def test_invalid_accounts_stale_revision_and_posted_mapping_change_are_denied(self):
        with self.assertRaises(DomainError):
            configure(self.mapping.model_copy(update={"cash_account": self.mapping.income_account}))
        configure(self.mapping)
        with self.assertRaises(DomainError):
            configure(
                self.mapping.model_copy(
                    update={"idempotency_key": str(uuid4()), "expected_revision": 0}
                )
            )
        self.invoice()
        center_command = CostCenterCommand(
            **self.base(),
            company=self.company,
            label="Secondary " + uuid4().hex[:8],
            reason="Separate approved campus reporting center",
        )
        center = create_cost_center(center_command)
        self.assertEqual(create_cost_center(center_command), center)
        with self.assertRaises(DomainError):
            configure(
                self.mapping.model_copy(
                    update={
                        "idempotency_key": str(uuid4()),
                        "expected_revision": 1,
                        "cost_center": center["cost_center"],
                    }
                )
            )
        self.assertEqual(
            options(self.school["campus"], self.company)["current"]["cost_center"],
            self.mapping.cost_center,
        )

    def test_foreign_company_and_shared_cost_center_are_denied(self):
        frappe.set_user("Administrator")
        other = create_company(
            self.company_command.model_copy(
                update={
                    "campus": self.school["other_campus"],
                    "idempotency_key": str(uuid4()),
                    "company_name": "Foreign Setup " + uuid4().hex[:8],
                    "abbreviation": uuid4().hex[:7].upper(),
                }
            )
        )["company"]
        membership = frappe.db.get_value(
            "Daymark Campus Membership",
            {
                "campus": self.school["other_campus"],
                "user": self.school["owner"],
                "school_role": "Owner",
            },
            "name",
        )
        frappe.db.set_value("Daymark Campus Membership", membership, "active", 0)
        frappe.set_user(self.school["owner"])
        with self.assertRaises(DomainError):
            options(self.school["campus"], other)
        with self.assertRaises(DomainError):
            configure(self.mapping.model_copy(update={"company": other}))
        frappe.db.set_value(
            "Daymark Campus",
            self.school["other_campus"],
            {"company": self.company, "cost_center": self.mapping.cost_center},
        )
        with self.assertRaises(DomainError):
            configure(self.mapping)

    def test_school_roles_cannot_create_unscoped_companies_or_change_mapping(self):
        # This disposable site also holds many unrelated synthetic campuses. A
        # campus-only owner must not create companies on behalf of the whole site.
        with self.assertRaises(DomainError):
            create_company(
                self.company_command.model_copy(update={"idempotency_key": str(uuid4())})
            )
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            options(self.school["campus"])
        with self.assertRaises(DomainError):
            configure(self.mapping)
