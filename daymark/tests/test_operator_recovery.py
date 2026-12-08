import secrets
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils.password import check_password

from daymark.core.errors import DomainError
from daymark.identity.operator_recovery import OwnerRecovery, recover
from daymark.tests.fixtures import school_fixtures


class TestOwnerRecovery(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user("Administrator")
        self.command = OwnerRecovery(
            user=self.school["owner"],
            password=secrets.token_urlsafe(30),
            idempotency_key=str(uuid4()),
            operator_reference="synthetic-operator-ticket",
            verification_reference="Synthetic fixture verified with school ownership source",
        )

    def test_trusted_owner_recovery_is_idempotent_and_audited_without_secret(self):
        self.assertEqual(recover(self.command), recover(self.command))
        self.assertEqual(
            check_password(self.school["owner"], self.command.password.get_secret_value()),
            self.school["owner"],
        )
        rows = frappe.get_all(
            "Daymark Audit Event",
            filters={"reference_name": self.school["owner"], "action": "identity.owner_recovered"},
            pluck="details",
        )
        self.assertEqual(len(rows), 2)
        self.assertNotIn(self.command.password.get_secret_value(), "".join(rows))
        changed = self.command.model_copy(
            update={"verification_reference": "Different evidence reference for a changed request"}
        )
        with self.assertRaises(DomainError):
            recover(changed)

    def test_school_accounts_and_non_owner_targets_cannot_use_console_recovery(self):
        frappe.set_user(self.school["owner"])
        with self.assertRaises(DomainError):
            recover(self.command)
        frappe.set_user("Administrator")
        for target in ["Administrator", self.school["teacher"]]:
            with self.assertRaises(DomainError):
                recover(self.command.model_copy(update={"user": target}))
