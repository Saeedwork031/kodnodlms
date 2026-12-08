import frappe

from daymark.api.response import endpoint
from daymark.leave import queries, services
from daymark.leave.schemas import RequestCommand, ReviewCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def request(payload: dict):
    return services.request(RequestCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review(payload: dict):
    return services.review(ReviewCommand.model_validate(payload))
