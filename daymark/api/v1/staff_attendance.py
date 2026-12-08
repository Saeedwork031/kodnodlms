import frappe

from daymark.api.response import endpoint
from daymark.staff_attendance import queries, services
from daymark.staff_attendance.schemas import MarkCommand, PeriodCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def register(campus: str, attendance_date: str):
    return queries.register(campus, attendance_date)


@frappe.whitelist(methods=["GET"])
@endpoint
def month(campus: str, period: str):
    return queries.month(campus, period)


@frappe.whitelist(methods=["POST"])
@endpoint
def mark(payload: dict):
    return services.mark(MarkCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def transition(payload: dict):
    return services.transition(PeriodCommand.model_validate(payload))
