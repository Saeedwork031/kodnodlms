import frappe

from daymark.api.response import endpoint
from daymark.assessments import authoring, mapping, marking, queries
from daymark.assessments.schemas import (
    ExamCommand,
    GradePolicyCommand,
    ImportMarksCommand,
    MappingCommand,
    MarkCommand,
    ReviewCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, exam: str):
    return queries.detail(campus, exam)


@frappe.whitelist(methods=["GET"])
@endpoint
def report_cards(campus: str, student: str):
    return queries.released(campus, student)


@frappe.whitelist(methods=["POST"])
@endpoint
def policy(payload: dict):
    return authoring.create_policy(GradePolicyCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def create(payload: dict):
    return authoring.create(ExamCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def marks(payload: dict):
    return marking.save_marks(MarkCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review(payload: dict):
    return marking.review(ReviewCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def approve_mapping(payload: dict):
    return mapping.approve(MappingCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def import_marks(payload: dict):
    return mapping.transfer(ImportMarksCommand.model_validate(payload))
