import frappe
from frappe.utils import now_datetime

from daymark.core.commands import audit, execute
from daymark.core.context import accessible_campuses, authorize
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.reporting.policies import ROLES, authorize_query, company_scope
from daymark.reporting.schemas import ReportQuery


def scoped_job(campus, name):
    access = authorize(campus)
    require(
        frappe.db.exists(
            "Daymark Report Job", {"name": name, "campus": campus, "requested_by": access.user}
        ),
        "Report unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Report Job", name)
    query = ReportQuery.model_validate(frappe.parse_json(doc.query))
    authorize_query(query)
    if query.report == "Trial Balance":
        for company in {
            frappe.db.get_value("Daymark Campus", c, "company") for c in query.campuses
        }:
            company_scope(company)
    return doc


def create(data):
    access = authorize(data.campus)
    authorize_query(data.query)
    require(data.campus in data.query.campuses, "Include the current campus in the report.")

    def action():
        doc = insert_owned(
            "Daymark Report Job",
            {
                "campus": access.campus,
                "query": frappe.as_json(data.query.model_dump(mode="json")),
                "state": "Queued",
                "requested_by": access.user,
            },
        )
        audit(
            access,
            "report.requested",
            doc.doctype,
            doc.name,
            {"report": data.query.report, "campuses": data.query.campuses},
        )
        frappe.enqueue(
            "daymark.reporting.worker.process",
            name=doc.name,
            enqueue_after_commit=True,
            job_id="daymark-report-" + doc.name,
            deduplicate=True,
        )
        return {"job": doc.name, "state": doc.state}

    return execute(
        access, "report.create", data.idempotency_key, data.model_dump(mode="json"), action
    )


def cancel(data):
    access = authorize(data.campus)

    def action():
        scoped_job(access.campus, data.job)
        frappe.db.sql("SELECT name FROM `tabDaymark Report Job` WHERE name=%s FOR UPDATE", data.job)
        doc = frappe.get_doc("Daymark Report Job", data.job)
        require(
            doc.state in {"Queued", "Running"},
            "Only a queued/running report can be cancelled.",
            "CONFLICT",
            409,
        )
        doc.state, doc.completed_at = "Cancelled", now_datetime()
        save_owned(doc)
        audit(access, "report.cancelled", doc.doctype, doc.name, {"reason": data.reason})
        return {"job": doc.name, "state": doc.state}

    return execute(
        access, "report.cancel", data.idempotency_key, data.model_dump(mode="json"), action
    )


def workspace(campus):
    access = authorize(campus)
    allowed = [name for name, roles in ROLES.items() if roles & access.roles]
    require(allowed, "Your role does not have report access.", "FORBIDDEN", 403)
    result = {
        "reports": allowed,
        "jobs": frappe.get_all(
            "Daymark Report Job",
            filters={"campus": campus, "requested_by": access.user},
            fields=["name", "state", "creation", "completed_at", "last_error", "query"],
            order_by="creation desc",
            limit=100,
        ),
    }
    result["campuses"] = []
    for campus_id in accessible_campuses():
        scoped = authorize(campus_id)
        result["campuses"].append(
            {
                "name": campus_id,
                "campus_name": frappe.db.get_value("Daymark Campus", campus_id, "campus_name"),
                "reports": [name for name, roles in ROLES.items() if roles & scoped.roles],
            }
        )
    for row in result["jobs"]:
        row.query = frappe.parse_json(row.query)
    return result


def detail(campus, job):
    doc = scoped_job(campus, job)
    return {
        "job": doc.name,
        "state": doc.state,
        "query": frappe.parse_json(doc.query),
        "summary": frappe.parse_json(doc.summary) if doc.summary else None,
        "last_error": doc.last_error,
        "created_at": doc.creation,
        "started_at": doc.started_at,
        "completed_at": doc.completed_at,
    }


def download(campus, job):
    doc = scoped_job(campus, job)
    require(
        doc.state == "Completed" and doc.result_file,
        "This report is not ready to download.",
        "CONFLICT",
        409,
    )
    file = frappe.get_doc("File", doc.result_file)
    audit(authorize(campus), "report.downloaded", doc.doctype, doc.name)
    return file.file_name, file.get_content()
