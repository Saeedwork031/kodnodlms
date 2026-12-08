import csv
import io
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.errors import DomainError
from daymark.imports import queries, services, worker
from daymark.imports.schemas import PageQuery, ReviewCommand, StageCommand
from daymark.tests.fixtures import school_fixtures


class TestImports(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def row(self, external="ONE", **updates):
        return {
            "external_id": external,
            "first_name": "Import",
            "last_name": external,
            "date_of_birth": "2014-01-01",
            "admission_date": str(self.school["day"]),
            "enrollment_date": str(self.school["day"]),
            "guardian_id": "PARENT-01",
            "guardian_name": "Synthetic Parent",
            "guardian_email": "parent@example.test",
            "guardian_mobile": "",
            "relation": "Mother",
            "campus": self.school["campus"],
            **updates,
        }

    def stage(self, rows):
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(self.row()))
        writer.writeheader()
        writer.writerows(rows)
        command = StageCommand(
            **self.base(),
            school_class=self.school["school_class"],
            source_system="legacy",
            csv_text=stream.getvalue(),
        )
        result = services.stage(command)
        self.assertEqual(services.stage(command), result)
        return result["batch"]

    def detail(self, batch):
        return queries.detail(PageQuery(campus=self.school["campus"], batch=batch))

    def review(self, batch, action="Approve"):
        command = ReviewCommand(
            **self.base(),
            batch=batch,
            expected_revision=self.detail(batch)["revision"],
            action=action,
            reason="Verified synthetic import action",
        )
        result = services.review(command)
        self.assertEqual(services.review(command), result)
        return result

    def test_dry_run_reports_duplicate_invalid_and_foreign_rows_before_mutations(self):
        batch = self.stage(
            [
                self.row(),
                self.row("DUP"),
                self.row("DUP"),
                self.row("BAD", date_of_birth="not-a-date"),
                self.row("FOREIGN", campus=self.school["other_campus"]),
            ]
        )
        detail = self.detail(batch)
        self.assertEqual(detail["counts"], {"Ready": 1, "Accepted": 0, "Skipped": 0, "Rejected": 4})
        self.assertEqual(
            frappe.db.count("Daymark Enrollment", {"school_class": self.school["school_class"]}), 8
        )
        self.assertEqual(frappe.db.count("Daymark Admission", {"campus": self.school["campus"]}), 0)
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            self.detail(batch)
        with self.assertRaises(DomainError):
            queries.export_students(self.school["campus"], self.school["school_class"])
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            queries.workspace(self.school["campus"])

    def test_resumed_chunks_deduplicate_students_guardians_and_preserve_original_dates(self):
        rows = [self.row("ONE"), self.row("TWO")]
        batch = self.stage(rows)
        self.review(batch)
        self.assertTrue(worker.process_batch(batch, limit=1))
        self.assertEqual(self.detail(batch)["counts"]["Accepted"], 1)
        self.review(batch, "Pause")
        self.assertFalse(worker.process_batch(batch))
        self.review(batch, "Resume")
        self.assertTrue(worker.process_batch(batch, limit=1))
        self.assertFalse(worker.process_batch(batch))
        detail = self.detail(batch)
        self.assertEqual(detail["state"], "Completed")
        self.assertEqual(detail["counts"]["Accepted"], 2)
        students = [r.student for r in detail["rows"]]
        self.assertEqual(
            frappe.db.count(
                "Daymark External Identity", {"first_batch": batch, "kind": "Guardian"}
            ),
            1,
        )
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_student": ["in", students]}), 0
        )
        for r in detail["rows"]:
            admission = frappe.get_doc("Daymark Admission", r.application)
            self.assertEqual(admission.kind, "Existing")
            self.assertEqual(str(admission.application_date), rows[0]["admission_date"])
            self.assertEqual(
                str(frappe.db.get_value("Student", r.student, "joining_date")),
                rows[0]["enrollment_date"],
            )
        repeated = self.stage(rows)
        self.assertEqual(self.detail(repeated)["counts"]["Skipped"], 2)
        changed = self.stage([self.row("ONE", first_name="Changed")])
        self.assertEqual(self.detail(changed)["counts"]["Rejected"], 1)

    def test_crashed_chunk_rolls_back_only_uncommitted_work_and_access_revocation_pauses(self):
        batch = self.stage([self.row("ONE"), self.row("TWO")])
        self.review(batch)
        worker.process_batch(batch, limit=1)
        frappe.db.savepoint("before_crash")
        with patch(
            "daymark.imports.worker.save_identity", side_effect=RuntimeError("Synthetic crash")
        ):
            with self.assertRaises(RuntimeError):
                worker.process_batch(batch)
        frappe.db.rollback(save_point="before_crash")
        self.assertEqual(self.detail(batch)["counts"]["Accepted"], 1)
        self.assertEqual(frappe.db.count("Daymark Admission", {"campus": self.school["campus"]}), 1)
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.school["owner"]},
            "active",
            0,
        )
        self.assertFalse(worker.process_batch(batch))
        self.assertEqual(frappe.db.get_value("Daymark Import Batch", batch, "state"), "Paused")
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.school["owner"]},
            "active",
            1,
        )
        self.review(batch, "Resume")
        worker.process_batch(batch)
        self.assertEqual(self.detail(batch)["counts"]["Accepted"], 2)

    def test_cancellation_preserves_accepted_rows_and_export_escapes_formulas(self):
        batch = self.stage([self.row("ONE", first_name="=SUM(1+2)"), self.row("TWO")])
        self.review(batch)
        worker.process_batch(batch, limit=1)
        self.review(batch, "Cancel")
        self.assertFalse(worker.process_batch(batch))
        self.assertEqual(self.detail(batch)["counts"]["Accepted"], 1)
        exported = queries.export_students(self.school["campus"], self.school["school_class"])
        rows = list(csv.DictReader(io.StringIO(exported["csv"])))
        self.assertEqual(exported["row_count"], 9)
        self.assertTrue(any(r["student_name"].startswith("'=SUM") for r in rows))
        self.assertNotIn("guardian_email", rows[0])
        self.assertNotIn("outstanding_amount", rows[0])
        with self.assertRaises(DomainError):
            queries.export_students(self.school["campus"], self.school["other_class"])

    def test_capacity_change_after_preview_rejects_row_without_partial_admission(self):
        batch = self.stage([self.row()])
        self.review(batch)
        frappe.db.set_value("Daymark Class", self.school["school_class"], "capacity", 8)
        worker.process_batch(batch)
        self.assertEqual(self.detail(batch)["counts"]["Rejected"], 1)
        self.assertEqual(frappe.db.count("Daymark Admission", {"campus": self.school["campus"]}), 0)
        self.assertEqual(frappe.db.count("Daymark External Identity", {"first_batch": batch}), 0)
