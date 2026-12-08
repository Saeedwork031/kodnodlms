import frappe
from frappe.rate_limiter import rate_limit

from daymark.api.response import endpoint
from daymark.documents import services
from daymark.documents.schemas import RecordQuery, RetireCommand, UploadCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def listing(campus: str, kind: str, record: str):
    return services.listing(RecordQuery(campus=campus, kind=kind, record=record))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=15, seconds=60)
@endpoint
def upload(payload: dict):
    return services.upload(UploadCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def retire(payload: dict):
    return services.retire(RetireCommand.model_validate(payload))


@frappe.whitelist(methods=["GET"])
@endpoint
def download(campus: str, document: str):
    services.download(campus, document)
