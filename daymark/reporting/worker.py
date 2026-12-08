import json
from uuid import uuid4

import frappe
from frappe.utils import add_to_date, now_datetime
from frappe.utils.file_manager import save_file

from daymark.core.commands import audit
from daymark.core.context import authorize
from daymark.core.documents import save_owned
from daymark.core.errors import DomainError
from daymark.imports.csv_codec import serialize
from daymark.reporting.datasets import build
from daymark.reporting.policies import authorize_query, company_scope
from daymark.reporting.schemas import ReportQuery


def claim(name):
    rows = frappe.db.sql(
        "SELECT name FROM `tabDaymark Report Job` WHERE name=%s FOR UPDATE SKIP LOCKED", name
    )
    if not rows:
        return None
    job = frappe.get_doc("Daymark Report Job", name)
    if job.state == "Running" and job.started_at < add_to_date(now_datetime(), minutes=-10):
        job.state = "Queued"
    if job.state != "Queued":
        return None
    job.state, job.lease, job.started_at = "Running", uuid4().hex, now_datetime()
    save_owned(job)
    return job.lease


def process(name):
    lease = claim(name)
    frappe.db.commit()
    if not lease:
        return False
    original_user = frappe.session.user
    previous_export = frappe.flags.get("daymark_export_job")
    try:
        frappe.flags.daymark_export_job = True
        job = frappe.get_doc("Daymark Report Job", name)
        frappe.set_user(job.requested_by)
        query = ReportQuery.model_validate(frappe.parse_json(job.query))
        result = build(query)
        # End the snapshot transaction, then re-read membership before publishing.
        frappe.db.commit()
        frappe.db.sql("SELECT name FROM `tabDaymark Report Job` WHERE name=%s FOR UPDATE", name)
        job = frappe.get_doc("Daymark Report Job", name)
        if job.state != "Running" or job.lease != lease:
            return False
        authorize_query(query)
        if query.report == "Trial Balance":
            for company in {
                frappe.db.get_value("Daymark Campus", c, "company") for c in query.campuses
            }:
                company_scope(company)
        output = serialize(result["columns"], result["rows"])
        # Native File deduplicates identical bytes, including two independently
        # authorized reports. Its duplicate-file check would otherwise deny the
        # second requester. Only this freshly generated, already scoped CSV is
        # persisted as the service identity; downloads still check this job's
        # requester and current permissions. No supplied path/URL is accepted.
        requester = frappe.session.user
        try:
            frappe.set_user("Administrator")
            file = save_file(
                "daymark-" + name + ".csv",
                output.encode("utf-8"),
                job.doctype,
                job.name,
                is_private=1,
            )
        finally:
            frappe.set_user(requester)
        job.result_file = file.name
        result["rows"] = result["rows"][:100]
        job.summary = json.dumps(result, default=str)
        job.state, job.completed_at, job.last_error = "Completed", now_datetime(), None
        save_owned(job)
        audit(
            authorize(job.campus),
            "report.completed",
            job.doctype,
            job.name,
            {"rows": result["row_count"]},
        )
        frappe.db.commit()
        return True
    except Exception as error:
        frappe.db.rollback()
        frappe.db.sql("SELECT name FROM `tabDaymark Report Job` WHERE name=%s FOR UPDATE", name)
        job = frappe.get_doc("Daymark Report Job", name)
        if job.state == "Running" and job.lease == lease:
            job.state, job.completed_at = "Failed", now_datetime()
            job.last_error = (
                error.message
                if isinstance(error, DomainError)
                else f"Report generation failed ({type(error).__name__}). Retry a new report or contact the administrator."
            )
            save_owned(job)
            frappe.db.commit()
        return False
    finally:
        frappe.flags.daymark_export_job = previous_export
        frappe.set_user(original_user)


def drain():
    for name in frappe.get_all(
        "Daymark Report Job",
        filters={"state": ["in", ["Queued", "Running"]]},
        pluck="name",
        order_by="creation",
        limit=10,
    ):
        process(name)
