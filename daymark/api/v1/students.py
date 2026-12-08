import frappe

from daymark.api.response import endpoint
from daymark.students import exit_adjustments, lifecycle
from daymark.students.schemas import ExitRequest, ExitReview, Transition


@frappe.whitelist(methods=["GET"])
@endpoint
def profile(campus: str, student: str, period: str | None = None):
    return lifecycle.profile(campus, student, period)


@frappe.whitelist(methods=["POST"])
@endpoint
def transition(payload: dict):
    return lifecycle.transition(Transition.model_validate(payload))


@frappe.whitelist(methods=["GET"])
@endpoint
def exit_preview(campus: str, student: str, effective_date: str):
    from datetime import date

    from pydantic import TypeAdapter

    return exit_adjustments.preview(
        campus, student, TypeAdapter(date).validate_python(effective_date)
    )


@frappe.whitelist(methods=["GET"])
@endpoint
def exit_history(campus: str, student: str):
    return exit_adjustments.history(campus, student)


@frappe.whitelist(methods=["POST"])
@endpoint
def request_exit(payload: dict):
    return exit_adjustments.request(ExitRequest.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review_exit(payload: dict):
    return exit_adjustments.review(ExitReview.model_validate(payload))
