from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.fees.schemas import FinanceSetup, InvoiceCommand, PaymentCommand
from daymark.fees.services import collect_payment, create_invoice, demo_setup
from daymark.portals.services import children, dashboard
from daymark.tests.fixtures import school_fixtures, user


class TestPortals(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        suffix = uuid4().hex[:6].upper()
        cls.guardian = user("guardian-" + suffix.lower() + "@example.test")
        cls.students = frappe.get_all(
            "Daymark Enrollment",
            filters={"school_class": cls.school["school_class"]},
            pluck="student",
        )
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": cls.school["campus"],
                "user": cls.guardian,
                "school_role": "Guardian",
                "active": 1,
            },
        )
        for student in cls.students[:2]:
            insert_owned(
                "Daymark Guardian Link",
                {
                    "campus": cls.school["campus"],
                    "student": student,
                    "guardian_user": cls.guardian,
                    "verified": 1,
                    "verified_by": cls.school["owner"],
                },
            )
        demo_setup(
            FinanceSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                company_name="Portal Test " + suffix,
                abbreviation=suffix,
            )
        )
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)

    def test_verified_siblings_have_separate_real_balances(self):
        invoice = create_invoice(
            InvoiceCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=self.students[0],
                label="Tuition fee",
                amount="5000",
                posting_date=self.school["day"],
                due_date=self.school["day"],
                charge_reference=str(uuid4()),
            )
        )
        collect_payment(
            PaymentCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                student=self.students[0],
                invoice=invoice.name,
                amount="3000",
                posting_date=self.school["day"],
            )
        )
        frappe.set_user(self.guardian)
        self.assertEqual(len(children(self.school["campus"])), 2)
        first = dashboard(self.school["campus"], self.students[0])
        second = dashboard(self.school["campus"], self.students[1])
        self.assertEqual(first["outstanding"], "2000.00")
        self.assertEqual(second["outstanding"], "0.00")
        self.assertEqual(len(first["receipts"]), 1)
        self.assertEqual(len(second["receipts"]), 0)
        self.assertNotIn("guardians", first)
        self.assertNotIn("customer", first)

    def test_guessed_child_and_foreign_campus_are_denied(self):
        frappe.set_user(self.guardian)
        with self.assertRaises(DomainError):
            dashboard(self.school["campus"], self.students[2])
        with self.assertRaises(DomainError):
            dashboard(self.school["other_campus"], self.students[0])

    def test_relationship_revocation_takes_effect_immediately(self):
        from daymark.identity.access_revision import fingerprint

        frappe.set_user(self.guardian)
        before = fingerprint(self.guardian)
        self.assertEqual(len(children(self.school["campus"])), 2)
        name = frappe.db.get_value(
            "Daymark Guardian Link",
            {
                "campus": self.school["campus"],
                "student": self.students[0],
                "guardian_user": self.guardian,
            },
            "name",
        )
        frappe.db.set_value("Daymark Guardian Link", name, "verified", 0)
        self.assertNotEqual(before, fingerprint(self.guardian))
        self.assertEqual(len(children(self.school["campus"])), 1)
        with self.assertRaises(DomainError):
            dashboard(self.school["campus"], self.students[0])
