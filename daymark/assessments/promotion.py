import frappe
from frappe.utils import getdate

from daymark.assessments.policies import exam_access
from daymark.core.errors import require


def approved_result(campus, student, school_class, exam_name, effective_date):
    require(
        exam_name,
        "Choose the released promotion assessment with an approved passing-grade rule.",
        "NOT_CONFIGURED",
        409,
    )
    _, exam = exam_access(campus, exam_name)
    frappe.db.sql("SELECT name FROM `tabDaymark Exam` WHERE name=%s FOR UPDATE", exam.name)
    exam.reload()
    require(
        exam.school_class == school_class
        and exam.state == "Released"
        and getdate(exam.exam_date) < effective_date,
        "Promotion requires the current class's released assessment before the effective date.",
        "CONFLICT",
        409,
    )
    passing = frappe.parse_json(
        frappe.db.get_value("Daymark Grade Policy", exam.policy, "promotion_grades") or "[]"
    )
    require(
        passing,
        "Promotion passing grades are unconfigured for this assessment policy.",
        "NOT_CONFIGURED",
        409,
    )
    name = frappe.db.get_value(
        "Daymark Report Card",
        {
            "campus": campus,
            "student": student,
            "exam": exam.name,
            "release_version": exam.release_version,
        },
        "name",
    )
    require(name, "This student has no current released report card.", "CONFLICT", 409)
    result = frappe.get_doc("Daymark Report Card", name)
    require(
        frappe.parse_json(result.snapshot)["grade"] in passing,
        "The released grade does not meet the approved promotion rule.",
        "CONFLICT",
        409,
    )
    return name
