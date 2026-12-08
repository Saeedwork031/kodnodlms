"""Education owns official plans, submitted results, grading and amendments."""

import frappe

from daymark.core.errors import require


class DaymarkAssessmentResultMixin:
    def validate_duplicate(self):
        if not self.custom_daymark_campus:
            return super().validate_duplicate()
        # Native get_list uses Desk role permissions; Daymark's adapter has already scoped the write.
        existing = frappe.db.exists(
            "Assessment Result",
            {
                "name": ["!=", self.name],
                "student": self.student,
                "assessment_plan": self.assessment_plan,
                "docstatus": ["!=", 2],
            },
        )
        require(
            not existing,
            "An active official result already exists for this student and exam.",
            "CONFLICT",
            409,
        )


def post_result(access, exam, student, marks, comment, previous=None):
    plan = frappe.get_doc("Assessment Plan", exam.assessment_plan)
    if previous:
        old = frappe.get_doc("Assessment Result", previous)
        require(
            old.custom_daymark_campus == access.campus
            and old.student == student
            and old.assessment_plan == plan.name,
            "The prior result does not match this exam.",
        )
        old.flags.ignore_permissions = True
        old.cancel()
    # Education's request cache is not keyed by grading scale. Clear it before each result.
    if hasattr(frappe.local, "grading_scale"):
        del frappe.local.grading_scale
    result = frappe.get_doc(
        {
            "doctype": "Assessment Result",
            "assessment_plan": plan.name,
            "student": student,
            "student_group": plan.student_group,
            "program": plan.program,
            "course": plan.course,
            "academic_year": plan.academic_year,
            "assessment_group": plan.assessment_group,
            "grading_scale": plan.grading_scale,
            "maximum_score": plan.maximum_assessment_score,
            "comment": comment,
            "custom_daymark_campus": access.campus,
            "amended_from": previous,
            "details": [
                {
                    "assessment_criteria": row.assessment_criteria,
                    "maximum_score": row.maximum_score,
                    "score": float(mark),
                }
                for row, mark in zip(plan.assessment_criteria, marks, strict=True)
            ],
        }
    )
    result.flags.ignore_permissions = True
    result.insert()
    result.submit()
    return result
