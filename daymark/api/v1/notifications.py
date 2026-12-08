import frappe

from daymark.api.response import endpoint
from daymark.notifications import services
from daymark.notifications.schemas import PreferenceCommand, ReadCommand, ReassignCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return services.workspace(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def read(payload: dict):
    return services.mark_read(ReadCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def preferences(payload: dict):
    return services.preferences(PreferenceCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def reassign_leave(payload: dict):
    return services.reassign_leave(ReassignCommand.model_validate(payload))
