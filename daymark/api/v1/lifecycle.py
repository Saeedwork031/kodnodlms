import frappe

from daymark.api.response import endpoint
from daymark.onboarding import lifecycle
from daymark.onboarding.lifecycle_schemas import ActivationCommand, GrantCommand, RevokeCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str | None = None):
    return lifecycle.workspace(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def activate(payload: dict):
    return lifecycle.activate(ActivationCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def grant_support(payload: dict):
    return lifecycle.grant_support(GrantCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def revoke_support(payload: dict):
    return lifecycle.revoke_support(RevokeCommand.model_validate(payload))
