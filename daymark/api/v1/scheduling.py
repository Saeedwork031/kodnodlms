import frappe

from daymark.api.response import endpoint
from daymark.scheduling import services
from daymark.scheduling.schemas import LessonCommand, RescheduleCommand, ScheduleCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str, starts_on: str, ends_on: str):
    return services.workspace(campus, starts_on, ends_on)


@frappe.whitelist(methods=["POST"])
@endpoint
def create(payload: dict):
    return services.create(ScheduleCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def update(payload: dict):
    return services.update(LessonCommand.model_validate(payload))


@frappe.whitelist(methods=["GET"])
@endpoint
def substitutes(campus: str, lesson: str):
    from daymark.scheduling.availability import substitutes as available

    return available(campus, lesson)


@frappe.whitelist(methods=["POST"])
@endpoint
def reschedule(payload: dict):
    from daymark.scheduling.reschedule import reschedule as change

    return change(RescheduleCommand.model_validate(payload))
