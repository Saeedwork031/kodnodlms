"""Read models for an already-authorized student profile; no cross-campus joins."""

import frappe
from frappe.utils import today

from daymark.assessments.policies import exam_access
from daymark.core.context import authorize_class
from daymark.core.errors import DomainError
from daymark.staff_attendance.policies import month_bounds


def academic(access, student, enrollments, period=None):
    period = period or today()[:7]
    start, end = month_bounds(period)
    classes = []
    for enrollment in enrollments:
        try:
            authorize_class(access, enrollment.school_class, today())
            classes.append(enrollment.school_class)
        except DomainError as error:
            if error.code not in {"FORBIDDEN", "NOT_FOUND"}:
                raise
    classes = sorted(set(classes)) or [""]
    attendance = frappe.db.sql(
        """SELECT r.school_date, e.attendance, r.school_class
        FROM `tabDaymark Register` r JOIN `tabDaymark Register Entry` e ON e.parent=r.name
        WHERE r.campus=%(campus)s AND e.student=%(student)s AND r.school_class IN %(classes)s
        AND r.school_date BETWEEN %(start)s AND %(end)s AND r.state='Submitted' AND r.register_kind='Daily'
        ORDER BY r.school_date DESC""",
        {
            "campus": access.campus,
            "student": student,
            "classes": tuple(classes),
            "start": start,
            "end": end,
        },
        as_dict=True,
    )
    subjects = frappe.get_all(
        "Daymark Lesson",
        filters={"campus": access.campus, "school_class": ["in", classes]},
        pluck="course",
        distinct=True,
    )
    courses = frappe.get_all(
        "Course",
        filters={"name": ["in", subjects or [""]], "custom_daymark_campus": access.campus},
        fields=["name", "course_name"],
        order_by="course_name",
    )
    results, seen = [], set()
    if access.roles & {"Owner", "Principal", "Coordinator", "Teacher"}:
        for row in frappe.get_all(
            "Daymark Report Card",
            filters={"campus": access.campus, "student": student},
            fields=["name", "exam", "release_version", "snapshot"],
            order_by="release_version desc, creation desc",
            limit=500,
        ):
            if row.exam in seen:
                continue
            seen.add(row.exam)
            try:
                _, exam = exam_access(access.campus, row.exam)
            except DomainError as error:
                if error.code in {"FORBIDDEN", "NOT_FOUND"}:
                    continue
                raise
            if exam.school_class not in classes:
                continue
            snapshot = frappe.parse_json(row.snapshot)
            passing = frappe.parse_json(
                frappe.db.get_value("Daymark Grade Policy", exam.policy, "promotion_grades") or "[]"
            )
            results.append(
                {
                    "name": row.name,
                    "exam_id": row.exam,
                    "exam": snapshot["exam"],
                    "exam_date": snapshot["exam_date"],
                    "grade": snapshot["grade"],
                    "total_score": snapshot["total_score"],
                    "maximum_score": snapshot["maximum_score"],
                    "version": row.release_version,
                    "promotion_eligible": bool(
                        passing and snapshot["grade"] in passing and exam.state == "Released"
                    ),
                    "school_class": exam.school_class,
                }
            )
    return {
        "attendance_period": period,
        "attendance": attendance,
        "subjects": courses,
        "results": results,
    }
