from decimal import Decimal
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import DomainError
from daymark.core.money import money
from daymark.fees.configuration import demo_setup, settings_for
from daymark.fees.schemas import FinanceSetup
from daymark.inventory import configuration, counts, movements, queries
from daymark.inventory.policies import balance, settings
from daymark.inventory.schemas import (
    CatalogCommand,
    ConfigureCommand,
    CountCommand,
    CountReview,
    MoveCommand,
    PriceCommand,
    ReorderCommand,
)
from daymark.study_packs import services as packs
from daymark.study_packs.schemas import PackCommand
from daymark.tests.fixtures import school_fixtures, user


def inventory_fixture(cls):
    cls.school = school_fixtures()
    suffix = uuid4().hex[:6].upper()
    demo_setup(
        FinanceSetup(
            campus=cls.school["campus"],
            idempotency_key=str(uuid4()),
            company_name="Daymark Stock Test " + suffix,
            abbreviation=suffix,
        )
    )
    finance = settings_for(cls.school["campus"])
    cls.company = finance.company
    other = frappe.get_doc("Daymark Campus", cls.school["other_campus"])
    other.company = finance.company
    other.cost_center = finance.cost_center
    save_owned(other)
    insert_owned(
        "Daymark Finance Settings",
        {
            k: finance.get(k)
            for k in [
                "company",
                "cost_center",
                "receivable_account",
                "income_account",
                "cash_account",
                "deposit_account",
                "approved_by",
                "enabled",
            ]
        }
        | {"campus": other.name},
    )
    for campus in [cls.school["campus"], cls.school["other_campus"]]:
        configuration.configure(
            ConfigureCommand(
                campus=campus,
                idempotency_key=str(uuid4()),
                warehouse_name="School store",
                adjustment_account=frappe.db.get_value(
                    "Company", finance.company, "stock_adjustment_account"
                ),
            )
        )
    cls.inventory = user("inventory-" + suffix.lower() + "@example.test")
    insert_owned(
        "Daymark Campus Membership",
        {
            "campus": cls.school["campus"],
            "user": cls.inventory,
            "school_role": "Inventory",
            "active": 1,
        },
    )
    cls.items = []
    for sku, title, price in [
        ("BOOK-A", "Book A", 3500),
        ("BOOK-B", "Book B", 500),
        ("NOTE", "Notebook", 300),
    ]:
        cls.items.append(
            configuration.create_item(
                CatalogCommand(
                    campus=cls.school["campus"],
                    idempotency_key=str(uuid4()),
                    sku=sku,
                    title=title,
                    selling_price=price,
                )
            )
        )
    frappe.db.commit()


class TestInventory(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        inventory_fixture(cls)

    def base(self, campus=None):
        return {"campus": campus or self.school["campus"], "idempotency_key": str(uuid4())}

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        self.config = settings(self.school["campus"])
        self.a, self.b, self.n = [i["item"] for i in self.items]

    def receive(self):
        data = MoveCommand(
            **self.base(),
            kind="Material Receipt",
            reason="Approved synthetic opening stock",
            lines=[
                {"item": self.a, "quantity": 10, "unit_cost": 2000},
                {"item": self.b, "quantity": 10, "unit_cost": 300},
                {"item": self.n, "quantity": 20, "unit_cost": 200},
            ],
        )
        result = movements.move(data)
        self.assertEqual(movements.move(data), result)
        return result

    def test_receipt_issue_and_native_ledgers_reconcile(self):
        result = self.receive()
        self.assertEqual(balance(self.a, self.config.warehouse).actual_qty, 10)
        self.assertEqual(
            money(balance(self.a, self.config.warehouse).stock_value), Decimal("20000")
        )
        frappe.set_user(self.inventory)
        issued = movements.move(
            MoveCommand(
                **self.base(),
                kind="Material Issue",
                reason="Issued two books to the school library",
                lines=[{"item": self.a, "quantity": 2}],
            )
        )
        self.assertEqual(balance(self.a, self.config.warehouse).actual_qty, 8)
        for voucher, amount in [(result["stock_entry"], 27000), (issued["stock_entry"], 4000)]:
            ledger = frappe.get_all(
                "GL Entry",
                filters={"voucher_no": voucher, "is_cancelled": 0},
                fields=["debit", "credit"],
            )
            self.assertEqual(sum(money(r.debit) for r in ledger), money(amount))
            self.assertEqual(sum(money(r.credit) for r in ledger), money(amount))
        self.assertEqual(
            frappe.db.count(
                "Stock Entry", {"custom_daymark_campus": self.school["campus"], "docstatus": 1}
            ),
            2,
        )

    def test_transfer_preserves_company_stock_and_denies_foreign_campus(self):
        self.receive()
        destination = settings(self.school["other_campus"])
        command = MoveCommand(
            **self.base(),
            kind="Material Transfer",
            target_campus=self.school["other_campus"],
            reason="Approved campus stock transfer",
            lines=[{"item": self.a, "quantity": 3}],
        )
        result = movements.move(command)
        self.assertEqual(movements.move(command), result)
        self.assertEqual(balance(self.a, self.config.warehouse).actual_qty, 7)
        self.assertEqual(balance(self.a, destination.warehouse).actual_qty, 3)
        self.assertEqual(
            money(
                balance(self.a, self.config.warehouse).stock_value
                + balance(self.a, destination.warehouse).stock_value
            ),
            Decimal("20000"),
        )
        frappe.set_user(self.inventory)
        with self.assertRaises(DomainError):
            movements.move(command.model_copy(update={"idempotency_key": str(uuid4())}))
        with self.assertRaises(DomainError):
            queries.workspace(self.school["other_campus"])

    def test_negative_stock_and_unapproved_prices_are_rejected(self):
        self.receive()
        frappe.set_user(self.inventory)
        with self.assertRaises(DomainError):
            movements.move(
                MoveCommand(
                    **self.base(),
                    kind="Material Issue",
                    reason="Invalid excess stock issue",
                    lines=[{"item": self.a, "quantity": 11}],
                )
            )
        with self.assertRaises(DomainError):
            configuration.price(
                PriceCommand(
                    **self.base(),
                    catalog_item=self.items[0]["catalog_item"],
                    expected_revision=1,
                    selling_price=1,
                    reason="Unauthorized selling-price change",
                )
            )
        self.assertEqual(balance(self.a, self.config.warehouse).actual_qty, 10)

    def test_monthly_count_requires_independent_approval_and_retries_once(self):
        self.receive()
        frappe.set_user(self.inventory)
        counted = counts.submit(
            CountCommand(
                **self.base(),
                rows=[{"item": self.a, "counted_quantity": 9}],
                reason="One damaged copy found during the physical count",
            )
        )
        command = CountReview(
            **self.base(),
            count=counted["count"],
            expected_revision=1,
            action="Approve",
            reason="Reviewed physical count and damage record",
        )
        with self.assertRaises(DomainError):
            counts.review(command)
        frappe.set_user(self.school["owner"])
        result = counts.review(command)
        self.assertEqual(counts.review(command), result)
        self.assertEqual(balance(self.a, self.config.warehouse).actual_qty, 9)
        self.assertEqual(
            frappe.db.count(
                "Stock Reconciliation",
                {"custom_daymark_campus": self.school["campus"], "docstatus": 1},
            ),
            1,
        )
        ledger = frappe.get_all(
            "GL Entry",
            filters={"voucher_no": result["reconciliation"], "is_cancelled": 0},
            fields=["debit", "credit"],
        )
        self.assertEqual(sum(money(r.debit) for r in ledger), Decimal("2000"))
        self.assertEqual(sum(money(r.credit) for r in ledger), Decimal("2000"))

    def test_stock_movement_after_count_requires_rejection_and_recount(self):
        self.receive()
        frappe.set_user(self.inventory)
        first = counts.submit(
            CountCommand(
                **self.base(),
                rows=[{"item": self.a, "counted_quantity": 9}],
                reason="Monthly count before an intervening movement",
            )
        )
        movements.move(
            MoveCommand(
                **self.base(),
                kind="Material Issue",
                reason="Book issued after the count",
                lines=[{"item": self.a, "quantity": 1}],
            )
        )
        frappe.set_user(self.school["owner"])
        command = CountReview(
            **self.base(),
            count=first["count"],
            expected_revision=1,
            action="Approve",
            reason="Review the completed physical stock count",
        )
        with self.assertRaises(DomainError):
            counts.review(command)
        counts.review(
            command.model_copy(update={"idempotency_key": str(uuid4()), "action": "Reject"})
        )
        frappe.set_user(self.inventory)
        again = counts.submit(
            CountCommand(
                **self.base(),
                expected_revision=2,
                rows=[{"item": self.a, "counted_quantity": 9}],
                reason="Recount after stock issue now agrees with ledger",
            )
        )
        frappe.set_user(self.school["owner"])
        result = counts.review(
            CountReview(
                **self.base(),
                count=again["count"],
                expected_revision=3,
                action="Approve",
                reason="Recount independently verified",
            )
        )
        self.assertEqual(result["state"], "Approved")
        self.assertIsNone(result["reconciliation"])
        self.assertEqual(
            frappe.db.count(
                "Stock Reconciliation", {"custom_daymark_campus": self.school["campus"]}
            ),
            0,
        )

    def test_pack_version_preserves_component_allocations_and_no_pack_stock(self):
        command = PackCommand(
            **self.base(),
            pack_code="GRADE-7",
            title="Grade 7 study pack",
            expected_version=0,
            components=[
                {"item": self.a, "quantity": 1, "unit_selling_price": 3500},
                {"item": self.b, "quantity": 1, "unit_selling_price": 500},
                {"item": self.n, "quantity": 2, "unit_selling_price": 300},
            ],
        )
        first = packs.create(command)
        self.assertEqual(first["selling_price"], "4600.00")
        self.assertEqual(packs.create(command), first)
        expanded = packs.expand(self.company, first["pack"], 10)
        self.assertEqual([r["quantity"] for r in expanded], [10, 10, 20])
        second = packs.create(
            command.model_copy(
                update={
                    "idempotency_key": str(uuid4()),
                    "expected_version": 1,
                    "title": "Grade 7 updated pack",
                }
            )
        )
        self.assertEqual(second["version"], 2)
        self.assertEqual(packs.expand(self.company, first["pack"], 10), expanded)
        self.assertFalse(frappe.db.exists("Item", first["pack"]))
        with self.assertRaises(DomainError):
            packs.create(command.model_copy(update={"idempotency_key": str(uuid4())}))

    def test_campus_reorder_versions_advise_without_posting_stock(self):
        from daymark.inventory import reorder

        self.receive()
        before = frappe.db.count("Stock Ledger Entry", {"warehouse": self.config.warehouse})
        data = ReorderCommand(
            **self.base(),
            item=self.a,
            expected_version=0,
            reorder_at=10,
            target_quantity=25,
            reason="Approved campus book reserve",
        )
        result = reorder.approve(data)
        self.assertEqual(reorder.approve(data), result)
        row = next(r for r in queries.workspace(self.school["campus"])["items"] if r.item == self.a)
        self.assertTrue(row.reorder_needed)
        self.assertEqual(row.suggested_quantity, 15)
        other = next(
            r for r in queries.workspace(self.school["other_campus"])["items"] if r.item == self.a
        )
        self.assertIsNone(other.reorder)
        newer = data.model_copy(
            update={"idempotency_key": str(uuid4()), "expected_version": 1, "reorder_at": 5}
        )
        reorder.approve(newer)
        self.assertEqual(
            frappe.db.count("Daymark Reorder Policy", {"campus": data.campus, "item": self.a}), 2
        )
        row = next(r for r in queries.workspace(data.campus)["items"] if r.item == self.a)
        self.assertFalse(row.reorder_needed)
        self.assertEqual(
            frappe.db.count("Stock Ledger Entry", {"warehouse": self.config.warehouse}), before
        )
        with self.assertRaises(DomainError):
            reorder.approve(data.model_copy(update={"idempotency_key": str(uuid4())}))
        with self.assertRaises(frappe.PermissionError):
            save_owned(frappe.get_doc("Daymark Reorder Policy", result["policy"]))

    def test_inventory_officer_can_read_but_cannot_approve_reorder_policy(self):
        from daymark.inventory import reorder

        frappe.set_user(self.inventory)
        self.assertEqual(len(queries.workspace(self.school["campus"])["items"]), 3)
        with self.assertRaises(DomainError):
            reorder.approve(
                ReorderCommand(
                    **self.base(),
                    item=self.a,
                    expected_version=0,
                    reorder_at=0,
                    target_quantity=10,
                    reason="Unauthorized stock policy",
                )
            )
        with self.assertRaises(DomainError):
            queries.workspace(self.school["other_campus"])
