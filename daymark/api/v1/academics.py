import frappe

from daymark.academics import services
from daymark.academics.schemas import (
    ActivateSession,
    HolidayCommand,
    MasterCommand,
    SessionCommand,
    TeacherAssignment,
    TermCommand,
)
from daymark.api.response import endpoint


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return services.workspace(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def master(payload: dict):
    return services.master(MasterCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def assign_teacher(payload: dict):
    return services.assign_teacher(TeacherAssignment.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def create_session(payload: dict):
    from daymark.academics.sessions import create

    return create(SessionCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def activate_session(payload: dict):
    from daymark.academics.sessions import activate

    return activate(ActivateSession.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def create_term(payload: dict):
    from daymark.academics.sessions import term

    return term(TermCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def change_holiday(payload: dict):
    from daymark.academics.sessions import holiday

    return holiday(HolidayCommand.model_validate(payload))
