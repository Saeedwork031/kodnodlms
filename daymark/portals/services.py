from datetime import timedelta

import frappe
from frappe.utils import getdate, today

from daymark.core.context import authorize
from daymark.core.errors import require
from daymark.core.money import money


def linked_students(access):
    values = set()
    if "Guardian" in access.roles:
        values.update(
            frappe.get_all(
                "Daymark Guardian Link",
                filters={"campus": access.campus, "guardian_user": access.user, "verified": 1},
                pluck="student",
            )
        )
    if "Student" in access.roles:
        values.update(
            frappe.get_all(
                "Daymark Student User",
                filters={"campus": access.campus, "user": access.user, "active": 1},
                pluck="student",
            )
        )
    require(
        access.roles & {"Guardian", "Student"},
        "Use your staff workspace for school administration.",
        "FORBIDDEN",
        403,
    )
    enrollments = frappe.get_all(
        "Daymark Enrollment",
        filters={
            "campus": access.campus,
            "student": ["in", list(values) or [""]],
            "start_date": ["<=", today()],
        },
        fields=["student", "school_class", "end_date"],
    )
    return {
        r.student: r.school_class
        for r in enrollments
        if not r.end_date or getdate(r.end_date) >= getdate(today())
    }


def children(campus):
    access = authorize(campus)
    linked = linked_students(access)
    result = []
    for student, school_class in linked.items():
        result.append(
            {
                "name": student,
                "student_name": frappe.db.get_value("Student", student, "student_name"),
                "class_name": frappe.db.get_value("Daymark Class", school_class, "class_name"),
            }
        )
    return result


def dashboard(campus, student):
    access = authorize(campus)
    linked = linked_students(access)
    require(student in linked, "This student is unavailable.", "NOT_FOUND", 404)
    school_class = linked[student]
    # Authorize the child before consulting any personal or financial source rows.
    invoices = frappe.get_all(
        "Sales Invoice",
        filters={
            "custom_daymark_campus": campus,
            "custom_daymark_student": student,
            "docstatus": 1,
        },
        fields=["name", "posting_date", "due_date", "grand_total", "outstanding_amount", "status"],
        order_by="posting_date desc",
        limit=100,
    )
    receipts = frappe.get_all(
        "Payment Entry",
        filters={
            "custom_daymark_campus": campus,
            "custom_daymark_student": student,
            "docstatus": 1,
        },
        fields=["name", "posting_date", "paid_amount", "unallocated_amount"],
        order_by="posting_date desc",
        limit=100,
    )
    balances = frappe.get_all(
        "Sales Invoice",
        filters={
            "custom_daymark_campus": campus,
            "custom_daymark_student": student,
            "docstatus": 1,
        },
        pluck="outstanding_amount",
    )
    start = getdate(today()).replace(day=1)
    registers = frappe.get_all(
        "Daymark Register",
        filters={
            "campus": campus,
            "school_date": ["between", [start, today()]],
            "register_kind": "Daily",
            "state": "Submitted",
        },
        fields=["name", "school_date"],
    )
    attendance = []
    for register in registers:
        value = frappe.db.get_value(
            "Daymark Register Entry", {"parent": register.name, "student": student}, "attendance"
        )
        if value:
            attendance.append({"school_date": str(register.school_date), "attendance": value})
    courses = []
    for mapping in frappe.get_all(
        "Daymark Course Enrollment",
        filters={"campus": campus, "student": student, "active": 1},
        fields=["course_link", "enrollment"],
    ):
        link = frappe.get_doc("Daymark Course Link", mapping.course_link)
        if link.school_class != school_class or not frappe.db.get_value(
            "LMS Course", link.course, "published"
        ):
            continue
        courses.append(
            {
                "name": link.name,
                "title": frappe.db.get_value("LMS Course", link.course, "title"),
                "progress": frappe.db.get_value("LMS Enrollment", mapping.enrollment, "progress"),
            }
        )
    homework = frappe.get_all(
        "Daymark Homework",
        filters={
            "campus": campus,
            "course_link": ["in", [c["name"] for c in courses] or [""]],
            "state": "Published",
        },
        fields=["name", "title", "due_at"],
        order_by="due_at desc",
        limit=100,
    )
    for task in homework:
        task["submission"] = frappe.db.get_value(
            "Daymark Submission",
            {"homework": task.name, "student": student},
            ["state", "score", "max_score", "late"],
            as_dict=True,
        )
    lessons = frappe.get_all(
        "Daymark Lesson",
        filters={
            "campus": campus,
            "school_class": school_class,
            "school_date": ["between", [today(), getdate(today()) + timedelta(days=7)]],
        },
        fields=["school_date", "starts_at", "ends_at", "course", "room", "state"],
        order_by="school_date asc, starts_at asc",
        limit=100,
    )
    for lesson in lessons:
        lesson["starts_at"] = str(lesson.starts_at)
        lesson["ends_at"] = str(lesson.ends_at)
    from daymark.assessments.queries import released
    from daymark.transport.student_portal import schedule

    return {
        "student_name": frappe.db.get_value("Student", student, "student_name"),
        "transport": schedule(access, student),
        "class_name": frappe.db.get_value("Daymark Class", school_class, "class_name"),
        "outstanding": str(sum((money(x) for x in balances), money(0))),
        "invoices": invoices,
        "receipts": receipts,
        "attendance": attendance,
        "attendance_period": str(start)[:7],
        "courses": courses,
        "timetable": lessons,
        "can_learn": "Student" in access.roles
        and frappe.db.exists(
            "Daymark Student User",
            {"campus": campus, "student": student, "user": access.user, "active": 1},
        )
        is not None,
        "results_enabled": bool(frappe.db.exists("Daymark Grade Policy", {"campus": campus})),
        "results": released(campus, student),
        "assignments_enabled": True,
        "homework": homework,
    }
