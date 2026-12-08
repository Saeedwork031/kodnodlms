import frappe

from daymark.api.response import endpoint
from daymark.assignments import authoring, files, queries, submissions
from daymark.assignments.schemas import (
    GradeCommand,
    HomeworkCommand,
    PublishCommand,
    SubmissionCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, homework: str):
    return queries.detail(campus, homework)


@frappe.whitelist(methods=["POST"])
@endpoint
def create(payload: dict):
    return authoring.create(HomeworkCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def publish(payload: dict):
    return authoring.publish(PublishCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def submit(payload: dict):
    return submissions.submit(SubmissionCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def grade(payload: dict):
    return submissions.grade(GradeCommand.model_validate(payload))


@frappe.whitelist(methods=["GET"])
@endpoint
def download(campus: str, file: str):
    files.download(campus, file)
