from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_to_date, now_datetime
from frappe.utils.password import check_password

from daymark.core.errors import DomainError
from daymark.identity.schemas import AcceptInvitation, InviteCommand, MembershipCommand
from daymark.identity.services import accept, invitation_info, invitation_link, invite, membership
from daymark.tests.fixtures import school_fixtures


class TestIdentity(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        self.email = "invited-" + uuid4().hex[:8] + "@example.test"

    def issue(self, **updates):
        payload = InviteCommand(
            **(
                dict(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    email=self.email,
                    full_name="Invited Teacher",
                    school_role="Teacher",
                )
                | updates
            )
        )
        result = invite(payload)
        token = invitation_link(payload.campus, result["invitation"])["path"].split("#", 1)[1]
        return payload, result, token

    def test_one_use_invitation_sets_password_and_membership(self):
        payload, result, token = self.issue()
        self.assertEqual(invite(payload), result)
        self.assertFalse(
            frappe.db.exists(
                "Daymark Campus Membership", {"campus": payload.campus, "user": self.email}
            )
        )
        doc = frappe.get_doc("Daymark Invitation", result["invitation"])
        self.assertNotEqual(doc.token_hash, token)
        self.assertNotIn(
            token,
            frappe.db.get_value(
                "Daymark Command",
                {"operation": "identity.invite", "actor": self.school["owner"]},
                "response",
            ),
        )
        frappe.set_user("Guest")
        self.assertTrue(invitation_info(token)["needs_password"])
        password = "Local-test-passphrase-" + uuid4().hex
        self.assertTrue(accept(AcceptInvitation(token=token, password=password))["accepted"])
        self.assertEqual(check_password(self.email, password), self.email)
        self.assertTrue(
            frappe.db.exists(
                "Daymark Campus Membership",
                {"campus": payload.campus, "user": self.email, "active": 1},
            )
        )
        with self.assertRaises(DomainError):
            accept(AcceptInvitation(token=token, password=password))

    def test_existing_account_must_sign_in_and_password_cannot_be_reset(self):
        _, result, token = self.issue(email=self.school["teacher"], school_role="Coordinator")
        frappe.set_user("Guest")
        with self.assertRaises(DomainError):
            accept(AcceptInvitation(token=token, password="This-is-not-authorized"))
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            accept(AcceptInvitation(token=token, password="This-is-not-authorized"))
        self.assertTrue(accept(AcceptInvitation(token=token))["accepted"])

    def test_expiry_cross_scope_and_self_escalation_denied(self):
        _, result, token = self.issue()
        with self.assertRaises(DomainError):
            invitation_link(self.school["other_campus"], result["invitation"])
        frappe.db.set_value(
            "Daymark Invitation",
            result["invitation"],
            "expires_at",
            add_to_date(now_datetime(), days=-1),
        )
        with self.assertRaises(DomainError):
            invitation_info(token)
        with self.assertRaises(DomainError):
            self.issue(email=self.school["owner"], school_role="Principal")
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            self.issue()

    def test_owner_can_remove_other_role_but_not_self_or_owner(self):
        name = frappe.db.get_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.school["teacher"]},
            "name",
        )
        result = membership(
            MembershipCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                membership=name,
                active=False,
                reason="Teacher has left this campus",
            )
        )
        self.assertEqual(result["active"], 0)
        owner = frappe.db.get_value(
            "Daymark Campus Membership",
            {"campus": self.school["campus"], "user": self.school["owner"]},
            "name",
        )
        with self.assertRaises(DomainError):
            membership(
                MembershipCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    membership=owner,
                    active=False,
                    reason="Cannot remove myself",
                )
            )

    def test_owner_revokes_invitation_and_old_link_cannot_be_used(self):
        from daymark.identity.schemas import RevokeInvitation
        from daymark.identity.services import revoke_invitation

        _, issued, token = self.issue()
        command = RevokeInvitation(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            invitation=issued["invitation"],
            reason="Offer withdrawn before acceptance",
        )
        result = revoke_invitation(command)
        self.assertEqual(revoke_invitation(command), result)
        self.assertEqual(result["state"], "Revoked")
        with self.assertRaises(DomainError):
            invitation_info(token)

    def recovery(self):
        from daymark.identity.recovery import issue, link
        from daymark.identity.schemas import RecoveryCommand

        command = RecoveryCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            user=self.school["teacher"],
            verification_reason="Owner verified identity against synthetic school staff records",
        )
        issued = issue(command)
        self.assertEqual(issue(command), issued)
        token = link(command.campus, issued["recovery"])["path"].split("#", 1)[1]
        return issued["recovery"], token

    def test_recovery_one_use_expiry_replacement_and_no_secret_audit(self):
        from daymark.identity.recovery import consume
        from daymark.identity.schemas import RecoverPassword

        name, old_token = self.recovery()
        new_name, token = self.recovery()
        self.assertEqual(frappe.db.get_value("Daymark Account Recovery", name, "state"), "Revoked")
        frappe.set_user("Guest")
        password = "Verified-recovery-passphrase-" + uuid4().hex
        with self.assertRaises(DomainError):
            consume(RecoverPassword(token=old_token, password=password))
        self.assertTrue(consume(RecoverPassword(token=token, password=password))["recovered"])
        self.assertEqual(check_password(self.school["teacher"], password), self.school["teacher"])
        with self.assertRaises(DomainError):
            consume(RecoverPassword(token=token, password=password))
        self.assertFalse(
            frappe.db.exists(
                "__Auth",
                {
                    "doctype": "Daymark Account Recovery",
                    "name": new_name,
                    "fieldname": "recovery_secret",
                },
            )
        )
        audits = frappe.get_all(
            "Daymark Audit Event", filters={"campus": self.school["campus"]}, fields=["details"]
        )
        self.assertNotIn(token, frappe.as_json(audits))
        self.assertNotIn(password, frappe.as_json(audits))
        frappe.set_user(self.school["owner"])
        name, expired_token = self.recovery()
        frappe.db.set_value(
            "Daymark Account Recovery", name, "expires_at", add_to_date(now_datetime(), seconds=-1)
        )
        with self.assertRaises(DomainError):
            consume(RecoverPassword(token=expired_token, password=password))

    def test_recovery_rechecks_issuer_authority_and_all_target_campuses(self):
        from daymark.core.documents import insert_owned
        from daymark.identity.recovery import consume, issue
        from daymark.identity.schemas import RecoverPassword, RecoveryCommand

        name, token = self.recovery()
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": self.school["other_campus"],
                "user": self.school["teacher"],
                "school_role": "Teacher",
                "active": 1,
            },
        )
        # Fixture owner manages both fixture campuses; remove their second scope.
        frappe.db.set_value(
            "Daymark Campus Membership",
            {"campus": self.school["other_campus"], "user": self.school["owner"]},
            "active",
            0,
        )
        with self.assertRaises(DomainError):
            consume(RecoverPassword(token=token, password="Denied-recovery-" + uuid4().hex))
        with self.assertRaises(DomainError):
            self.recovery()
        with self.assertRaises(DomainError):
            issue(
                RecoveryCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    user=self.school["owner"],
                    verification_reason="Attempted self recovery must be denied",
                )
            )
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            self.recovery()
        self.assertEqual(frappe.db.get_value("Daymark Account Recovery", name, "state"), "Pending")
