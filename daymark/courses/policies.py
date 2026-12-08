import frappe
from frappe.utils import getdate, today

from daymark.core.context import authorize, authorize_class
from daymark.core.errors import require


def student_identity(access):
    require("Student" in access.roles, "A verified student account is required.", "FORBIDDEN", 403)
    name = frappe.db.get_value(
        "Daymark Student User",
        {"campus": access.campus, "user": access.user, "active": 1},
        "student",
    )
    require(name, "Your student record has not been verified.", "FORBIDDEN", 403)
    return name


def eligible_student(campus, school_class, student):
    rows = frappe.get_all(
        "Daymark Enrollment",
        filters={
            "campus": campus,
            "school_class": school_class,
            "student": student,
            "start_date": ["<=", today()],
        },
        fields=["end_date"],
    )
    return any(not r.end_date or getdate(r.end_date) >= getdate(today()) for r in rows)


def course_access(campus, name, *, write=False):
    access = authorize(campus, "learning")
    require(
        frappe.db.exists("Daymark Course Link", {"name": name, "campus": campus}),
        "This course is unavailable.",
        "NOT_FOUND",
        404,
    )
    link = frappe.get_doc("Daymark Course Link", name)
    if access.manager or "Teacher" in access.roles:
        authorize_class(access, link.school_class, today())
        require(
            access.manager or link.teacher == access.user,
            "This course is unavailable.",
            "FORBIDDEN",
            403,
        )
        return access, link, None
    require(not write, "You cannot edit this course.", "FORBIDDEN", 403)
    student = student_identity(access)
    require(
        eligible_student(campus, link.school_class, student),
        "This course is unavailable.",
        "FORBIDDEN",
        403,
    )
    require(
        frappe.db.get_value("LMS Course", link.course, "published"),
        "This course is not published.",
        "FORBIDDEN",
        403,
    )
    require(
        frappe.db.exists(
            "Daymark Course Enrollment",
            {"course_link": link.name, "student": student, "member": access.user, "active": 1},
        ),
        "Your enrollment is awaiting synchronization.",
        "FORBIDDEN",
        403,
    )
    return access, link, student
