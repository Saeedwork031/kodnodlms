from datetime import date
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.core.money import money
from daymark.fees import queries as fee_queries
from daymark.fees import transactions
from daymark.fees.schemas import InvoiceCommand as FeeInvoice
from daymark.inventory import movements
from daymark.inventory.policies import balance, settings
from daymark.inventory.schemas import MoveCommand
from daymark.purchasing import posting, queries, requests
from daymark.purchasing.schemas import (
    ApprovalCommand,
    BillCommand,
    PayCommand,
    ReceiptCommand,
    RequestCommand,
    SupplierCommand,
)
from daymark.purchasing.schemas import (
    ReturnCommand as PurchaseReturn,
)
from daymark.sales import returns, services
from daymark.sales.schemas import AllocateCommand, InvoiceCommand, ReturnCommand, SaleCommand
from daymark.study_packs import services as packs
from daymark.study_packs.schemas import PackCommand
from daymark.tests.fixtures import user
from daymark.tests.test_inventory import inventory_fixture


class TestCommerce(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        inventory_fixture(cls)
        cls.procurement = user("procurement-" + uuid4().hex[:8] + "@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": cls.school["campus"],
                "user": cls.procurement,
                "school_role": "Procurement",
                "active": 1,
            },
        )
        cls.supplier = requests.supplier(
            SupplierCommand(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                title="Synthetic School Supplies",
            )
        )["supplier"]
        cls.students = frappe.get_all(
            "Daymark Enrollment",
            filters={"campus": cls.school["campus"]},
            pluck="student",
            order_by="student",
        )
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        self.a, self.b, self.n = [r["item"] for r in self.items]
        self.config = settings(self.school["campus"])

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def pack(self):
        return packs.create(
            PackCommand(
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
        )["pack"]

    def request_order(self):
        pack = self.pack()
        frappe.set_user(self.procurement)
        command = RequestCommand(
            **self.base(),
            supplier=self.supplier,
            needed_on=date.today(),
            reason="Approved fixture purchase of ten study packs",
            pack=pack,
            pack_quantity=10,
            lines=[
                {"item": self.a, "quantity": 10, "unit_cost": 2000},
                {"item": self.b, "quantity": 10, "unit_cost": 300},
                {"item": self.n, "quantity": 20, "unit_cost": 200},
            ],
        )
        request = requests.create(command)
        self.assertEqual(requests.create(command), request)
        frappe.set_user(self.school["owner"])
        approval = ApprovalCommand(
            **self.base(),
            request=request["request"],
            expected_revision=1,
            action="Approve",
            reason="Budget and quantities independently verified",
        )
        approved = requests.approve(approval)
        self.assertEqual(requests.approve(approval), approved)
        return request["request"], frappe.get_doc("Purchase Order", approved["order"])

    def receive_order(self, request, order, multiplier=1):
        command = ReceiptCommand(
            **self.base(),
            request=request,
            reason="Checked quantities on delivery",
            lines=[
                {"source_line": r.name, "quantity": int(r.qty * multiplier)} for r in order.items
            ],
        )
        result = posting.receive(command)
        self.assertEqual(posting.receive(command), result)
        return frappe.get_doc("Purchase Receipt", result["document"])

    def assert_balanced(self, voucher, expected=None):
        rows = frappe.get_all(
            "GL Entry",
            filters={"voucher_no": voucher, "is_cancelled": 0},
            fields=["debit", "credit"],
        )
        debit, credit = sum(money(r.debit) for r in rows), sum(money(r.credit) for r in rows)
        self.assertTrue(rows)
        self.assertEqual(debit, credit)
        if expected is not None:
            self.assertEqual(debit, money(expected))

    def test_purchase_ten_sets_return_one_bill_nine_and_pay_once(self):
        request, order = self.request_order()
        receipt = self.receive_order(request, order)
        returned = posting.return_goods(
            PurchaseReturn(
                **self.base(),
                request=request,
                receipt=receipt.name,
                reason="One complete set returned before supplier billing",
                lines=[
                    {"source_line": r.name, "quantity": 2 if r.item_code == self.n else 1}
                    for r in receipt.items
                ],
            )
        )
        for item, qty in [(self.a, 9), (self.b, 9), (self.n, 18)]:
            self.assertEqual(balance(item, self.config.warehouse).actual_qty, qty)
        bill = BillCommand(
            **self.base(),
            request=request,
            receipt=receipt.name,
            bill_number="SUP-001",
            bill_date=date.today(),
            due_date=date.today(),
            reason="Bill the nine net received sets",
            lines=[
                {"source_line": r.name, "quantity": 18 if r.item_code == self.n else 9}
                for r in receipt.items
            ],
        )
        invoiced = posting.bill(bill)
        self.assertEqual(posting.bill(bill), invoiced)
        self.assertEqual(invoiced["amount"], "24300.00")
        invoice = frappe.get_doc("Purchase Invoice", invoiced["document"])
        self.assertEqual(invoice.update_stock, 0)
        self.assertEqual(money(invoice.outstanding_amount), Decimal("24300"))
        paid_command = PayCommand(
            **self.base(),
            request=request,
            invoice=invoice.name,
            amount=24300,
            method="Cash",
            reference="Synthetic supplier settlement 001",
        )
        paid = posting.pay(paid_command)
        self.assertEqual(posting.pay(paid_command), paid)
        self.assertNotIn(
            paid["document"],
            [r.name for r in fee_queries.workspace(self.school["campus"])["receipts"]],
        )
        self.assertFalse(frappe.has_permission("Supplier", "read", doc=self.supplier))
        self.assertFalse(frappe.has_permission("Purchase Invoice", "read", doc=invoice.name))
        self.assertEqual(
            money(frappe.db.get_value("Purchase Invoice", invoice.name, "outstanding_amount")),
            Decimal(0),
        )
        for voucher, amount in [
            (receipt.name, 27000),
            (returned["document"], 2700),
            (invoice.name, 24300),
            (paid["document"], 24300),
        ]:
            self.assert_balanced(voucher, amount)
        self.assertEqual(frappe.db.count("Stock Ledger Entry", {"voucher_no": invoice.name}), 0)
        detail = queries.detail(self.school["campus"], request)
        self.assertEqual([r["available"] for r in detail["receipts"][0]["rows"]], [0, 0, 0])

    def test_partial_receipt_over_receipt_billing_and_duplicate_supplier_number(self):
        request, order = self.request_order()
        receipt = self.receive_order(request, order, 0.5)
        with self.assertRaises(DomainError):
            self.receive_order(request, order)
        bill = BillCommand(
            **self.base(),
            request=request,
            receipt=receipt.name,
            bill_number="SUP-002",
            bill_date=date.today(),
            due_date=date.today(),
            reason="Partial delivery invoice",
            lines=[{"source_line": r.name, "quantity": int(r.qty) + 1} for r in receipt.items],
        )
        with self.assertRaises(DomainError):
            posting.bill(bill)
        good = bill.model_copy(
            update={
                "lines": [
                    r.model_copy(update={"quantity": int(receipt.items[i].qty)})
                    for i, r in enumerate(bill.lines)
                ]
            }
        )
        posting.bill(good)
        more = self.receive_order(request, order, 0.5)
        duplicate = BillCommand(
            **self.base(),
            request=request,
            receipt=more.name,
            bill_number="sup-002",
            bill_date=date.today(),
            due_date=date.today(),
            reason="Duplicate number must be rejected",
            lines=[{"source_line": r.name, "quantity": int(r.qty)} for r in more.items],
        )
        with self.assertRaises(DomainError):
            posting.bill(duplicate)
        self.assertEqual(
            frappe.db.count(
                "Purchase Invoice", {"custom_daymark_campus": self.school["campus"], "docstatus": 1}
            ),
            1,
        )

    def test_request_permissions_urgent_policy_and_failed_post_are_atomic(self):
        request, order = self.request_order()
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            queries.detail(self.school["campus"], request)
        frappe.set_user(self.procurement)
        with self.assertRaises(DomainError):
            requests.approve(
                ApprovalCommand(
                    **self.base(),
                    request=request,
                    expected_revision=2,
                    action="Approve",
                    reason="Procurement cannot approve",
                )
            )
        with self.assertRaises(DomainError):
            requests.create(
                RequestCommand(
                    **self.base(),
                    supplier=self.supplier,
                    needed_on=date.today(),
                    reason="Urgent policy remains unconfigured",
                    urgent=True,
                    lines=[{"item": self.a, "quantity": 1, "unit_cost": 2000}],
                )
            )
        frappe.set_user(self.school["owner"])
        original = posting.record
        with patch(
            "daymark.purchasing.posting.record",
            side_effect=RuntimeError("Simulated failure after posting"),
        ):
            with self.assertRaises(RuntimeError):
                self.receive_order(request, order)
        self.assertEqual(
            frappe.db.count("Purchase Receipt", {"custom_daymark_campus": self.school["campus"]}), 0
        )
        self.assertEqual(balance(self.a, self.config.warehouse).actual_qty, 0)
        self.assertIs(posting.record, original)

    def stock_for_sales(self):
        pack = self.pack()
        movements.move(
            MoveCommand(
                **self.base(),
                kind="Material Receipt",
                reason="Synthetic opening quantities",
                lines=[
                    {"item": self.a, "quantity": 10, "unit_cost": 2000},
                    {"item": self.b, "quantity": 10, "unit_cost": 300},
                    {"item": self.n, "quantity": 20, "unit_cost": 200},
                ],
            )
        )
        return pack

    def test_pack_sale_return_book_and_allocate_credit_without_cash(self):
        pack = self.stock_for_sales()
        cmd = SaleCommand(
            **self.base(), student=self.students[0], pack=pack, reason="Grade 7 school study pack"
        )
        sale = services.create(cmd)
        self.assertEqual(services.create(cmd), sale)
        self.assertEqual(sale["amount"], "4600.00")
        self.assertEqual(
            [balance(i, self.config.warehouse).actual_qty for i in [self.a, self.b, self.n]],
            [9, 9, 18],
        )
        self.assertEqual(frappe.db.count("Stock Ledger Entry", {"voucher_no": sale["invoice"]}), 0)
        delivery = frappe.get_doc("Delivery Note", sale["delivery"])
        source = next(r for r in delivery.items if r.item_code == self.a)
        command = ReturnCommand(
            **self.base(),
            sale=sale["sale"],
            reason="Book A returned in usable condition",
            lines=[{"source_line": source.name, "quantity": 1}],
        )
        credit = returns.return_goods(command)
        self.assertEqual(returns.return_goods(command), credit)
        self.assertEqual(credit["amount"], "3500.00")
        self.assertEqual(
            [balance(i, self.config.warehouse).actual_qty for i in [self.a, self.b, self.n]],
            [10, 9, 18],
        )
        self.assertEqual(
            money(
                frappe.db.get_value("Sales Invoice", credit["credit_note"], "outstanding_amount")
            ),
            Decimal("-3500"),
        )
        fee = transactions.create_invoice(
            FeeInvoice(
                **self.base(),
                student=self.students[0],
                posting_date=date.today(),
                due_date=date.today(),
                amount=4600,
                label="December fee",
                charge_reference="fixture-fee-4600",
            )
        )
        cash_before = frappe.db.count(
            "Payment Entry", {"custom_daymark_campus": self.school["campus"]}
        )
        allocate = AllocateCommand(
            **self.base(),
            student=self.students[0],
            credit_note=credit["credit_note"],
            invoice=fee.name,
            amount=3500,
            reason="Apply returned-book credit to the December fee",
        )
        allocated = returns.allocate(allocate)
        self.assertEqual(returns.allocate(allocate), allocated)
        self.assertEqual(allocated["outstanding"], "1100.00")
        self.assertEqual(allocated["remaining_credit"], "0.00")
        self.assertEqual(
            frappe.db.count("Payment Entry", {"custom_daymark_campus": self.school["campus"]}),
            cash_before,
        )
        for voucher in [
            sale["delivery"],
            sale["invoice"],
            credit["credit_note"],
            credit["delivery_return"],
            allocated["journal_entry"],
        ]:
            self.assert_balanced(voucher)
        accounts = frappe.get_all(
            "GL Entry",
            filters={"voucher_no": allocated["journal_entry"], "is_cancelled": 0},
            pluck="account",
        )
        self.assertEqual(set(accounts), {frappe.get_doc("Sales Invoice", fee.name).debit_to})
        with self.assertRaises(DomainError):
            returns.allocate(allocate.model_copy(update={"idempotency_key": str(uuid4())}))
        with self.assertRaises(DomainError):
            returns.return_goods(command.model_copy(update={"idempotency_key": str(uuid4())}))

    def test_separate_delivery_and_invoice_snapshot_and_insufficient_stock(self):
        pack = self.stock_for_sales()
        sale = services.create(
            SaleCommand(
                **self.base(),
                student=self.students[0],
                pack=pack,
                invoice_now=False,
                reason="Deliver first and invoice after checking",
            )
        )
        self.assertIsNone(sale["invoice"])
        packs.create(
            PackCommand(
                **self.base(),
                pack_code="GRADE-7",
                title="New composition",
                expected_version=1,
                components=[{"item": self.b, "quantity": 1, "unit_selling_price": 500}],
            )
        )
        command = InvoiceCommand(**self.base(), sale=sale["sale"])
        billed = services.invoice(command)
        self.assertEqual(services.invoice(command), billed)
        self.assertEqual(billed["amount"], "4600.00")
        self.assertEqual(balance(self.a, self.config.warehouse).actual_qty, 9)
        self.assertEqual(
            frappe.db.count("Stock Ledger Entry", {"voucher_no": billed["invoice"]}), 0
        )
        with self.assertRaises(DomainError):
            services.create(
                SaleCommand(
                    **self.base(),
                    student=self.students[0],
                    lines=[{"item": self.a, "quantity": 10}],
                    reason="Excess sale must fail",
                )
            )

    def test_return_and_credit_deny_foreign_student_and_wrong_source(self):
        pack = self.stock_for_sales()
        sale = services.create(
            SaleCommand(
                **self.base(),
                student=self.students[0],
                pack=pack,
                reason="Authorized original sale",
            )
        )
        delivery = frappe.get_doc("Delivery Note", sale["delivery"])
        source = next(r for r in delivery.items if r.item_code == self.a)
        with self.assertRaises(DomainError):
            returns.return_goods(
                ReturnCommand(
                    **self.base(),
                    sale=sale["sale"],
                    reason="Wrong source row",
                    lines=[{"source_line": "unrelated-row", "quantity": 1}],
                )
            )
        returned = returns.return_goods(
            ReturnCommand(
                **self.base(),
                sale=sale["sale"],
                reason="Return one Book A",
                lines=[{"source_line": source.name, "quantity": 1}],
            )
        )
        fee = transactions.create_invoice(
            FeeInvoice(
                **self.base(),
                student=self.students[1],
                amount=4600,
                posting_date=date.today(),
                due_date=date.today(),
                label="Another child fee",
                charge_reference="other-child-fee",
            )
        )
        with self.assertRaises(DomainError):
            returns.allocate(
                AllocateCommand(
                    **self.base(),
                    student=self.students[0],
                    credit_note=returned["credit_note"],
                    invoice=fee.name,
                    amount=3500,
                    reason="Cross-child allocation must be rejected",
                )
            )
        frappe.set_user(self.inventory)
        with self.assertRaises(DomainError):
            returns.return_goods(
                ReturnCommand(
                    **self.base(),
                    sale=sale["sale"],
                    reason="Stock role cannot approve credit",
                    lines=[{"source_line": source.name, "quantity": 1}],
                )
            )

    def test_urgent_policy_limit_independent_approval_and_native_order_retry(self):
        from daymark.purchasing.schemas import UrgentPolicyCommand
        from daymark.purchasing.urgent import approve_policy

        policy = UrgentPolicyCommand(
            **self.base(),
            effective_from=date.today(),
            urgent_enabled=True,
            urgent_limit=5000,
            expected_version=0,
            reason="Owner approved expedited independent review within budget",
        )
        self.assertEqual(approve_policy(policy), approve_policy(policy))
        frappe.set_user(self.procurement)
        fields = dict(
            supplier=self.supplier,
            needed_on=date.today(),
            reason="Emergency replacement of damaged classroom books",
            urgent=True,
        )
        with self.assertRaises(DomainError):
            requests.create(
                RequestCommand(
                    **self.base(),
                    **fields,
                    lines=[{"item": self.a, "quantity": 3, "unit_cost": 2000}],
                )
            )
        command = RequestCommand(
            **self.base(), **fields, lines=[{"item": self.a, "quantity": 2, "unit_cost": 2000}]
        )
        result = requests.create(command)
        self.assertEqual(requests.create(command), result)
        self.assertEqual(
            frappe.db.get_value("Daymark Purchase Request", result["request"], "state"), "Pending"
        )
        self.assertFalse(
            frappe.db.get_value("Daymark Purchase Request", result["request"], "purchase_order")
        )
        frappe.set_user(self.school["owner"])
        approval = ApprovalCommand(
            **self.base(),
            request=result["request"],
            expected_revision=1,
            action="Approve",
            reason="Urgency and approved limit independently checked",
        )
        posted = requests.approve(approval)
        self.assertEqual(requests.approve(approval), posted)
        self.assertEqual(frappe.db.get_value("Purchase Order", posted["order"], "docstatus"), 1)
        self.assertEqual(
            money(frappe.db.get_value("Purchase Order", posted["order"], "grand_total")), 4000
        )

    def test_changed_urgent_policy_invalidates_pending_review(self):
        from daymark.purchasing.schemas import UrgentPolicyCommand
        from daymark.purchasing.urgent import approve_policy

        approve_policy(
            UrgentPolicyCommand(
                **self.base(),
                effective_from=date.today(),
                urgent_enabled=True,
                urgent_limit=5000,
                expected_version=0,
                reason="Approved emergency spending envelope",
            )
        )
        frappe.set_user(self.procurement)
        result = requests.create(
            RequestCommand(
                **self.base(),
                supplier=self.supplier,
                needed_on=date.today(),
                reason="Urgent classroom repair materials required",
                urgent=True,
                lines=[{"item": self.a, "quantity": 1, "unit_cost": 2000}],
            )
        )
        frappe.set_user(self.school["owner"])
        approve_policy(
            UrgentPolicyCommand(
                **self.base(),
                effective_from=date.today(),
                urgent_enabled=False,
                urgent_limit=0,
                expected_version=1,
                reason="Emergency policy suspended pending budget review",
            )
        )
        with self.assertRaises(DomainError):
            requests.approve(
                ApprovalCommand(
                    **self.base(),
                    request=result["request"],
                    expected_revision=1,
                    action="Approve",
                    reason="Attempt under suspended urgent policy",
                )
            )
        self.assertFalse(
            frappe.db.get_value("Daymark Purchase Request", result["request"], "purchase_order")
        )
