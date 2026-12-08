from datetime import timedelta
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.admissions.schemas import (
    ApplicationCommand,
    DecisionCommand,
    FollowupCommand,
    GuardianCommand,
)
from daymark.admissions.services import (
    apply,
    complete_followup,
    create_guardian,
    decide,
    enroll,
    workspace,
)
from daymark.core.errors import DomainError
from daymark.tests.fixtures import school_fixtures


class TestAdmissions(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)

    def application(self, **updates):
        values = dict(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            school_class=self.school["school_class"],
            first_name="New",
            last_name="Learner",
            date_of_birth=self.school["day"].replace(year=self.school["day"].year - 10),
            application_date=self.school["day"],
            joining_date=self.school["day"],
            b_form_status="Pending",
        )
        return ApplicationCommand(**(values | updates))

    def decision(self, application, **updates):
        return DecisionCommand(
            **(
                dict(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    application=application,
                    decision="Approve",
                    expected_revision=1,
                )
                | updates
            )
        )

    def test_pending_form_has_seven_day_followup_and_approval_enrolls_once(self):
        data = self.application()
        submitted = apply(data)
        self.assertEqual(apply(data), submitted)
        task = frappe.get_doc("Daymark Followup", {"reference_name": submitted["application"]})
        self.assertEqual(task.due_date, self.school["day"] + timedelta(days=7))
        self.assertEqual(
            frappe.db.count("Daymark Enrollment", {"school_class": data.school_class}), 8
        )
        decision = self.decision(submitted["application"])
        result = decide(decision)
        self.assertEqual(decide(decision), result)
        self.assertEqual(
            frappe.db.count("Daymark Enrollment", {"school_class": data.school_class}), 9
        )
        self.assertEqual(
            frappe.db.get_value(
                "Student Applicant",
                frappe.db.get_value("Daymark Admission", submitted["application"], "applicant"),
                "application_status",
            ),
            "Admitted",
        )
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_student": result["student"]}), 0
        )
        with self.assertRaises(DomainError):
            decide(self.decision(submitted["application"]))

    def test_guardian_can_be_reused_for_siblings_without_merging_payers(self):
        guardian = create_guardian(
            GuardianCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                guardian_name="Shared Parent",
                email="parent@example.test",
            )
        )["guardian"]
        students = []
        for first in ["Sibling One", "Sibling Two"]:
            application = apply(
                self.application(first_name=first, guardian=guardian, relation="Mother")
            )
            students.append(decide(self.decision(application["application"]))["student"])
        customers = [frappe.db.get_value("Student", student, "customer") for student in students]
        self.assertEqual(len(set(customers)), 2)
        self.assertEqual(
            frappe.db.count("Student Guardian", {"parent": ["in", students], "guardian": guardian}),
            2,
        )

    def test_reject_requires_reason_and_does_not_create_student(self):
        application = apply(self.application())["application"]
        with self.assertRaises(DomainError):
            decide(self.decision(application, decision="Reject"))
        result = decide(
            self.decision(
                application, decision="Reject", reason="Applicant selected another school"
            )
        )
        self.assertEqual(result["state"], "Rejected")
        self.assertFalse(result["student"])

    def test_cross_campus_class_and_guardian_are_rejected(self):
        with self.assertRaises(DomainError):
            apply(self.application(school_class=self.school["other_class"]))
        guardian = create_guardian(
            GuardianCommand(
                campus=self.school["other_campus"],
                idempotency_key=str(uuid4()),
                guardian_name="Other Parent",
            )
        )["guardian"]
        with self.assertRaises(DomainError):
            apply(self.application(guardian=guardian))
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            workspace(self.school["campus"])

    def test_existing_import_and_source_id_are_explicit(self):
        data = self.application(
            kind="Existing", source_id="EXISTING-0001", b_form_status="Received"
        )
        applied = apply(data)
        with self.assertRaises(DomainError):
            apply(data.model_copy(update={"idempotency_key": str(uuid4())}))
        result = decide(self.decision(applied["application"]))
        self.assertEqual(
            frappe.db.count(
                "Daymark Student Event", {"student": result["student"], "event_type": "Imported"}
            ),
            1,
        )
        self.assertEqual(
            frappe.db.count("Daymark Followup", {"reference_name": applied["application"]}), 0
        )

    def test_followup_records_received_document_and_audit(self):
        application = apply(self.application())["application"]
        task = frappe.db.get_value("Daymark Followup", {"reference_name": application}, "name")
        result = complete_followup(
            FollowupCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                followup=task,
                notes="Document checked at reception",
            )
        )
        self.assertEqual(result["state"], "Done")
        self.assertEqual(
            frappe.db.get_value("Daymark Admission", application, "b_form_status"), "Received"
        )
        self.assertEqual(
            frappe.db.count(
                "Daymark Audit Event", {"reference_name": task, "action": "followup.completed"}
            ),
            1,
        )

    def test_direct_enrollment_is_atomic_and_repeated_save_creates_one_student(self):
        data = self.application(b_form_status="Not required")
        result = enroll(data)
        self.assertEqual(enroll(data), result)
        self.assertEqual(result["state"], "Approved")
        self.assertEqual(result["school_class"], data.school_class)
        self.assertEqual(
            frappe.db.count("Daymark Enrollment", {"school_class": data.school_class}), 9
        )
        self.assertEqual(frappe.db.count("Program Enrollment", {"student": result["student"]}), 1)
        self.assertEqual(
            frappe.db.count("Daymark Followup", {"reference_name": result["application"]}), 0
        )
        self.assertEqual(
            frappe.db.count("Daymark Private Document", {"record_name": result["application"]}), 0
        )
        self.assertEqual(
            frappe.db.count("Sales Invoice", {"custom_daymark_student": result["student"]}), 0
        )

    def test_direct_enrollment_rolls_back_application_when_class_is_full(self):
        data = self.application()
        frappe.db.set_value("Daymark Class", data.school_class, "capacity", 8)
        before = {
            dt: frappe.db.count(dt)
            for dt in [
                "Student Applicant",
                "Student",
                "Daymark Admission",
                "Daymark Command",
                "Daymark Followup",
                "Daymark Outbox",
            ]
        }
        with self.assertRaises(DomainError):
            enroll(data)
        self.assertEqual(before, {dt: frappe.db.count(dt) for dt in before})

    def test_admissions_staff_submit_for_review_but_cannot_directly_enroll(self):
        from daymark.core.documents import insert_owned
        from daymark.tests.fixtures import user

        actor = user(f"admissions-{uuid4().hex[:8]}@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": self.school["campus"],
                "user": actor,
                "school_role": "Admissions",
                "active": 1,
            },
        )
        frappe.set_user(actor)
        data = self.application()
        before = frappe.db.count("Daymark Admission")
        with self.assertRaises(DomainError):
            enroll(data)
        self.assertEqual(frappe.db.count("Daymark Admission"), before)
        result = apply(data)
        self.assertEqual(
            frappe.db.get_value("Daymark Admission", result["application"], "state"), "Applied"
        )

    def test_pending_application_under_legacy_document_rule_can_be_approved_without_upload(self):
        from daymark.admissions.policies import configure
        from daymark.admissions.schemas import PolicyCommand

        result = configure(
            PolicyCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                effective_from=self.school["day"],
                expected_version=0,
                fee_plan_mode="Manual review",
                reason="Documents are optional for enrollment",
            )
        )
        # Simulate a retained policy created before the product rule changed.
        frappe.db.set_value(
            "Daymark Admission Policy", result["policy"], "required_documents", '["nm"]'
        )
        application = apply(self.application())["application"]
        student = decide(self.decision(application))["student"]
        self.assertTrue(student)
        self.assertEqual(
            frappe.db.get_value("Daymark Admission Policy", result["policy"], "required_documents"),
            '["nm"]',
        )
        self.assertEqual(
            frappe.db.count("Daymark Private Document", {"record_name": application}), 0
        )

    def test_direct_enrollment_keeps_fee_configuration_checks_and_rolls_back_on_failure(self):
        from daymark.admissions.policies import configure
        from daymark.admissions.schemas import PolicyCommand

        configure(
            PolicyCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                effective_from=self.school["day"],
                expected_version=0,
                fee_plan_mode="Automatic class policy",
                reason="Use the approved class fee policy",
            )
        )
        before = {
            dt: frappe.db.count(dt)
            for dt in [
                "Student Applicant",
                "Student",
                "Program Enrollment",
                "Daymark Admission",
                "Daymark Enrollment",
                "Daymark Command",
                "Daymark Outbox",
            ]
        }
        with self.assertRaises(DomainError):
            enroll(self.application())
        self.assertEqual(before, {dt: frappe.db.count(dt) for dt in before})
