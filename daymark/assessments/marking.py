from decimal import Decimal

import frappe
from frappe.utils import getdate, now_datetime, today

from daymark.assessments.policies import exam_access
from daymark.core.commands import audit, enqueue, execute, stable_id
from daymark.core.context import require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.integrations.education.assessments import post_result
from daymark.students.services import class_roster


def lock(exam, revision):
    frappe.db.sql("SELECT name FROM `tabDaymark Exam` WHERE name=%s FOR UPDATE", exam.name)
    exam.reload()
    require(exam.revision == revision, "Exam changed. Reload before saving.", "CONFLICT", 409)


def register_for(exam):
    name = stable_id(exam.campus, exam.school_class, str(exam.exam_date), "Exam", exam.name)
    require(
        frappe.db.exists("Daymark Register", {"name": name, "state": "Submitted"}),
        "Submit exam attendance before requesting review.",
        "NOT_CONFIGURED",
        409,
    )
    return frappe.get_doc("Daymark Register", name)


def save_marks(data):
    access, exam = exam_access(data.campus, data.exam)

    def action():
        lock(exam, data.expected_revision)
        require(
            exam.state == "Marking",
            "Return the exam to marking before changing marks.",
            "CONFLICT",
            409,
        )
        require(
            getdate(exam.exam_date) <= getdate(today()),
            "Marks cannot be recorded before the exam date.",
        )
        roster = {r["student"] for r in class_roster(access, exam.school_class, exam.exam_date)}
        require(
            len({r.student for r in data.rows}) == len(data.rows)
            and all(r.student in roster for r in data.rows),
            "Marks must reference distinct students on this exam’s roster.",
        )
        criteria = frappe.parse_json(exam.criteria)
        for row in data.rows:
            require(
                len(row.marks) == len(criteria)
                and all(
                    m.is_finite() and 0 <= m <= c["maximum"] and m == money(m)
                    for m, c in zip(row.marks, criteria, strict=True)
                ),
                "Provide valid marks for every criterion.",
            )
            values = {
                "campus": access.campus,
                "exam": exam.name,
                "student": row.student,
                "marks": frappe.as_json([str(m) for m in row.marks]),
                "comment": row.comment,
                "marked_by": access.user,
            }
            name = frappe.db.get_value(
                "Daymark Exam Mark", {"exam": exam.name, "student": row.student}, "name"
            )
            if name:
                doc = frappe.get_doc("Daymark Exam Mark", name)
                provenance = frappe.parse_json(doc.provenance or "{}")
                previous = frappe.parse_json(doc.marks)
                for index, mark in enumerate(row.marks):
                    prior = provenance.get(str(index), {})
                    if prior.get("import") and (
                        previous[index] is None or Decimal(previous[index]) != mark
                    ):
                        require(
                            len(data.override_reason.strip()) >= 5,
                            "Explain why a mapped learning score is being overridden.",
                        )
                        provenance[str(index)] = {
                            "manual_override": data.override_reason,
                            "previous_import": prior["import"],
                            "actor": access.user,
                        }
                        audit(
                            access,
                            "exam.score_overridden",
                            doc.doctype,
                            doc.name,
                            {
                                "criterion_index": index,
                                "reason": data.override_reason,
                                "before": previous[index],
                                "after": str(mark),
                                "source": prior["import"],
                            },
                        )
                values["provenance"] = frappe.as_json(provenance)
                doc.update(values)
                save_owned(doc)
            else:
                insert_owned("Daymark Exam Mark", values)
        exam.marked_by = access.user
        exam.revision += 1
        save_owned(exam)
        audit(
            access,
            "exam.marks_saved",
            exam.doctype,
            exam.name,
            {"students": len(data.rows), "revision": exam.revision},
        )
        return {"revision": exam.revision}

    return execute(access, "exam.marks", data.idempotency_key, data.model_dump(mode="json"), action)


def check_complete(access, exam):
    roster = class_roster(access, exam.school_class, exam.exam_date)
    register = register_for(exam)
    attendance = {r.student: r.attendance for r in register.entries}
    rows = frappe.get_all(
        "Daymark Exam Mark",
        filters={"exam": exam.name},
        fields=["student", "marks", "comment", "marked_by", "provenance"],
    )
    marks = {r.student: r for r in rows}
    ids = {r["student"] for r in roster}
    require(
        set(marks) == ids and set(attendance) == ids,
        "Record all exam marks and reconcile the exact exam attendance roster.",
        "CONFLICT",
        409,
    )
    handling = frappe.db.get_value("Daymark Grade Policy", exam.policy, "absent_handling")
    require(
        handling in {"Zero", "Defer"},
        "The principal must configure treatment of absent students.",
        "NOT_CONFIGURED",
        409,
    )
    for student, row in marks.items():
        from daymark.assessments.mapping import validate_provenance

        values = frappe.parse_json(row.marks)
        criteria = frappe.parse_json(exam.criteria)
        require(
            len(values) == len(criteria)
            and all(
                value is not None
                and Decimal(value).is_finite()
                and 0 <= Decimal(value) <= criterion["maximum"]
                for value, criterion in zip(values, criteria, strict=True)
            ),
            "Complete every criterion before requesting review.",
            "CONFLICT",
            409,
        )
        validate_provenance(row)
        if attendance[student].startswith("Absent"):
            require(
                handling == "Zero",
                "This policy defers absent students. Resolve the absence through the approved make-up process before release.",
                "CONFLICT",
                409,
            )
            require(
                sum(Decimal(m) for m in frappe.parse_json(row.marks)) == 0,
                "An absent student must have zero marks; record an approved make-up exam separately.",
            )
    return roster, register, marks, attendance


def review(data):
    access, exam = exam_access(data.campus, data.exam)

    def action():
        lock(exam, data.expected_revision)
        if data.action == "Request review":
            require(
                exam.state == "Marking",
                "Only marking-stage exams can be reviewed.",
                "CONFLICT",
                409,
            )
            _, register, _, _ = check_complete(access, exam)
            exam.state = "Review"
            exam.attendance_revision = register.revision
        elif data.action in {"Return", "Reopen"}:
            require_roles(access, "Owner", "Principal")
            require(
                exam.state == ("Released" if data.action == "Reopen" else "Review"),
                "This exam is not in the expected state.",
                "CONFLICT",
                409,
            )
            require(
                len(data.reason.strip()) >= 5,
                "Explain the correction or return for the audit history.",
            )
            exam.state = "Marking"
            exam.review_reason = data.reason
        else:
            require_roles(access, "Owner", "Principal")
            require(
                exam.state == "Review",
                "Request independent review before release.",
                "CONFLICT",
                409,
            )
            require(
                exam.marked_by != access.user,
                "A different authorized principal or owner must release these marks.",
                "FORBIDDEN",
                403,
            )
            roster, register, marks, attendance = check_complete(access, exam)
            require(
                register.revision == exam.attendance_revision,
                "Exam attendance changed. Return marks for review.",
                "CONFLICT",
                409,
            )
            require(
                all(row.marked_by != access.user for row in marks.values()),
                "The reviewer cannot release marks they prepared.",
                "FORBIDDEN",
                403,
            )
            version = exam.release_version + 1
            for student in roster:
                row = marks[student["student"]]
                values = [Decimal(m) for m in frappe.parse_json(row.marks)]
                old = (
                    frappe.db.get_value(
                        "Daymark Report Card",
                        {
                            "exam": exam.name,
                            "student": row.student,
                            "release_version": exam.release_version,
                        },
                        "assessment_result",
                    )
                    if exam.release_version
                    else None
                )
                result = post_result(access, exam, row.student, values, row.comment, old)
                snapshot = {
                    "exam": exam.title,
                    "exam_date": str(exam.exam_date),
                    "student_name": student["student_name"],
                    "class_name": frappe.db.get_value(
                        "Daymark Class", exam.school_class, "class_name"
                    ),
                    "subject": frappe.db.get_value("Course", result.course, "course_name"),
                    "attendance": attendance[row.student],
                    "total_score": str(money(result.total_score)),
                    "maximum_score": str(money(result.maximum_score)),
                    "grade": result.grade,
                    "comment": row.comment,
                    "mark_sources": frappe.parse_json(row.provenance or "{}"),
                    "criteria": [
                        {**c, "score": str(mark)}
                        for c, mark in zip(frappe.parse_json(exam.criteria), values, strict=True)
                    ],
                }
                card = insert_owned(
                    "Daymark Report Card",
                    {
                        "campus": access.campus,
                        "exam": exam.name,
                        "student": row.student,
                        "release_version": version,
                        "assessment_result": result.name,
                        "snapshot": frappe.as_json(snapshot),
                        "released_by": access.user,
                        "released_at": now_datetime(),
                    },
                )
                recipients = frappe.get_all(
                    "Daymark Student User",
                    filters={"campus": access.campus, "student": row.student, "active": 1},
                    pluck="user",
                ) + frappe.get_all(
                    "Daymark Guardian Link",
                    filters={"campus": access.campus, "student": row.student, "verified": 1},
                    pluck="guardian_user",
                )
                enqueue(
                    access,
                    "results.released",
                    f"report:{card.name}",
                    {
                        "student": row.student,
                        "recipients": list(set(recipients)),
                        "title": "A school result is ready",
                        "body": exam.title,
                        "route": "/portal",
                    },
                )
            exam.state = "Released"
            exam.release_version = version
            exam.released_by = access.user
        exam.revision += 1
        save_owned(exam)
        audit(
            access,
            "exam." + data.action.lower().replace(" ", "_"),
            exam.doctype,
            exam.name,
            {
                "revision": exam.revision,
                "reason": data.reason,
                "release_version": exam.release_version,
            },
        )
        return {
            "state": exam.state,
            "revision": exam.revision,
            "release_version": exam.release_version,
        }

    return execute(
        access, "exam.review", data.idempotency_key, data.model_dump(mode="json"), action
    )
