import csv
import io
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.attendance.schemas import RegisterCommand
from daymark.attendance.services import submit
from daymark.core.commands import enqueue, stable_id
from daymark.core.context import authorize
from daymark.core.errors import DomainError
from daymark.core.money import money
from daymark.fees.schemas import FinanceSetup, InvoiceCommand, PaymentCommand
from daymark.fees.services import collect_payment, create_invoice, demo_setup
from daymark.jobs.outbox import deliver
from daymark.operations import health
from daymark.operations import services as operations
from daymark.operations.schemas import RetryCommand
from daymark.reporting import datasets, policies, services, worker
from daymark.reporting.schemas import CancelCommand, CreateCommand, ReportQuery
from daymark.tests.fixtures import school_fixtures


class TestReporting(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        suffix = uuid4().hex[:6].upper()
        demo_setup(
            FinanceSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                company_name="Report Fixture " + suffix,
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

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def query(self, report, campuses=None):
        return ReportQuery(
            report=report,
            campuses=campuses or [self.school["campus"]],
            starts_on=self.school["day"],
            ends_on=self.school["day"],
        )

    def create(self, report):
        command = CreateCommand(**self.base(), query=self.query(report))
        job = services.create(command)
        self.assertEqual(services.create(command), job)
        return job["job"]

    def test_finance_metrics_reconcile_native_receipts_dues_and_balanced_company(self):
        invoice = create_invoice(
            InvoiceCommand(
                **self.base(),
                student=self.students[0],
                label="Tuition fee",
                amount=5000,
                posting_date=self.school["day"],
                due_date=self.school["day"] + timedelta(days=7),
                charge_reference=str(uuid4()),
            )
        )
        collect_payment(
            PaymentCommand(
                **self.base(),
                student=self.students[0],
                invoice=invoice.name,
                amount=3000,
                posting_date=self.school["day"],
            )
        )
        self.assertEqual(
            money(datasets.build(self.query("Fees"))["company_totals"][0]["outstanding_amount"]),
            2000,
        )
        self.assertEqual(
            money(
                datasets.build(self.query("Collections"))["company_totals"][0][
                    "base_received_amount"
                ]
            ),
            3000,
        )
        total = datasets.build(self.query("Trial Balance"))["company_totals"][0]
        self.assertEqual(money(total["debit"]), 8000)
        self.assertEqual(money(total["credit"]), 8000)
        self.assertEqual(money(total["closing"]), 0)
        # Reusing this company's campus link must not create a path to its totals for an outsider.
        frappe.db.set_value(
            "Daymark Campus",
            self.school["other_campus"],
            "company",
            frappe.db.get_value("Daymark Campus", self.school["campus"], "company"),
        )
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["other_campus"], "user": self.school["owner"]},
            "active",
            0,
        )
        with self.assertRaises(DomainError):
            datasets.build(self.query("Trial Balance"))

    def test_unmarked_is_distinct_and_network_attendance_reconciles(self):
        query = self.query("Attendance", [self.school["campus"], self.school["other_campus"]])
        before = datasets.build(query)
        self.assertEqual(before["state_counts"], {"Unmarked": 2})
        self.assertTrue(all(r["present"] is None for r in before["rows"]))
        submit(
            RegisterCommand(
                **self.base(),
                school_class=self.school["school_class"],
                school_date=self.school["day"],
                expected_revision=0,
                entries=[
                    {"student": s, "attendance": "Present" if i < 7 else "Absent-unexcused"}
                    for i, s in enumerate(self.students)
                ],
            )
        )
        after = datasets.build(query)
        self.assertEqual(after["state_counts"], {"Submitted": 1, "Unmarked": 1})
        submitted = next(r for r in after["rows"] if r["state"] == "Submitted")
        self.assertEqual((submitted["present"], submitted["absent"]), (7, 1))
        frappe.set_user(self.school["teacher"])
        self.assertEqual(datasets.build(self.query("Attendance"))["row_count"], 1)
        with self.assertRaises(DomainError):
            datasets.build(self.query("Payroll"))
        with self.assertRaises(DomainError):
            datasets.build(query)

    def test_private_report_file_scope_cancellation_and_lease_recovery(self):
        job = self.create("Attendance")
        # Keep this test's native records inside IntegrationTestCase rollback. The real
        # scheduler/browser evidence separately exercises the worker's commit boundaries.
        with patch.object(frappe.db, "commit"):
            self.assertTrue(worker.process(job))
        doc = frappe.get_doc("Daymark Report Job", job)
        file = frappe.get_doc("File", doc.result_file)
        self.assertTrue(file.is_private)
        self.assertTrue(policies.can_read_file(file, self.school["owner"]))
        self.assertFalse(policies.can_read_file(file, self.school["teacher"]))
        filename, content = services.download(self.school["campus"], job)
        rows = list(
            csv.DictReader(io.StringIO(content.decode() if isinstance(content, bytes) else content))
        )
        self.assertEqual(len(rows), 1)
        self.assertIn(job, filename)
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            services.detail(self.school["campus"], job)
        frappe.set_user(self.school["owner"])
        cancelled = self.create("Attendance")
        services.cancel(
            CancelCommand(
                **self.base(), job=cancelled, reason="Synthetic cancellation before processing"
            )
        )
        self.assertIsNone(worker.claim(cancelled))
        recovering = self.create("Attendance")
        old_lease = worker.claim(recovering)
        frappe.db.set_value(
            "Daymark Report Job",
            recovering,
            "started_at",
            frappe.utils.add_to_date(frappe.utils.now_datetime(), minutes=-11),
        )
        self.assertNotEqual(worker.claim(recovering), old_lease)

    def test_missing_historical_calendar_is_unavailable_not_an_unmarked_workday(self):
        campus = self.school["campus"]
        current = frappe.get_doc(
            "Holiday List", frappe.db.get_value("Daymark Campus", campus, "holiday_list")
        )
        replacement = frappe.get_doc(
            {
                "doctype": "Holiday List",
                "holiday_list_name": "Future calendar " + uuid4().hex[:8],
                "from_date": self.school["day"] + timedelta(days=1),
                "to_date": self.school["day"] + timedelta(days=366),
                "holidays": [],
            }
        ).insert(ignore_permissions=True)
        frappe.db.set_value("Daymark Campus", campus, "holiday_list", replacement.name)
        # Moving the current pointer no longer hides the retained session calendar.
        self.assertEqual(datasets.build(self.query("Attendance"))["state_counts"], {"Unmarked": 1})
        # Simulate an actually missing historical registry interval, not a rollover.
        frappe.db.set_value(
            "Daymark Academic Session",
            {"campus": campus},
            "starts_on",
            self.school["day"] + timedelta(days=1),
        )
        result = datasets.build(self.query("Attendance"))
        self.assertEqual(result["state_counts"], {"Calendar unavailable": 1})
        self.assertIsNone(result["rows"][0]["present"])
        self.assertTrue(frappe.db.exists("Holiday List", current.name))

    def test_failed_notification_retry_is_scoped_and_health_does_not_claim_unseen_worker(self):
        access = authorize(self.school["campus"])
        key = str(uuid4())
        enqueue(
            access,
            "test.event",
            key,
            {"recipients": [access.user], "title": "Synthetic local notice"},
        )
        event = stable_id(access.campus, key)
        with patch(
            "daymark.jobs.outbox.insert_owned", side_effect=RuntimeError("Synthetic failure")
        ):
            self.assertFalse(deliver(event))
        command = RetryCommand(
            **self.base(), event=event, reason="Reviewed synthetic delivery failure"
        )
        result = operations.retry(command)
        self.assertEqual(operations.retry(command), result)
        self.assertTrue(deliver(event))
        with patch.object(frappe.cache, "get_value", return_value=None):
            value = health.readiness(access.campus)
        self.assertFalse(value["checks"]["scheduled_worker"])
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            operations.workspace(access.campus)

    def test_revoked_requester_does_not_publish_an_export(self):
        job = self.create("Attendance")
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.school["owner"]},
            "active",
            0,
        )
        # This branch fails before building or publishing any output. Keep the job
        # fixture available while simulating the already-committed worker claim.
        with patch.object(frappe.db, "commit"), patch.object(frappe.db, "rollback"):
            self.assertFalse(worker.process(job))
        doc = frappe.get_doc("Daymark Report Job", job)
        self.assertEqual(doc.state, "Failed")
        self.assertFalse(doc.result_file)
