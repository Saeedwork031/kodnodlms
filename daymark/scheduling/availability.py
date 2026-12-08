"""Availability shared by substitute suggestions and the locked save path."""

import frappe
from frappe.utils import getdate

from daymark.core.context import authorize, require_roles
from daymark.core.errors import DomainError, require


def require_eligible(campus, teacher, school_class, day):
    from daymark.scheduling.services import validate_teacher

    validate_teacher(campus, teacher)
    require(frappe.db.get_value("User", teacher, "enabled"), "This teacher account is disabled.")
    assignments = frappe.get_all(
        "Daymark Teaching Assignment",
        filters={
            "campus": campus,
            "school_class": school_class,
            "teacher": teacher,
            "start_date": ["<=", day],
        },
        fields=["end_date"],
    )
    require(
        any(not row.end_date or getdate(row.end_date) >= getdate(day) for row in assignments),
        "The substitute must have a teaching assignment for this class and date.",
    )
    employee = frappe.db.get_value(
        "Daymark Employee Profile", {"user": teacher}, ["employee", "exit_date"], as_dict=True
    )
    if not employee:
        return
    joining = frappe.db.get_value("Employee", employee.employee, "date_of_joining")
    require(
        getdate(joining) <= getdate(day)
        and (not employee.exit_date or getdate(employee.exit_date) >= getdate(day)),
        "This teacher is outside their employment dates.",
    )
    # Hourly/half-day leave has no time-of-day interval in the supported policy.
    # Conservatively do not offer that teacher until the leave is withdrawn.
    require(
        not frappe.db.exists(
            "Daymark Leave Request",
            {
                "employee": employee.employee,
                "state": "Validated",
                "from_date": ["<=", day],
                "to_date": [">=", day],
            },
        ),
        "This teacher has validated leave on that date.",
    )
    require(
        not frappe.db.exists(
            "Attendance",
            {
                "employee": employee.employee,
                "attendance_date": day,
                "docstatus": 1,
                "status": ["in", ["Absent", "On Leave"]],
            },
        ),
        "This teacher is recorded absent on that date.",
    )


def substitutes(campus, lesson):
    from daymark.scheduling.services import check_teacher_busy

    access = authorize(campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")
    require(
        frappe.db.exists("Daymark Lesson", {"name": lesson, "campus": campus}),
        "This lesson is unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Lesson", lesson)
    require(
        doc.state in {"Planned", "Substituted"},
        "This lesson is already completed.",
        "CONFLICT",
        409,
    )
    candidates = set(
        frappe.get_all(
            "Daymark Campus Membership",
            filters={"campus": campus, "school_role": "Teacher", "active": 1},
            pluck="user",
        )
    )
    available = []
    for teacher in sorted(candidates - {doc.teacher}):
        try:
            require_eligible(campus, teacher, doc.school_class, doc.school_date)
            check_teacher_busy(teacher, doc.school_date, doc.starts_at, doc.ends_at, doc.name)
        except DomainError:
            continue
        available.append(
            {"name": teacher, "full_name": frappe.db.get_value("User", teacher, "full_name")}
        )
    return {
        "teachers": available,
        "revision": doc.revision,
        "definition": "Active teachers assigned to this class, free of lesson/exam conflicts and validated leave. Availability is checked again when saved.",
    }
