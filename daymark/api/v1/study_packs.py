import frappe

from daymark.api.response import endpoint
from daymark.study_packs import services
from daymark.study_packs.schemas import PackCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return services.workspace(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def create(payload: dict):
    return services.create(PackCommand.model_validate(payload))
