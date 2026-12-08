"""An opaque fingerprint lets active pages discard data after effective access changes."""

import hashlib

import frappe
from frappe.utils import getdate, today


def fingerprint(user):
    day = today()
    guardian = frappe.get_all(
        "Daymark Guardian Link",
        filters={"guardian_user": user, "verified": 1},
        fields=["name", "campus", "student", "modified"],
        order_by="name",
    )
    student = frappe.get_all(
        "Daymark Student User",
        filters={"user": user, "active": 1},
        fields=["name", "campus", "student", "modified"],
        order_by="name",
    )
    learners = {r.student for r in guardian + student}
    enrollments = (
        frappe.get_all(
            "Daymark Enrollment",
            filters={"student": ["in", list(learners)], "start_date": ["<=", day]},
            fields=["name", "campus", "school_class", "end_date"],
            order_by="name",
        )
        if learners
        else []
    )
    enrollments = [r for r in enrollments if not r.end_date or getdate(r.end_date) >= getdate(day)]
    assignments = frappe.get_all(
        "Daymark Teaching Assignment",
        filters={"teacher": user, "start_date": ["<=", day]},
        fields=["name", "school_class", "end_date"],
        order_by="name",
    )
    assignments = [r for r in assignments if not r.end_date or getdate(r.end_date) >= getdate(day)]
    substitutions = frappe.get_all(
        "Daymark Lesson",
        filters={"substitute": user, "school_date": day},
        fields=["name", "school_class"],
        order_by="name",
    )
    return hashlib.sha256(
        frappe.as_json([day, guardian, student, enrollments, assignments, substitutions]).encode()
    ).hexdigest()
