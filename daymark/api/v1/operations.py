import frappe

from daymark.api.response import endpoint
from daymark.operations import health, services
from daymark.operations.schemas import RetryCommand


@frappe.whitelist(allow_guest=True, methods=["GET"])
def live():
    return {"live": True}


@frappe.whitelist(methods=["GET"])
@endpoint
def readiness(campus: str):
    return health.readiness(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return services.workspace(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def retry(payload: dict):
    return services.retry(RetryCommand.model_validate(payload))
