"""Durable, bounded import chunks. Each chunk commits accepted rows and provenance together."""

import frappe
from frappe.utils import now_datetime

from daymark.admissions import services as admissions
from daymark.admissions.schemas import ApplicationCommand, DecisionCommand, GuardianCommand
from daymark.core.commands import audit, fingerprint
from daymark.core.context import require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import DomainError, require
from daymark.imports.services import access_for, guardian_values, identity_key


def external_record(access, batch, kind, external_id, digest):
    key = identity_key(access.campus, batch.source_system, kind, external_id)
    old = frappe.db.get_value(
        "Daymark External Identity", key, ["record_name", "fingerprint"], as_dict=True
    )
    if old:
        require(
            old.fingerprint == digest,
            "This external identity has changed since dry run.",
            "CONFLICT",
            409,
        )
    return key, old.record_name if old else None


def save_identity(access, batch, kind, external_id, key, digest, record):
    insert_owned(
        "Daymark External Identity",
        {
            "campus": access.campus,
            "source_system": batch.source_system,
            "kind": kind,
            "external_id": external_id,
            "fingerprint": digest,
            "record_name": record,
            "first_batch": batch.name,
        },
        name=key,
    )


def accept_row(access, batch, row):
    if batch.kind != "Students":
        from daymark.imports.operational import accept

        return accept(access, batch, row)
    values = frappe.parse_json(row.normalized_data)
    key, student = external_record(access, batch, "Student", row.external_id, row.fingerprint)
    if student:
        row.state, row.student = "Skipped", student
        return
    guardian = None
    if values["guardian_id"]:
        contact = guardian_values(values)
        digest = fingerprint(contact)
        guardian_key, guardian = external_record(
            access, batch, "Guardian", values["guardian_id"], digest
        )
        if not guardian:
            guardian = admissions.create_guardian(
                GuardianCommand(
                    campus=access.campus,
                    idempotency_key="import-guardian:" + guardian_key,
                    **contact,
                )
            )["guardian"]
            save_identity(
                access, batch, "Guardian", values["guardian_id"], guardian_key, digest, guardian
            )
    application = admissions.apply(
        ApplicationCommand(
            campus=access.campus,
            idempotency_key="import-application:" + key,
            school_class=batch.school_class,
            first_name=values["first_name"],
            last_name=values["last_name"],
            date_of_birth=values["date_of_birth"],
            application_date=values["admission_date"],
            joining_date=values["enrollment_date"],
            kind="Existing",
            guardian=guardian,
            relation=values["relation"],
            b_form_status="Pending",
            source_id=key,
        )
    )["application"]
    student = admissions.decide(
        DecisionCommand(
            campus=access.campus,
            idempotency_key="import-approve:" + key,
            application=application,
            expected_revision=1,
            decision="Approve",
            reason="Approved existing-student import " + batch.name,
        )
    )["student"]
    save_identity(access, batch, "Student", row.external_id, key, row.fingerprint, student)
    row.student, row.application, row.state = student, application, "Accepted"


def process_batch(name, limit=20):
    require(1 <= limit <= 50, "Import chunk limit must be between 1 and 50.")
    locked = frappe.db.sql(
        "SELECT name FROM `tabDaymark Import Batch` WHERE name=%s FOR UPDATE SKIP LOCKED", name
    )
    if not locked:
        return False
    batch = frappe.get_doc("Daymark Import Batch", name)
    if batch.state not in {"Queued", "Running"}:
        return False
    original_user = frappe.session.user
    try:
        frappe.set_user(batch.approved_by)
        access = access_for(batch.campus, batch.kind)
        require_roles(access, "Owner", "Principal")
        access_for_as_creator = batch.requested_by
        # Revalidate both original operator and current approver before processing private rows.
        frappe.set_user(access_for_as_creator)
        access_for(batch.campus, batch.kind)
        frappe.set_user(batch.approved_by)
        frappe.db.sql("SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", batch.campus)
        if batch.kind == "Opening Balances":
            from daymark.accounting.importing import approve_batch

            approve_batch(access, batch)
        batch.state = "Running"
        rows = frappe.get_all(
            "Daymark Import Row",
            filters={"batch": name, "state": "Ready"},
            pluck="name",
            order_by="row_number",
            limit=limit,
        )
        for row_name in rows:
            row = frappe.get_doc("Daymark Import Row", row_name)
            savepoint = "import_row"
            frappe.db.savepoint(savepoint)
            try:
                accept_row(access, batch, row)
                row.error = None
            except (DomainError, frappe.ValidationError) as error:
                frappe.db.rollback(save_point=savepoint)
                row.state = "Rejected"
                row.error = (
                    error.message
                    if isinstance(error, DomainError)
                    else "Native record validation failed. Review this row with the school administrator."
                )
            save_owned(row)
        if not frappe.db.exists("Daymark Import Row", {"batch": name, "state": "Ready"}):
            batch.state = "Completed"
        batch.last_error, batch.last_activity = None, now_datetime()
        batch.revision += 1
        save_owned(batch)
        audit(
            access,
            "import.chunk_completed",
            batch.doctype,
            batch.name,
            {"rows": len(rows), "state": batch.state},
        )
        return True
    except DomainError:
        batch.state, batch.last_error = (
            "Paused",
            "Import access changed. An authorized owner must review and resume.",
        )
        batch.revision += 1
        save_owned(batch)
        return False
    finally:
        frappe.set_user(original_user)


def run_batch(name):
    try:
        process_batch(name)
        frappe.db.commit()
        batch = frappe.get_doc("Daymark Import Batch", name)
        if batch.state == "Running":
            frappe.enqueue(
                "daymark.imports.worker.run_batch",
                name=name,
                job_id=f"daymark-import-{name}-{batch.revision}",
                deduplicate=True,
            )
    except Exception as error:
        mark_failed(name, error)


def mark_failed(name, error):
    frappe.db.rollback()
    frappe.db.sql("SELECT name FROM `tabDaymark Import Batch` WHERE name=%s FOR UPDATE", name)
    batch = frappe.get_doc("Daymark Import Batch", name)
    if batch.state not in {"Queued", "Running"}:
        frappe.db.commit()
        return
    batch.state = "Paused"
    batch.last_error = (
        f"Worker failed ({type(error).__name__}). Committed rows are retained; review and resume."
    )
    batch.revision += 1
    batch.last_activity = now_datetime()
    save_owned(batch)
    frappe.db.commit()


def drain():
    for name in frappe.get_all(
        "Daymark Import Batch",
        filters={"state": ["in", ["Queued", "Running"]]},
        pluck="name",
        limit=10,
        order_by="creation",
    ):
        try:
            process_batch(name)
            frappe.db.commit()
        except Exception as error:
            mark_failed(name, error)
