from uuid import uuid4

import frappe
from frappe.utils.file_manager import save_file

from daymark.assignments.policies import homework_access
from daymark.core.errors import DomainError, require
from daymark.core.private_images import sanitize_image as sanitize_image


def attach_image(content, native_submission):
    # Re-encoding removes active/trailing content and metadata. Original bytes are never stored.
    return save_file(
        "homework-" + uuid4().hex + ".jpg",
        content,
        "LMS Assignment Submission",
        native_submission,
        is_private=1,
    )


def payload_digest(data):
    import hashlib

    payload = data.model_dump(mode="json")
    if payload.get("image_base64"):
        payload["image_base64"] = hashlib.sha256(payload["image_base64"].encode()).hexdigest()
    return payload


def can_read(file, user):
    if file.attached_to_doctype == "Daymark Homework":
        campus = frappe.db.get_value("Daymark Homework", file.attached_to_name, "campus")
        if not campus or user != frappe.session.user:
            return False
        try:
            _, _, homework, _ = homework_access(campus, file.attached_to_name)
            return homework.attachment == file.name
        except DomainError:
            return False
    if file.attached_to_doctype != "LMS Assignment Submission" or not file.attached_to_name:
        return False
    row = frappe.db.get_value(
        "Daymark Submission",
        {"native_submission": file.attached_to_name},
        ["name", "campus", "homework", "member"],
        as_dict=True,
    )
    if not row or user != frappe.session.user:
        return False
    try:
        _, _, _, student = homework_access(row.campus, row.homework)
        return not student or row.member == user
    except DomainError:
        return False


def download(campus, file):
    from daymark.core.context import authorize

    authorize(campus, "learning")
    require(frappe.db.exists("File", file), "This file is unavailable.", "NOT_FOUND", 404)
    doc = frappe.get_doc("File", file)
    require(
        doc.is_private and can_read(doc, frappe.session.user),
        "This file is unavailable.",
        "NOT_FOUND",
        404,
    )
    actual = frappe.db.get_value(
        doc.attached_to_doctype,
        doc.attached_to_name,
        "campus" if doc.attached_to_doctype == "Daymark Homework" else "custom_daymark_campus",
    )
    require(actual == campus, "This file is unavailable.", "NOT_FOUND", 404)
    frappe.local.response.filename = "homework.jpg"
    frappe.local.response.filecontent = doc.get_content()
    frappe.local.response.type = "download"
    frappe.local.response.display_content_as = "attachment"
    frappe.local.response.content_type = "image/jpeg"
