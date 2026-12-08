import frappe
from frappe.rate_limiter import rate_limit

from daymark.api.response import endpoint
from daymark.identity import services
from daymark.identity.schemas import AcceptInvitation, InviteCommand, LinkCommand, MembershipCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return services.workspace(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def invite(payload: dict):
    return services.invite(InviteCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def invitation_link(campus: str, name: str):
    return services.invitation_link(campus, name)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60)
@endpoint
def invitation_info(token: str):
    return services.invitation_info(token)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60)
@endpoint
def accept(payload: dict):
    return services.accept(AcceptInvitation.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def membership(payload: dict):
    return services.membership(MembershipCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def student_link(payload: dict):
    return services.link_student(LinkCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def revoke_invitation(payload: dict):
    from daymark.identity.schemas import RevokeInvitation

    return services.revoke_invitation(RevokeInvitation.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=5, seconds=60)
@endpoint
def issue_recovery(payload: dict):
    from daymark.identity.recovery import issue
    from daymark.identity.schemas import RecoveryCommand

    return issue(RecoveryCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def recovery_link(campus: str, name: str):
    from daymark.identity.recovery import link

    return link(campus, name)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60)
@endpoint
def recover(payload: dict):
    from daymark.identity.recovery import consume
    from daymark.identity.schemas import RecoverPassword

    return consume(RecoverPassword.model_validate(payload))
