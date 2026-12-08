from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from pydantic import ValidationError

from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.core.lookups import Lookup, records
from daymark.tests.fixtures import school_fixtures, user


class TestLookups(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        cls.cashier = user("lookup-" + uuid4().hex[:8] + "@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": cls.school["campus"],
                "user": cls.cashier,
                "school_role": "Cashier",
                "active": 1,
            },
        )
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.cashier)
        self.addCleanup(frappe.db.rollback)

    def query(self, **values):
        return Lookup.model_validate(
            {"campus": self.school["campus"], "purpose": "fees", "kind": "Student", "page_size": 2}
            | values
        )

    def test_pages_search_and_retained_selection_reach_every_authorized_student(self):
        names = []
        for page in range(1, 5):
            result = records(self.query(page=page))
            self.assertEqual(result["total"], 8)
            self.assertEqual(result["has_more"], page < 4)
            names.extend(r.value for r in result["options"])
        self.assertEqual(len(set(names)), 8)
        selected = records(self.query(q=names[-1], selected=names[0]))
        self.assertEqual([r.value for r in selected["options"]], [names[-1]])
        self.assertEqual(selected["selected"].value, names[0])
        self.assertFalse(records(self.query(page=5))["options"])

    def test_role_purpose_foreign_selected_record_and_query_injection_are_denied(self):
        foreign = frappe.db.get_value(
            "Daymark Enrollment", {"campus": self.school["other_campus"]}, "student"
        )
        self.assertIsNone(records(self.query(selected=foreign))["selected"])
        self.assertEqual(records(self.query(q="' OR 1=1 --"))["total"], 0)
        for values in [
            {"campus": self.school["other_campus"]},
            {"purpose": "accounting"},
            {"kind": "Item"},
        ]:
            with self.assertRaises(DomainError):
                records(self.query(**values))
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            records(self.query())

    def test_pagination_and_dynamic_table_input_are_rejected(self):
        for values in [
            {"page_size": 101},
            {"page": 0},
            {"q": "a" * 101},
            {"kind": "User"},
            {"purpose": "school"},
        ]:
            with self.assertRaises(ValidationError):
                self.query(**values)
