import frappe

from daymark.assessments.policies import exam_access
from daymark.core.context import authorize
from daymark.core.errors import DomainError, require
from daymark.students.services import class_roster


def workspace(campus):
    access = authorize(campus, "attendance")
    rows = []
    for row in frappe.get_all(
        "Daymark Exam",
        filters={"campus": campus},
        fields=["name", "title", "exam_date", "state", "school_class", "release_version"],
        order_by="exam_date desc",
        limit=200,
    ):
        try:
            exam_access(campus, row.name)
        except DomainError as error:
            if error.code in {"FORBIDDEN", "NOT_FOUND"}:
                continue
            raise
        rows.append(row)
    return {
        "exams": rows,
        "policies": frappe.get_all(
            "Daymark Grade Policy",
            filters={"campus": campus},
            fields=["name", "title", "effective_from", "effective_to"],
        ),
        "can_manage": access.manager,
        "can_approve_policy": bool(access.roles & {"Owner", "Principal"}),
    }


def detail(campus, exam):
    from daymark.assessments.mapping import options

    access, doc = exam_access(campus, exam)
    marks = {
        r.student: r
        for r in frappe.get_all(
            "Daymark Exam Mark",
            filters={"exam": doc.name},
            fields=["student", "marks", "comment", "provenance"],
        )
    }
    roster = class_roster(access, doc.school_class, doc.exam_date)
    criteria = frappe.parse_json(doc.criteria)
    for row in roster:
        saved = marks.get(row["student"])
        row.update(
            marks=frappe.parse_json(saved.marks) if saved else [None] * len(criteria),
            comment=saved.comment if saved else "",
            provenance=frappe.parse_json(saved.provenance or "{}") if saved else {},
        )
    return {
        "name": doc.name,
        "title": doc.title,
        "exam_date": doc.exam_date,
        "school_class": doc.school_class,
        "state": doc.state,
        "revision": doc.revision,
        "release_version": doc.release_version,
        "criteria": criteria,
        "absent_handling": frappe.db.get_value(
            "Daymark Grade Policy", doc.policy, "absent_handling"
        ),
        "roster": roster,
        "review_reason": doc.review_reason,
        "can_release": bool(access.roles & {"Owner", "Principal"}) and doc.marked_by != access.user,
        "can_manage": bool(access.roles & {"Owner", "Principal"}),
        **options(doc),
    }


def released(campus, student):
    access = authorize(campus)
    if access.roles & {"Student", "Guardian"}:
        from daymark.portals.services import linked_students

        require(
            student in linked_students(access), "This student is unavailable.", "NOT_FOUND", 404
        )
    else:
        require(
            bool(access.roles & {"Owner", "Principal", "Coordinator", "Teacher"}),
            "Your role cannot view results.",
            "FORBIDDEN",
            403,
        )
    records = frappe.get_all(
        "Daymark Report Card",
        filters={"campus": campus, "student": student},
        fields=["name", "exam", "release_version", "snapshot", "released_at"],
        order_by="release_version desc, creation desc",
        limit=500,
    )
    result = []
    seen = set()
    for row in records:
        if row.exam in seen:
            continue
        seen.add(row.exam)
        if not access.roles & {"Student", "Guardian"}:
            exam_access(campus, row.exam)
        result.append(
            {
                "name": row.name,
                "version": row.release_version,
                "released_at": row.released_at,
                **frappe.parse_json(row.snapshot),
            }
        )
    return result
