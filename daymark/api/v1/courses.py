import frappe

from daymark.api.response import endpoint
from daymark.courses import services
from daymark.courses.schemas import (
    CourseCommand,
    OutlineCommand,
    ProgressCommand,
    PublishCommand,
    SyncCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return services.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, course_link: str):
    return services.detail(campus, course_link)


@frappe.whitelist(methods=["POST"])
@endpoint
def create(payload: dict):
    return services.create(CourseCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def outline(payload: dict):
    return services.outline(OutlineCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def publish(payload: dict):
    return services.publish(PublishCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def sync(payload: dict):
    return services.sync(SyncCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def progress(payload: dict):
    return services.progress(ProgressCommand.model_validate(payload))
