"""Pinned Learning document adapter; callers must supply a verified Daymark course scope."""

import frappe
from frappe.utils import escape_html


def create_course(access, data):
    return frappe.get_doc(
        {
            "doctype": "LMS Course",
            "title": data.title,
            "short_introduction": data.introduction,
            "description": "<p>" + escape_html(data.description) + "</p>",
            "published": 0,
            "paid_course": 0,
            "disable_self_learning": 1,
            "enforce_lesson_completion": int(data.sequence_required),
            "instructors": [{"instructor": access.user}],
            "custom_daymark_campus": access.campus,
            "card_gradient": "Teal",
            "upcoming": 0,
        }
    ).insert(ignore_permissions=True)


def enroll(link, student, member):
    existing = frappe.db.get_value(
        "LMS Enrollment", {"course": link.course, "member": member}, "name"
    )
    if existing:
        return existing
    doc = frappe.get_doc(
        {
            "doctype": "LMS Enrollment",
            "course": link.course,
            "member": member,
            "member_type": "Student",
            "role": "Member",
            "custom_daymark_campus": link.campus,
        }
    )
    # Learning's internal manager flag is set only after Daymark class/identity authorization.
    # Never accept flags, roles or member IDs from a learner's completion request.
    doc.flags.managed_by_caller = True
    return doc.insert(ignore_permissions=True).name


def complete(lesson, course):
    from lms.lms.doctype.course_lesson.course_lesson import save_progress

    return save_progress(lesson, course)
