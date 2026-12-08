import csv
import io
from datetime import date
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.accounting.policies import configure
from daymark.accounting.schemas import PolicyCommand
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.employees.schemas import EmployeeCommand
from daymark.employees.services import create
from daymark.fees.configuration import settings_for
from daymark.imports import queries, services, worker
from daymark.imports.schemas import PageQuery, ReviewCommand, StageCommand
from daymark.tests.fixtures import user
from daymark.tests.test_people import people_fixture


class TestOperationalImports(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        people_fixture(cls)
        cls.config = settings_for(cls.school["campus"])
        cls.accountant = user("import-accountant-" + uuid4().hex[:12] + "@example.test")
        cls.principal = user("import-principal-" + uuid4().hex[:12] + "@example.test")
        for identity, role in [(cls.accountant, "Accountant"), (cls.principal, "Principal")]:
            insert_owned(
                "Daymark Campus Membership",
                {
                    "campus": cls.school["campus"],
                    "user": identity,
                    "school_role": role,
                    "active": 1,
                },
            )
        cls.opening = frappe.db.get_value(
            "Account",
            {"company": cls.config.company, "account_type": "Temporary", "is_group": 0},
            "name",
        )
        configure(
            PolicyCommand(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                principal_limit=10000,
                approval_days=7,
                journal_accounts=[cls.config.cash_account],
                opening_account=cls.opening,
                reason="Reviewed synthetic opening balance policy",
            )
        )
        cls.student = frappe.db.get_value(
            "Daymark Enrollment", {"campus": cls.school["campus"]}, "student"
        )
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.hr)
        self.employee = create(
            EmployeeCommand(
                **self.base(),
                first_name="Import",
                last_name="Staff",
                date_of_birth=date(1990, 1, 1),
                gender="Female",
                date_of_joining=self.year_start,
                user=self.school["teacher"],
                manager=self.school["owner"],
                employee_number="IMP-001",
            )
        )["employee"]

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def stage(self, kind, rows):
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        command = StageCommand(
            **self.base(), kind=kind, source_system="legacy", csv_text=stream.getvalue()
        )
        result = services.stage(command)
        self.assertEqual(services.stage(command), result)
        return result["batch"]

    def detail(self, batch):
        return queries.detail(PageQuery(campus=self.school["campus"], batch=batch))

    def review(self, batch, action="Approve"):
        with patch("frappe.enqueue"):
            return services.review(
                ReviewCommand(
                    **self.base(),
                    batch=batch,
                    expected_revision=self.detail(batch)["revision"],
                    action=action,
                    reason="Reviewed original source records",
                )
            )

    def staff_row(self, **updates):
        return {
            "external_id": "DAY-1",
            "employee": self.employee,
            "attendance_date": str(self.school["day"]),
            "status": "Half Day",
            "reason": "Checked the signed staff register",
            "campus": self.school["campus"],
            **updates,
        }

    def opening_row(self, **updates):
        return {
            "external_id": "INV-1",
            "student": self.student,
            "amount": "5000.00",
            "posting_date": str(self.school["day"]),
            "due_date": str(self.school["day"]),
            "source_reference": "OLD-INVOICE-1",
            "reason": "Confirmed original unpaid invoice",
            "campus": self.school["campus"],
            **updates,
        }

    def test_staff_dry_run_rejects_bad_rows_and_retries_without_duplicate_days(self):
        rows = [
            self.staff_row(),
            self.staff_row(external_id="FOREIGN", employee="unknown"),
            self.staff_row(external_id="BAD", attendance_date="not-a-date"),
            self.staff_row(
                external_id="OTHER", campus=self.school["other_campus"], employee="foreign"
            ),
        ]
        batch = self.stage("Staff Attendance", rows)
        self.assertEqual(self.detail(batch)["counts"]["Ready"], 1)
        self.assertEqual(self.detail(batch)["counts"]["Rejected"], 3)
        self.assertEqual(frappe.db.count("Attendance", {"employee": self.employee}), 0)
        frappe.set_user(self.school["owner"])
        self.review(batch)
        self.assertTrue(worker.process_batch(batch))
        self.assertFalse(worker.process_batch(batch))
        native = frappe.get_doc("Attendance", self.detail(batch)["rows"][0].record_name)
        self.assertEqual(
            (native.docstatus, native.status, native.working_hours), (1, "Half Day", 4)
        )
        repeated = self.stage("Staff Attendance", [self.staff_row()])
        self.assertEqual(self.detail(repeated)["counts"]["Skipped"], 1)
        changed = self.stage("Staff Attendance", [self.staff_row(status="Present")])
        self.assertEqual(self.detail(changed)["counts"]["Rejected"], 1)
        self.assertEqual(
            frappe.db.count("Attendance", {"employee": self.employee, "docstatus": 1}), 1
        )

    def test_staff_closed_month_and_duplicate_workday_cannot_be_imported(self):
        batch = self.stage(
            "Staff Attendance", [self.staff_row(), self.staff_row(external_id="SAME-DAY")]
        )
        self.assertEqual(self.detail(batch)["counts"]["Rejected"], 2)
        batch = self.stage("Staff Attendance", [self.staff_row()])
        frappe.set_user(self.school["owner"])
        self.review(batch)
        insert_owned(
            "Daymark Staff Period",
            {
                "campus": self.school["campus"],
                "period": str(self.school["day"])[:7],
                "state": "Finalized",
                "revision": 1,
            },
        )
        worker.process_batch(batch)
        self.assertEqual(self.detail(batch)["counts"]["Rejected"], 1)
        self.assertEqual(frappe.db.count("Attendance", {"employee": self.employee}), 0)

    def test_opening_independent_approval_posts_once_and_balances_native_ledger(self):
        frappe.set_user(self.accountant)
        accounts_before = frappe.db.count(
            "Daymark Student Account", {"campus": self.school["campus"]}
        )
        batch = self.stage(
            "Opening Balances",
            [
                self.opening_row(),
                self.opening_row(
                    external_id="BAD-DUE", source_reference="BAD-REF", due_date="2020-01-01"
                ),
            ],
        )
        self.assertEqual(self.detail(batch)["counts"]["Rejected"], 1)
        self.assertEqual(
            frappe.db.count("Daymark Student Account", {"campus": self.school["campus"]}),
            accounts_before,
        )
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_campus": self.school["campus"]}), 0
        )
        frappe.set_user(self.school["owner"])
        self.review(batch)
        worker.process_batch(batch)
        detail = self.detail(batch)
        self.assertEqual(detail["counts"]["Accepted"], 1)
        invoice = frappe.get_doc("Sales Invoice", detail["rows"][0].record_name)
        self.assertEqual(
            (invoice.docstatus, invoice.grand_total, invoice.is_opening), (1, 5000, "Yes")
        )
        self.assertEqual(str(invoice.posting_date), str(self.school["day"]))
        gl = frappe.get_all(
            "GL Entry",
            filters={"voucher_no": invoice.name, "is_cancelled": 0},
            fields=["debit", "credit", "account"],
        )
        self.assertEqual(sum(r.debit for r in gl), 5000)
        self.assertEqual(sum(r.credit for r in gl), 5000)
        self.assertTrue(any(r.account == self.opening and r.credit == 5000 for r in gl))
        repeated = self.stage("Opening Balances", [self.opening_row()])
        self.assertEqual(self.detail(repeated)["counts"]["Skipped"], 1)
        self.assertEqual(frappe.db.count("Daymark Admission", {"campus": self.school["campus"]}), 0)

    def test_opening_approver_is_independent_and_limit_covers_whole_batch(self):
        frappe.set_user(self.school["owner"])
        batch = self.stage(
            "Opening Balances",
            [
                self.opening_row(amount="7000"),
                self.opening_row(
                    external_id="INV-2", source_reference="OLD-INVOICE-2", amount="7000"
                ),
            ],
        )
        with self.assertRaises(DomainError):
            self.review(batch)
        frappe.set_user(self.principal)
        with self.assertRaises(DomainError):
            self.review(batch)
        self.assertEqual(self.detail(batch)["state"], "Draft")

    def test_opening_uncommitted_chunk_rolls_back_and_revoked_creator_pauses(self):
        frappe.set_user(self.accountant)
        batch = self.stage("Opening Balances", [self.opening_row()])
        frappe.set_user(self.school["owner"])
        self.review(batch)
        frappe.db.savepoint("before_import_crash")
        with patch(
            "daymark.imports.worker.save_identity",
            side_effect=RuntimeError("Synthetic interruption"),
        ):
            with self.assertRaises(RuntimeError):
                worker.process_batch(batch)
        frappe.db.rollback(save_point="before_import_crash")
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_campus": self.school["campus"]}), 0
        )
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.accountant},
            "active",
            0,
        )
        self.assertFalse(worker.process_batch(batch))
        self.assertEqual(self.detail(batch)["state"], "Paused")
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.accountant},
            "active",
            1,
        )
        self.review(batch, "Resume")
        worker.process_batch(batch)
        self.assertEqual(self.detail(batch)["counts"]["Accepted"], 1)
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_campus": self.school["campus"]}), 1
        )

    def test_staff_and_finance_import_rows_remain_separately_authorized(self):
        staff_batch = self.stage("Staff Attendance", [self.staff_row()])
        frappe.set_user(self.accountant)
        with self.assertRaises(DomainError):
            self.detail(staff_batch)
        financial = self.stage("Opening Balances", [self.opening_row()])
        self.assertEqual(
            [b.name for b in queries.workspace(self.school["campus"])["batches"]], [financial]
        )
        frappe.set_user(self.hr)
        with self.assertRaises(DomainError):
            self.detail(financial)
        self.assertEqual(
            [b.name for b in queries.workspace(self.school["campus"])["batches"]], [staff_batch]
        )
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            queries.workspace(self.school["campus"])
