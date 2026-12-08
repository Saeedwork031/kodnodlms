from datetime import date, timedelta
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_to_date, now_datetime

from daymark.api.v1.school import classes
from daymark.core.context import accessible_campuses, authorize
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.core.permissions import file_permission
from daymark.courses.schemas import CourseCommand
from daymark.courses.services import create as create_course
from daymark.identity.schemas import AcceptInvitation
from daymark.identity.services import accept, invitation_info
from daymark.imports.queries import export_students
from daymark.onboarding.access import state
from daymark.onboarding.lifecycle import activate, grant_support, revoke_support, workspace
from daymark.onboarding.lifecycle_schemas import ActivationCommand, GrantCommand, RevokeCommand
from daymark.onboarding.operator import ServiceChange, change_service, owner_invitation
from daymark.tests.fixtures import school_fixtures


class TestLifecycle(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.set_user("Administrator")
        cls.operator = "support-" + uuid4().hex[:8] + "@example.test"
        frappe.get_doc(
            {
                "doctype": "User",
                "email": cls.operator,
                "first_name": "Synthetic Operator",
                "enabled": 1,
                "send_welcome_email": 0,
                "roles": [{"role": "Daymark Operator"}],
            }
        ).insert(ignore_permissions=True)
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.school["owner"])

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def service(self, target="Active", **kwargs):
        previous = frappe.session.user
        frappe.set_user("Administrator")
        try:
            data = ServiceChange(
                idempotency_key=str(uuid4()),
                expected_revision=state()["revision"],
                state=target,
                plan_name="Synthetic policy",
                export_policy=kwargs.pop("export_policy", "Owner exports"),
                reason="Explicit isolated lifecycle test",
                operator_reference="local-qa-operator",
                **kwargs,
            )
            result = change_service(data)
            self.assertEqual(change_service(data), result)
            return result
        finally:
            frappe.set_user(previous)

    def grant(self):
        frappe.set_user(self.school["owner"])
        data = GrantCommand(
            **self.base(),
            operator=self.operator,
            hours=1,
            reason="Investigate classroom roster mismatch",
        )
        result = grant_support(data)
        self.assertEqual(grant_support(data), result)
        return result["grant"]

    def test_trial_expiry_suspension_export_policy_restore_and_audit(self):
        before = frappe.db.count("Daymark Enrollment", {"campus": self.school["campus"]})
        self.service("Trial", trial_ends_on=date.today() - timedelta(days=1))
        self.assertEqual(state()["state"], "Expired")
        with self.assertRaises(DomainError):
            authorize(self.school["campus"], "attendance")
        with patch(
            "daymark.onboarding.access.request_method", return_value="imports.export_students"
        ):
            self.assertEqual(
                export_students(self.school["campus"], self.school["school_class"])["row_count"], 8
            )
            frappe.set_user(self.school["teacher"])
            with self.assertRaises(DomainError):
                export_students(self.school["campus"], self.school["school_class"])
        frappe.set_user(self.school["owner"])
        self.service("Suspended", export_policy="No access")
        with patch(
            "daymark.onboarding.access.request_method", return_value="imports.export_students"
        ):
            with self.assertRaises(DomainError):
                export_students(self.school["campus"], self.school["school_class"])
        self.assertFalse(workspace(self.school["campus"])["can_export"])
        self.service("Active")
        authorize(self.school["campus"], "attendance")
        self.assertEqual(
            frappe.db.count("Daymark Enrollment", {"campus": self.school["campus"]}), before
        )
        self.assertEqual(frappe.db.count("Daymark Service Event"), 3)

    def test_real_course_activation_prerequisites_retry_disable_and_conflict(self):
        self.service()
        course = CourseCommand(
            **self.base(),
            school_class=self.school["school_class"],
            title="Module activation lesson",
            introduction="Learn with an enabled module.",
            description="A synthetic lifecycle course checks persisted learning permissions.",
        )
        with self.assertRaises(DomainError) as error:
            create_course(course)
        self.assertEqual(error.exception.code, "MODULE_DISABLED")
        with self.assertRaises(DomainError):
            activate(
                ActivationCommand(
                    **self.base(),
                    module_key="fees",
                    enabled=True,
                    expected_revision=0,
                    reason="Cannot activate unconfigured finance",
                )
            )
        data = ActivationCommand(
            **self.base(),
            module_key="learning",
            enabled=True,
            expected_revision=0,
            reason="Academic class is configured",
        )
        result = activate(data)
        self.assertEqual(activate(data), result)
        saved = create_course(course)
        self.assertEqual(create_course(course), saved)
        activate(
            ActivationCommand(
                **self.base(),
                module_key="learning",
                enabled=False,
                expected_revision=1,
                reason="Pause learning commands temporarily",
            )
        )
        with self.assertRaises(DomainError):
            create_course(course)
        with self.assertRaises(DomainError):
            activate(
                ActivationCommand(
                    **self.base(),
                    module_key="learning",
                    enabled=True,
                    expected_revision=1,
                    reason="A stale change must be rejected",
                )
            )
        self.assertTrue(frappe.db.exists("Daymark Course Link", saved["course_link"]))
        self.assertTrue(classes(self.school["campus"])["ok"])

    def test_support_requires_grant_and_is_readonly_scoped_and_audited(self):
        frappe.set_user(self.operator)
        self.assertEqual(accessible_campuses(), [])
        with self.assertRaises(DomainError):
            authorize(self.school["campus"], "students")
        self.grant()
        frappe.set_user(self.operator)
        self.assertEqual(accessible_campuses(), [self.school["campus"]])
        self.assertTrue(classes(self.school["campus"])["ok"])
        with self.assertRaises(DomainError):
            authorize(self.school["other_campus"], "students")
        with self.assertRaises(DomainError):
            authorize(self.school["campus"], "fees")
        with self.assertRaises(DomainError):
            activate(
                ActivationCommand(
                    **self.base(),
                    module_key="learning",
                    enabled=True,
                    expected_revision=0,
                    reason="Operator cannot activate a school module",
                )
            )
        self.assertFalse(file_permission(frappe._dict(is_private=1), self.operator, "read"))
        self.assertTrue(
            frappe.db.exists(
                "Daymark Audit Event",
                {"actor": self.operator, "action": "support.read", "campus": self.school["campus"]},
            )
        )

    def test_support_expiry_revocation_and_disabled_identity_are_immediate(self):
        grant = self.grant()
        frappe.set_user(self.operator)
        authorize(self.school["campus"], "attendance")
        frappe.db.set_value(
            "Daymark Support Grant", grant, "expires_at", add_to_date(now_datetime(), seconds=-1)
        )
        with self.assertRaises(DomainError):
            authorize(self.school["campus"], "attendance")
        grant = self.grant()
        revoke_support(
            RevokeCommand(**self.base(), grant=grant, reason="Support investigation is complete")
        )
        frappe.set_user(self.operator)
        self.assertEqual(accessible_campuses(), [])
        grant = self.grant()
        frappe.db.set_value("User", self.operator, "enabled", 0)
        frappe.set_user(self.operator)
        with self.assertRaises(DomainError):
            authorize(self.school["campus"], "attendance")

    def test_local_operator_authority_idempotency_and_owner_invitation(self):
        data = ServiceChange(
            idempotency_key=str(uuid4()),
            expected_revision=0,
            state="Active",
            plan_name="Synthetic initial service",
            export_policy="Owner exports",
            reason="Owner approved initial provisioning",
            operator_reference="test-operator-001",
        )
        with self.assertRaises(DomainError):
            change_service(data)
        frappe.set_user("Administrator")
        change_service(data)
        with self.assertRaises(DomainError):
            change_service(data.model_copy(update={"state": "Suspended"}))
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": self.school["campus"],
                "user": "Administrator",
                "school_role": "Owner",
                "active": 1,
            },
        )
        email, key = "initial-owner-" + uuid4().hex[:8] + "@example.test", str(uuid4())
        result = owner_invitation(self.school["campus"], email, "Initial Owner", key)
        self.assertEqual(
            result, owner_invitation(self.school["campus"], email, "Initial Owner", key)
        )
        self.assertEqual(frappe.db.count("Daymark Invitation", {"invited_user": email}), 1)
        self.assertNotIn("Daymark Owner", frappe.get_roles(email))
        token = result["path"].split("#", 1)[1]
        frappe.set_user("Guest")
        self.assertTrue(invitation_info(token)["needs_password"])
        accept(
            AcceptInvitation(token=token, password="Synthetic-owner-passphrase-" + uuid4().hex[:12])
        )
        self.assertIn("Daymark Owner", frappe.get_roles(email))
        self.assertTrue(
            frappe.db.exists(
                "Daymark Campus Membership",
                {
                    "campus": self.school["campus"],
                    "user": email,
                    "school_role": "Owner",
                    "active": 1,
                },
            )
        )
        with self.assertRaises(DomainError):
            accept(AcceptInvitation(token=token))

    def test_suspended_private_file_denial_and_owner_report_worker_export(self):
        from daymark.reporting.schemas import CreateCommand, ReportQuery
        from daymark.reporting.services import create, detail
        from daymark.reporting.worker import process

        self.service("Suspended")
        doc = frappe._dict(
            is_private=1,
            owner=self.school["owner"],
            attached_to_doctype=None,
            attached_to_name=None,
        )
        self.assertFalse(file_permission(doc, self.school["owner"], "read"))
        with (
            patch("daymark.onboarding.access.request_method", return_value="reporting.create"),
            patch("frappe.enqueue"),
        ):
            result = create(
                CreateCommand(
                    **self.base(),
                    query=ReportQuery(
                        report="Attendance",
                        campuses=[self.school["campus"]],
                        starts_on=self.school["day"],
                        ends_on=self.school["day"],
                    ),
                )
            )
        # Exercise real report generation but retain this test's rollback boundary.
        with patch.object(frappe.db, "commit"):
            self.assertTrue(process(result["job"]))
        with patch("daymark.onboarding.access.request_method", return_value="reporting.detail"):
            self.assertEqual(detail(self.school["campus"], result["job"])["state"], "Completed")
        self.assertFalse(frappe.flags.get("daymark_export_job"))
