import csv

import frappe
from frappe.utils import getdate, now_datetime, today, validate_email_address

from daymark.core.commands import audit, execute, fingerprint, stable_id
from daymark.core.context import authorize, authorize_class, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.imports.csv_codec import parse

KINDS = {
    "Students": {"Owner", "Principal", "Admissions"},
    "Staff Attendance": {"Owner", "Principal", "HR"},
    "Opening Balances": {"Owner", "Principal", "Accountant"},
}


def access_for(campus, kind="Students"):
    access = authorize(campus)
    require_roles(access, *KINDS.get(kind, set().union(*KINDS.values())))
    require(
        frappe.db.get_value("User", access.user, "enabled"),
        "This import account is disabled.",
        "FORBIDDEN",
        403,
    )
    return access


def batch_for(campus, name, lock=False):
    require(
        frappe.db.exists("Daymark Import Batch", {"campus": campus, "name": name}),
        "Import unavailable.",
        "NOT_FOUND",
        404,
    )
    if lock:
        frappe.db.sql("SELECT name FROM `tabDaymark Import Batch` WHERE name=%s FOR UPDATE", name)
    return frappe.get_doc("Daymark Import Batch", name)


def identity_key(campus, system, kind, external_id):
    return stable_id(campus, system, kind, external_id)


def guardian_values(values):
    return {
        "guardian_name": values["guardian_name"],
        "email": values["guardian_email"],
        "mobile": values["guardian_mobile"],
    }


def stage(data):
    if data.kind != "Students":
        from daymark.imports.operational import stage as stage_operational

        return stage_operational(data)
    access = access_for(data.campus)
    require(data.school_class, "Choose the enrollment class.")

    def action():
        authorize_class(access, data.school_class, today())
        school_class = frappe.get_doc("Daymark Class", data.school_class)
        year = frappe.get_doc("Academic Year", school_class.academic_year)
        try:
            rows, mapping = parse(data.csv_text, data.mapping)
        except (ValueError, csv.Error) as error:
            require(False, str(error))
        existing = {
            r.name: r
            for r in frappe.get_all(
                "Daymark External Identity",
                filters={"campus": access.campus, "source_system": data.source_system},
                fields=["name", "fingerprint", "record_name"],
            )
        }
        guardians = {}
        for row in rows:
            if row["error"]:
                continue
            v = row["values"]
            v["campus"] = v["campus"] or access.campus
            if v["campus"] != access.campus:
                row["error"] = "Row campus must match the selected campus."
            elif getdate(v["admission_date"]) > getdate(today()):
                row["error"] = "Original admission date cannot be in the future."
            elif (
                not getdate(year.year_start_date)
                <= getdate(v["enrollment_date"])
                <= getdate(year.year_end_date)
            ):
                row["error"] = "Enrollment date must be within the selected class session."
            elif v["guardian_email"] and not validate_email_address(v["guardian_email"]):
                row["error"] = "Guardian email is invalid."
            if v["guardian_id"]:
                key = identity_key(access.campus, data.source_system, "Guardian", v["guardian_id"])
                digest = fingerprint(guardian_values(v))
                if (key in existing and existing[key].fingerprint != digest) or (
                    key in guardians and guardians[key] != digest
                ):
                    row["error"] = (
                        "Guardian external ID has different contact details. Use a reviewed identity correction."
                    )
                guardians[key] = digest
            row["fingerprint"] = fingerprint({"school_class": data.school_class, **v})
            key = identity_key(access.campus, data.source_system, "Student", v["external_id"])
            old = existing.get(key)
            if old and old.fingerprint != row["fingerprint"]:
                row["error"] = (
                    "Student external ID already exists with different input. Use the student lifecycle workflow."
                )
            row["state"] = "Rejected" if row["error"] else "Skipped" if old else "Ready"
            row["student"] = old.record_name if old and not row["error"] else None
        doc = insert_owned(
            "Daymark Import Batch",
            {
                "campus": access.campus,
                "kind": "Students",
                "school_class": data.school_class,
                "source_system": data.source_system,
                "mapping": frappe.as_json(mapping),
                "source_fingerprint": fingerprint(data.csv_text),
                "state": "Draft",
                "revision": 1,
                "requested_by": access.user,
                "total": len(rows),
                "last_activity": now_datetime(),
            },
        )
        for row in rows:
            insert_owned(
                "Daymark Import Row",
                {
                    "campus": access.campus,
                    "batch": doc.name,
                    "row_number": row["row_number"],
                    "external_id": row["values"].get("external_id", "")[:100],
                    "normalized_data": frappe.as_json(row["values"]),
                    "fingerprint": row.get("fingerprint", ""),
                    "state": row.get("state", "Rejected"),
                    "error": row["error"],
                    "student": row.get("student"),
                },
            )
        audit(access, "import.staged", doc.doctype, doc.name, {"total": len(rows)})
        return {"batch": doc.name, "revision": 1}

    return execute(
        access, "import.stage", data.idempotency_key, data.model_dump(mode="json"), action
    )


def review(data):
    # First check broad import access, then the record's exact domain before
    # returning any row data or mutating its state.
    access_for(data.campus, None)
    existing = batch_for(data.campus, data.batch)
    access = access_for(data.campus, existing.kind)
    require_roles(access, "Owner", "Principal")

    def action():
        doc = batch_for(access.campus, data.batch, lock=True)
        require(
            doc.revision == data.expected_revision,
            "The import changed. Reload before continuing.",
            "CONFLICT",
            409,
        )
        if data.action == "Approve":
            require(doc.state == "Draft", "Only a dry-run draft can be approved.", "CONFLICT", 409)
            require(
                frappe.db.exists("Daymark Import Row", {"batch": doc.name, "state": "Ready"}),
                "No valid rows remain to import.",
            )
            if doc.kind == "Opening Balances":
                from daymark.accounting.importing import approve_batch

                approve_batch(access, doc)
            doc.approved_by, doc.state = access.user, "Queued"
        elif data.action == "Pause":
            require(doc.state in {"Queued", "Running"}, "Only a queued/running import can pause.")
            doc.state = "Paused"
        elif data.action == "Resume":
            require(doc.state == "Paused", "Only a paused import can resume.")
            if doc.kind == "Opening Balances":
                from daymark.accounting.importing import approve_batch

                approve_batch(access, doc)
            doc.approved_by, doc.state = access.user, "Queued"
        else:
            require(
                doc.state in {"Draft", "Queued", "Running", "Paused"},
                "This import is already finished.",
            )
            doc.state = "Cancelled"
            # Accepted rows remain; cancellation only stops work not yet committed.
        doc.revision += 1
        doc.last_error, doc.last_activity = None, now_datetime()
        save_owned(doc)
        audit(
            access, "import." + data.action.lower(), doc.doctype, doc.name, {"reason": data.reason}
        )
        if doc.state == "Queued":
            frappe.enqueue(
                "daymark.imports.worker.run_batch",
                name=doc.name,
                enqueue_after_commit=True,
                job_id=f"daymark-import-{doc.name}-{doc.revision}",
                deduplicate=True,
            )
        return {"batch": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access, "import.review", data.idempotency_key, data.model_dump(mode="json"), action
    )
