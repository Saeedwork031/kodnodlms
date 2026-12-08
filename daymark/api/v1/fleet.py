import frappe

from daymark.api.response import endpoint
from daymark.fleet import queries, services
from daymark.fleet.schemas import (
    CancelCommand,
    CorrectionCommand,
    CorrectionReview,
    DriverCommand,
    LogCommand,
    OutageCommand,
    VehicleCommand,
    VehicleUpdate,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str, day: str | None = None):
    return queries.workspace(campus, day)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, vehicle: str):
    return queries.detail(campus, vehicle)


@frappe.whitelist(methods=["POST"])
@endpoint
def create_vehicle(payload: dict):
    return services.create_vehicle(VehicleCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def update_vehicle(payload: dict):
    return services.update_vehicle(VehicleUpdate.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def assign_driver(payload: dict):
    return services.assign_driver(DriverCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def outage(payload: dict):
    return services.outage(OutageCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def cancel_assignment(payload: dict):
    return services.cancel_assignment(CancelCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def record_log(payload: dict):
    return services.record_log(LogCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def correct_odometer(payload: dict):
    return services.correct_odometer(CorrectionCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review_correction(payload: dict):
    return services.review_correction(CorrectionReview.model_validate(payload))
