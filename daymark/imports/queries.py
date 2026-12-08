import frappe
from frappe.utils import now_datetime, today

from daymark.core.commands import audit
from daymark.core.context import authorize_class
from daymark.core.errors import require
from daymark.imports.csv_codec import FIELDS, serialize
from daymark.imports.services import KINDS, access_for, batch_for


def workspace(campus):
    access = access_for(campus, None)
    kinds = [kind for kind, roles in KINDS.items() if access.roles & roles]
    from daymark.imports.operational import MODELS

    return {
        "roles": sorted(access.roles),
        "user": access.user,
        "fields": FIELDS,
        "kinds": kinds,
        "templates": {
            "Students": FIELDS,
            **{kind: list(model.model_fields) for kind, model in MODELS.items() if kind in kinds},
        },
        "classes": frappe.get_all(
            "Daymark Class",
            filters={"campus": campus, "active": 1},
            fields=["name", "class_name"],
            order_by="class_name",
            limit=1000,
        )
        if "Students" in kinds
        else [],
        "batches": frappe.get_all(
            "Daymark Import Batch",
            filters={"campus": campus, "kind": ["in", kinds]},
            fields=[
                "name",
                "kind",
                "school_class",
                "source_system",
                "state",
                "revision",
                "total",
                "creation",
                "last_activity",
                "last_error",
            ],
            order_by="creation desc",
            limit=100,
        ),
    }


def detail(data):
    access_for(data.campus, None)
    doc = batch_for(data.campus, data.batch)
    access_for(data.campus, doc.kind)
    counts = {state: 0 for state in ("Ready", "Accepted", "Skipped", "Rejected")}
    for row in frappe.db.sql(
        "SELECT state, COUNT(*) AS total FROM `tabDaymark Import Row` WHERE batch=%s GROUP BY state",
        doc.name,
        as_dict=True,
    ):
        counts[row.state] = row.total
    rows = frappe.get_all(
        "Daymark Import Row",
        filters={"batch": doc.name},
        fields=[
            "name",
            "row_number",
            "external_id",
            "normalized_data",
            "state",
            "error",
            "student",
            "application",
            "record_type",
            "record_name",
        ],
        order_by="row_number",
        start=data.offset,
        page_length=data.limit,
    )
    for row in rows:
        row.normalized_data = frappe.parse_json(row.normalized_data)
    return {
        "batch": doc.name,
        "kind": doc.kind,
        "state": doc.state,
        "revision": doc.revision,
        "total": doc.total,
        "school_class": doc.school_class,
        "source_system": doc.source_system,
        "requested_by": doc.requested_by,
        "approved_by": doc.approved_by,
        "last_activity": doc.last_activity,
        "last_error": doc.last_error,
        "counts": counts,
        "rows": rows,
        "offset": data.offset,
        "limit": data.limit,
    }


def export_students(campus, school_class):
    access = access_for(campus)
    authorize_class(access, school_class, today())
    enrollments = frappe.get_all(
        "Daymark Enrollment",
        filters={"campus": campus, "school_class": school_class},
        fields=["student", "start_date", "end_date", "roll_number", "program_enrollment"],
        order_by="roll_number, start_date",
        limit=5001,
    )
    require(
        len(enrollments) <= 5000,
        "Export is limited to 5,000 enrollment rows. Narrow the class filter.",
    )
    students = {
        r.name: r
        for r in frappe.get_all(
            "Student",
            filters={"name": ["in", [e.student for e in enrollments] or [""]]},
            fields=["name", "student_name", "date_of_birth", "joining_date"],
        )
    }
    rows = [dict(e) | dict(students[e.student]) for e in enrollments]
    # Restricted to enrollment identity/history. No fees, guardian contact, private documents or salary.
    headers = [
        "student",
        "student_name",
        "date_of_birth",
        "joining_date",
        "start_date",
        "end_date",
        "roll_number",
        "program_enrollment",
    ]
    audit(access, "students.exported", "Daymark Class", school_class, {"rows": len(rows)})
    return {
        "filename": "daymark-enrollments.csv",
        "csv": serialize(headers, rows),
        "row_count": len(rows),
        "generated_at": str(now_datetime()),
        "campus": campus,
        "school_class": school_class,
    }
