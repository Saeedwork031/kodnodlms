import frappe
from frappe.rate_limiter import rate_limit

from daymark.api.response import endpoint
from daymark.imports import queries, services
from daymark.imports.schemas import PageQuery, ReviewCommand, StageCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, batch: str, offset: int = 0, limit: int = 50):
    return queries.detail(PageQuery(campus=campus, batch=batch, offset=offset, limit=limit))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60)
@endpoint
def stage(payload: dict):
    return services.stage(StageCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review(payload: dict):
    return services.review(ReviewCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def export_students(campus: str, school_class: str):
    return queries.export_students(campus, school_class)
