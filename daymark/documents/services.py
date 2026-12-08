"""Scoped personnel/admission images with retained history and audited downloads."""

import hashlib
from uuid import uuid4

import frappe
from frappe.utils.file_manager import save_file

from daymark.core.commands import audit, execute
from daymark.core.context import authorize
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import DomainError, require
from daymark.core.private_images import sanitize_image


def record_access(campus, kind, record):
    access = authorize(campus, "school" if kind == "Admission" else "people")
    require(
        not access.support_read_only,
        "Private documents are unavailable to support access.",
        "FORBIDDEN",
        403,
    )
    doctype = "Daymark Admission" if kind == "Admission" else "Daymark Employee Profile"
    field = "name" if kind == "Admission" else "employee"
    require(
        frappe.db.exists(doctype, {"campus": campus, field: record}),
        "This record is unavailable.",
        "NOT_FOUND",
        404,
    )
    return access


def listing(data):
    record_access(data.campus, data.kind, data.record)
    return {
        "documents": frappe.get_all(
            "Daymark Private Document",
            filters={"campus": data.campus, "kind": data.kind, "record_name": data.record},
            fields=["name", "category", "state", "uploaded_by", "creation", "reason"],
            order_by="creation desc",
            limit=200,
        )
    }


def upload(data):
    access = record_access(data.campus, data.kind, data.record)
    payload = data.model_dump(mode="json")
    payload["image_base64"] = hashlib.sha256(data.image_base64.encode()).hexdigest()

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        require(
            frappe.db.count(
                "Daymark Private Document",
                {"campus": data.campus, "kind": data.kind, "record_name": data.record},
            )
            < 200,
            "This record has reached its 200-document retention limit. Contact the administrator.",
        )
        content = sanitize_image(data.image_base64)
        doc = insert_owned(
            "Daymark Private Document",
            {
                "campus": data.campus,
                "kind": data.kind,
                "record_name": data.record,
                "category": data.category.strip(),
                "state": "Active",
                "uploaded_by": access.user,
                "reason": data.reason,
            },
        )
        # The caller has supplied actual image bytes; no existing file URL is
        # accepted. Service persistence handles native byte deduplication while
        # access remains tied to the separately scoped document metadata.
        try:
            frappe.set_user("Administrator")
            file = save_file(
                "school-document-" + uuid4().hex + ".jpg",
                content,
                doc.doctype,
                doc.name,
                is_private=1,
            )
        finally:
            frappe.set_user(access.user)
        doc.file = file.name
        save_owned(doc)
        audit(
            access,
            "document.uploaded",
            doc.doctype,
            doc.name,
            {"kind": data.kind, "record": data.record, "category": doc.category},
        )
        return {"document": doc.name, "state": doc.state}

    return execute(access, "document.upload", data.idempotency_key, payload, action)


def scoped(campus, name):
    authorize(campus)
    require(
        frappe.db.exists("Daymark Private Document", {"name": name, "campus": campus}),
        "This document is unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Private Document", name)
    access = record_access(campus, doc.kind, doc.record_name)
    return access, doc


def retire(data):
    access, doc = scoped(data.campus, data.document)

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        doc.reload()
        require(doc.state == "Active", "This document is already retired.", "CONFLICT", 409)
        doc.state = "Retired"
        save_owned(doc)
        audit(access, "document.retired", doc.doctype, doc.name, {"reason": data.reason})
        return {"document": doc.name, "state": doc.state}

    return execute(
        access, "document.retire", data.idempotency_key, data.model_dump(mode="json"), action
    )


def can_read(file, user):
    if user != frappe.session.user or file.attached_to_doctype != "Daymark Private Document":
        return False
    campus = frappe.db.get_value("Daymark Private Document", file.attached_to_name, "campus")
    if not campus:
        return False
    try:
        _, doc = scoped(campus, file.attached_to_name)
        return doc.file == file.name
    except DomainError:
        return False


def download(campus, document):
    access, doc = scoped(campus, document)
    file = frappe.get_doc("File", doc.file)
    require(
        file.is_private and can_read(file, access.user),
        "This document is unavailable.",
        "NOT_FOUND",
        404,
    )
    audit(access, "document.downloaded", doc.doctype, doc.name)
    frappe.local.flags.commit = True
    frappe.local.response.filename = "school-document.jpg"
    frappe.local.response.filecontent = file.get_content()
    frappe.local.response.type = "download"
    frappe.local.response.display_content_as = "attachment"
    frappe.local.response.content_type = "image/jpeg"
