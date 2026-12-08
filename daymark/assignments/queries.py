import frappe

from daymark.assignments.policies import homework_access
from daymark.core.context import authorize
from daymark.core.errors import DomainError


def detail(campus, name):
    access, link, homework, student = homework_access(campus, name)
    filters = {"homework": homework.name}
    if student:
        filters["member"] = access.user
    submissions = frappe.get_all(
        "Daymark Submission",
        filters=filters,
        fields=["name", "student", "revision", "version", "state", "score", "max_score", "late"],
        order_by="modified desc",
        limit=200,
    )
    for row in submissions:
        row["student_name"] = frappe.db.get_value("Student", row.student, "student_name")
        row["versions"] = frappe.get_all(
            "Daymark Submission Version",
            filters={"submission": row.name},
            fields=["version", "answer", "attachment", "submitted_at", "late"],
            order_by="version desc",
        )
        row["feedback"] = frappe.get_all(
            "Daymark Feedback",
            filters={"submission": row.name},
            fields=["version", "revision", "marks", "score", "max_score", "feedback", "graded_at"],
            order_by="revision desc",
        )
    return {
        "name": homework.name,
        "course_link": link.name,
        "title": homework.title,
        "instructions": homework.instructions,
        "attachment": homework.attachment,
        "due_at": homework.due_at,
        "late_policy": homework.late_policy,
        "max_versions": homework.max_versions,
        "rubric": frappe.parse_json(homework.rubric),
        "pass_percent": homework.pass_percent,
        "revision": homework.revision,
        "state": homework.state,
        "can_grade": not bool(student),
        "can_submit": bool(student),
        "submissions": submissions,
    }


def workspace(campus):
    access = authorize(campus, "learning")
    rows = []
    for row in frappe.get_all(
        "Daymark Homework",
        filters={"campus": campus},
        fields=["name", "title", "course_link", "due_at", "state"],
        order_by="due_at desc",
        limit=300,
    ):
        try:
            _, _, _, student = homework_access(campus, row.name)
        except DomainError as error:
            if error.code in {"FORBIDDEN", "NOT_FOUND"}:
                continue
            raise
        row["submission"] = (
            frappe.db.get_value(
                "Daymark Submission",
                {"homework": row.name, "member": access.user},
                ["state", "version", "late"],
                as_dict=True,
            )
            if student
            else None
        )
        row["submission_count"] = (
            frappe.db.count("Daymark Submission", {"homework": row.name}) if not student else None
        )
        rows.append(row)
    return {"homework": rows, "can_create": access.manager or "Teacher" in access.roles}
