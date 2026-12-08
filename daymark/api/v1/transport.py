import frappe

from daymark.api.response import endpoint
from daymark.transport import billing, queries, services
from daymark.transport.schemas import (
    BillCommand,
    EndCommand,
    FareCommand,
    FareReview,
    ReplaceServiceCommand,
    ReverseBill,
    RiderCommand,
    RouteCommand,
    ServiceCommand,
    SettingsCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def billing_preview(campus: str, period: str):
    return billing.preview(campus, period)


@frappe.whitelist(methods=["POST"])
@endpoint
def configure(payload: dict):
    return billing.configure(SettingsCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def create_route(payload: dict):
    return services.create_route(RouteCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def assign_service(payload: dict):
    return services.assign_service(ServiceCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def replace_service(payload: dict):
    return services.replace_service(ReplaceServiceCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def propose_fare(payload: dict):
    return services.propose_fare(FareCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review_fare(payload: dict):
    return services.review_fare(FareReview.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def assign_rider(payload: dict):
    return services.assign_rider(RiderCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def end_assignment(payload: dict):
    return services.end_assignment(EndCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def post_billing(payload: dict):
    return billing.post(BillCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def reverse_billing(payload: dict):
    return billing.reverse(ReverseBill.model_validate(payload))
