import base64
import io
from datetime import date
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from daymark.admissions import policies as admission_policy
from daymark.admissions import services as admissions
from daymark.admissions.schemas import ApplicationCommand, DecisionCommand
from daymark.admissions.schemas import PolicyCommand as AdmissionPolicy
from daymark.core.errors import DomainError
from daymark.core.permissions import file_permission
from daymark.documents import services
from daymark.documents.schemas import RecordQuery, RetireCommand, UploadCommand
from daymark.employees.schemas import EmployeeCommand
from daymark.employees.services import create
from daymark.fees.policies import create_policy
from daymark.fees.schemas import PolicyCommand as FeePolicy
from daymark.tests.test_people import people_fixture


class TestPrivateDocuments(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        people_fixture(cls)

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.school["owner"])
        output = io.BytesIO()
        metadata = PngInfo()
        metadata.add_text("private-source-metadata", "must-not-survive")
        Image.new("RGB", (8, 8), "blue").save(output, format="PNG", pnginfo=metadata)
        self.image = base64.b64encode(output.getvalue()).decode()

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def application(self, kind="New"):
        return admissions.apply(
            ApplicationCommand(
                **self.base(),
                school_class=self.school["school_class"],
                first_name="Document",
                last_name="Applicant",
                date_of_birth=date(2014, 1, 1),
                application_date=self.school["day"],
                joining_date=self.school["day"],
                kind=kind,
            )
        )["application"]

    def upload(self, kind, record, **updates):
        command = UploadCommand(
            **self.base(),
            kind=kind,
            record=record,
            category="Signed form",
            image_base64=updates.get("image", self.image),
            reason="Verified the original signed document",
        )
        result = services.upload(command)
        self.assertEqual(services.upload(command), result)
        return result["document"]

    def decision(self, application):
        return DecisionCommand(
            **self.base(),
            application=application,
            decision="Approve",
            expected_revision=1,
            reason="Reviewed admission requirements",
            discount_percent=5,
            discount_reason="Approved five percent concession",
        )

    def test_optional_images_preserve_automatic_fee_plan_and_bform_followup(self):
        admission_policy.configure(
            AdmissionPolicy(
                **self.base(),
                effective_from=self.school["day"],
                expected_version=0,
                fee_plan_mode="Automatic class policy",
                required_documents=["Signed form"],
                reason="Reviewed school admission requirements",
            )
        )
        policy = create_policy(
            FeePolicy(
                **self.base(),
                school_class=self.school["school_class"],
                title="Approved class fees",
                effective_from=self.school["day"].replace(day=1),
                billing_calendar="Monthly",
                proration="Full Month",
                manual_discount_limit=5,
                lines=[
                    {"label": "Tuition", "amount": 1000},
                    {"label": "Admission", "amount": 300, "frequency": "Admission"},
                ],
            )
        )["policy"]
        application = self.application()
        command = self.decision(application)
        result = admissions.decide(command)
        self.assertEqual(result, admissions.decide(command))
        self.assertEqual(
            frappe.db.count("Daymark Private Document", {"record_name": application}), 0
        )
        self.upload("Admission", application)
        admission = frappe.get_doc("Daymark Admission", application)
        plan = frappe.get_doc("Daymark Fee Plan", admission.fee_plan)
        self.assertEqual(plan.policy, policy)
        self.assertEqual(plan.discount_percent, 5)
        self.assertEqual(plan.admission_charge_paid, 0)
        self.assertEqual(admission.b_form_status, "Pending")
        self.assertEqual(frappe.db.count("Daymark Fee Plan", {"student": result["student"]}), 1)
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_student": result["student"]}), 0
        )

    def test_imported_students_do_not_receive_new_admission_plan_or_document_block(self):
        admission_policy.configure(
            AdmissionPolicy(
                **self.base(),
                effective_from=self.school["day"],
                expected_version=0,
                fee_plan_mode="Automatic class policy",
                required_documents=["Signed form"],
                reason="Reviewed new-admission policy only",
            )
        )
        application = self.application("Existing")
        result = admissions.decide(
            DecisionCommand(
                **self.base(),
                application=application,
                decision="Approve",
                expected_revision=1,
                reason="Existing enrollment source reviewed",
            )
        )
        self.assertEqual(frappe.db.count("Daymark Fee Plan", {"student": result["student"]}), 0)

    def test_private_images_are_sanitized_and_denied_after_scope_revocation(self):
        application = self.application()
        name = self.upload("Admission", application)
        doc = frappe.get_doc("Daymark Private Document", name)
        file = frappe.get_doc("File", doc.file)
        content = file.get_content()
        self.assertTrue(file.is_private)
        self.assertTrue(content.startswith(b"\xff\xd8"))
        self.assertNotIn(b"must-not-survive", content)
        self.assertTrue(file_permission(file, ptype="read"))
        services.retire(
            RetireCommand(**self.base(), document=name, reason="Superseded by a clearer scan")
        )
        self.assertEqual(
            services.listing(
                RecordQuery(campus=self.school["campus"], kind="Admission", record=application)
            )["documents"][0].state,
            "Retired",
        )
        frappe.set_user(self.school["teacher"])
        self.assertFalse(file_permission(file, ptype="read"))
        with self.assertRaises(DomainError):
            services.download(self.school["campus"], name)
        frappe.set_user(self.school["owner"])
        with self.assertRaises(DomainError):
            services.download(self.school["other_campus"], name)
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.school["owner"]},
            "active",
            0,
        )
        self.assertFalse(file_permission(file, ptype="read"))

    def test_invalid_and_oversized_content_never_creates_completed_document(self):
        application = self.application()
        for content in [b"<script>active content</script>", b"x" * (5 * 1024 * 1024 + 1)]:
            with self.assertRaises(DomainError):
                self.upload("Admission", application, image=base64.b64encode(content).decode())
        self.assertEqual(
            frappe.db.count("Daymark Private Document", {"record_name": application}), 0
        )

    def test_personnel_files_are_available_to_hr_and_not_employee_classroom_role(self):
        frappe.set_user(self.hr)
        employee = create(
            EmployeeCommand(
                **self.base(),
                first_name="Private",
                last_name="Employee",
                date_of_birth=date(1990, 1, 1),
                gender="Female",
                date_of_joining=self.year_start,
                user=self.school["teacher"],
                manager=self.school["owner"],
                employee_number="PRIVATE-1",
            )
        )["employee"]
        name = self.upload("Employee", employee)
        # Identical bytes may be stored by another authorized actor without
        # inheriting the other file's attachment permissions.
        frappe.set_user(self.school["owner"])
        second = self.upload("Employee", employee)
        self.assertNotEqual(name, second)
        file = frappe.get_doc(
            "File", frappe.db.get_value("Daymark Private Document", second, "file")
        )
        frappe.set_user(self.hr)
        self.assertTrue(file_permission(file, ptype="read"))
        frappe.set_user(self.school["teacher"])
        self.assertFalse(file_permission(file, ptype="read"))
        with self.assertRaises(DomainError):
            services.listing(
                RecordQuery(campus=self.school["campus"], kind="Employee", record=employee)
            )
