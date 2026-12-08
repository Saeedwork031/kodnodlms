import frappe
from frappe.rate_limiter import rate_limit

from daymark.api.response import endpoint
from daymark.reporting import services
from daymark.reporting.schemas import CancelCommand, CreateCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return services.workspace(campus)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
@endpoint
def create(payload: dict):
    return services.create(CreateCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def cancel(payload: dict):
    return services.cancel(CancelCommand.model_validate(payload))


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, job: str):
    return services.detail(campus, job)


@frappe.whitelist(methods=["POST"])
@endpoint
def download(campus: str, job: str):
    filename, content = services.download(campus, job)
    frappe.local.response.filename = filename
    frappe.local.response.filecontent = content
    frappe.local.response.type = "download"
    frappe.local.response.display_content_as = "attachment"
    frappe.local.response_headers["Cache-Control"] = "private, no-store"
