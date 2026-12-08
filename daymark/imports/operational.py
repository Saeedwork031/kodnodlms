"""Bounded dry reviews and public domain adapters for staff/finance CSV imports."""

import csv
from collections import Counter

import frappe
from frappe.utils import now_datetime

from daymark.accounting import importing as opening
from daymark.accounting.policies import policy_for
from daymark.core.commands import audit, execute, fingerprint
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError, require
from daymark.imports.csv_codec import parse
from daymark.imports.schemas import OpeningRow, StaffRow
from daymark.staff_attendance import importing as staff

MODELS = {"Staff Attendance": StaffRow, "Opening Balances": OpeningRow}


def stage(data):
    from daymark.imports.services import access_for, identity_key

    access = access_for(data.campus, data.kind)
    require(not data.school_class, "Only student imports select an enrollment class.")

    def action():
        try:
            rows, mapping = parse(data.csv_text, data.mapping, MODELS[data.kind])
        except (ValueError, csv.Error) as error:
            require(False, str(error))
        policy = policy_for(access.campus).name if data.kind == "Opening Balances" else None
        identities = {
            r.name: r
            for r in frappe.get_all(
                "Daymark External Identity",
                filters={
                    "campus": access.campus,
                    "source_system": data.source_system,
                    "kind": data.kind,
                },
                fields=["name", "record_name", "fingerprint"],
            )
        }
        logical = Counter(
            (r["values"].get("employee"), r["values"].get("attendance_date"))
            if data.kind == "Staff Attendance"
            else str(r["values"].get("source_reference", "")).strip().casefold()
            for r in rows
            if not r["error"]
        )
        for row in rows:
            v = row["values"]
            row["state"], row["record_name"] = "Rejected", None
            if row["error"]:
                continue
            v["campus"] = v["campus"] or access.campus
            digest = row["fingerprint"] = fingerprint(v)
            old = identities.get(
                identity_key(access.campus, data.source_system, data.kind, v["external_id"])
            )
            try:
                require(v["campus"] == access.campus, "Row campus must match the selected campus.")
                business_key = (
                    (v["employee"], v["attendance_date"])
                    if data.kind == "Staff Attendance"
                    else v["source_reference"].strip().casefold()
                )
                require(
                    logical[business_key] == 1,
                    "Duplicate workday or opening reference within this file.",
                )
                if old:
                    require(
                        old.fingerprint == digest,
                        "This external ID already has different input. Use a reviewed correction.",
                        "CONFLICT",
                        409,
                    )
                    row["state"], row["record_name"] = "Skipped", old.record_name
                else:
                    (
                        staff.validate(access.campus, v)
                        if data.kind == "Staff Attendance"
                        else opening.validate(access, v)
                    )
                    row["state"] = "Ready"
            except DomainError as error:
                row["error"] = error.message
        batch = insert_owned(
            "Daymark Import Batch",
            {
                "campus": access.campus,
                "kind": data.kind,
                "source_system": data.source_system,
                "mapping": frappe.as_json(mapping),
                "source_fingerprint": fingerprint(data.csv_text),
                "policy_reference": policy,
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
                    "batch": batch.name,
                    "row_number": row["row_number"],
                    "external_id": row["values"].get("external_id", "")[:100],
                    "normalized_data": frappe.as_json(row["values"]),
                    "fingerprint": row.get("fingerprint", ""),
                    "state": row["state"],
                    "error": row["error"],
                    "record_type": "Attendance"
                    if data.kind == "Staff Attendance"
                    else "Sales Invoice",
                    "record_name": row["record_name"],
                },
            )
        audit(
            access,
            "import.staged",
            batch.doctype,
            batch.name,
            {"kind": data.kind, "total": len(rows)},
        )
        return {"batch": batch.name, "revision": 1}

    return execute(
        access, "import.stage", data.idempotency_key, data.model_dump(mode="json"), action
    )


def accept(access, batch, row):
    from daymark.imports.worker import external_record, save_identity

    key, record = external_record(access, batch, batch.kind, row.external_id, row.fingerprint)
    if record:
        row.state, row.record_name = "Skipped", record
        return
    values = frappe.parse_json(row.normalized_data)
    if batch.kind == "Staff Attendance":
        record = staff.accept(access.campus, values, key)
    else:
        record = opening.accept(access, batch, values, key)
    save_identity(access, batch, batch.kind, row.external_id, key, row.fingerprint, record)
    row.state, row.record_name = "Accepted", record
