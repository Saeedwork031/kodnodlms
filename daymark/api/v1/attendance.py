import frappe

from daymark.api.response import endpoint
from daymark.attendance import services
from daymark.attendance.schemas import AttendancePolicyCommand, RegisterCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def register(
    campus: str,
    school_class: str,
    school_date: str,
    register_kind: str = "Daily",
    slot: str = "daily",
):
    return services.get_register(campus, school_class, school_date, register_kind, slot)


@frappe.whitelist(methods=["POST"])
@endpoint
def submit(payload: dict):
    return services.submit(RegisterCommand.model_validate(payload))


@frappe.whitelist(methods=["GET"])
@endpoint
def monthly(campus: str, school_class: str, month: str):
    from daymark.attendance.reports import monthly as report

    return report(campus, school_class, month)


@frappe.whitelist(methods=["GET"])
@endpoint
def policies(campus: str):
    from daymark.attendance.policies import workspace

    return workspace(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def configure(payload: dict):
    from daymark.attendance.policies import configure as approve

    return approve(AttendancePolicyCommand.model_validate(payload))
