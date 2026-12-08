from decimal import Decimal

import frappe
from frappe.utils import escape_html, get_datetime, now_datetime

from daymark.assignments.files import attach_image, sanitize_image
from daymark.assignments.policies import homework_access
from daymark.core.commands import audit, enqueue, execute
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.integrations.learning.assignments import submission_scope


def submit(data):
    access, link, homework, student = homework_access(data.campus, data.homework)
    require(student, "Only an enrolled student can submit homework.", "FORBIDDEN", 403)

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Homework` WHERE name=%s FOR UPDATE", homework.name
        )
        at = now_datetime()
        late = at > get_datetime(homework.due_at)
        require(
            not late or homework.late_policy == "Allow",
            "The submission deadline has passed.",
            "CLOSED",
            409,
        )
        require(data.answer.strip() or data.image_base64, "Write your response or attach an image.")
        name = frappe.db.get_value(
            "Daymark Submission", {"homework": homework.name, "student": student}, "name"
        )
        doc = frappe.get_doc("Daymark Submission", name) if name else None
        require(
            (doc.revision if doc else 0) == data.expected_revision,
            "Submission changed. Reload before sending another version.",
            "CONFLICT",
            409,
        )
        version = (doc.version if doc else 0) + 1
        require(
            version <= homework.max_versions,
            "The approved submission limit has been reached.",
            "CONFLICT",
            409,
        )
        require(
            not frappe.db.exists(
                "LMS Course Progress",
                {"lesson": homework.lesson, "member": access.user, "status": "Complete"},
            ),
            "Completed work is preserved. Ask your teacher for a new assignment.",
            "CONFLICT",
            409,
        )
        image = sanitize_image(data.image_base64) if data.image_base64 else None
        values = {
            "assignment": homework.assignment,
            "member": access.user,
            "course": link.course,
            "lesson": homework.lesson,
            "custom_daymark_campus": access.campus,
            "answer": "<p>" + escape_html(data.answer) + "</p>",
            "status": "Not Graded",
            "comments": None,
            "evaluator": None,
            "type": "Text",
            "assignment_attachment": None,
        }
        native = (
            frappe.get_doc("LMS Assignment Submission", doc.native_submission)
            if doc
            else frappe.get_doc({"doctype": "LMS Assignment Submission"})
        )
        native.update(values)
        with submission_scope(homework, access.user, "submit"):
            native.save(ignore_permissions=True)
            file = attach_image(image, native.name) if image else None
            if file:
                native.assignment_attachment = file.file_url
                native.save(ignore_permissions=True)
        values = {
            "campus": access.campus,
            "homework": homework.name,
            "student": student,
            "member": access.user,
            "native_submission": native.name,
            "revision": (doc.revision if doc else 0) + 1,
            "version": version,
            "state": "Submitted",
            "score": None,
            "max_score": None,
            "late": int(late),
        }
        if doc:
            doc.update(values)
            save_owned(doc)
        else:
            doc = insert_owned("Daymark Submission", values)
        insert_owned(
            "Daymark Submission Version",
            {
                "campus": access.campus,
                "submission": doc.name,
                "version": version,
                "answer": data.answer,
                "attachment": file.name if file else None,
                "submitted_at": at,
                "submitted_by": access.user,
                "late": int(late),
            },
        )
        audit(
            access, "homework.submitted", doc.doctype, doc.name, {"version": version, "late": late}
        )
        return {"submission": doc.name, "revision": doc.revision, "version": version, "late": late}

    # Store only an image digest in command metadata, never the uploaded payload.
    import hashlib

    payload = data.model_dump(mode="json")
    if payload.get("image_base64"):
        payload["image_base64"] = hashlib.sha256(payload["image_base64"].encode()).hexdigest()
    return execute(access, "homework.submit", data.idempotency_key, payload, action)


def grade(data):
    access, _, homework, _ = homework_access(data.campus, data.homework, write=True)

    def action():
        require(
            frappe.db.exists(
                "Daymark Submission",
                {"name": data.submission, "homework": homework.name, "campus": access.campus},
            ),
            "This submission is unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Submission` WHERE name=%s FOR UPDATE", data.submission
        )
        doc = frappe.get_doc("Daymark Submission", data.submission)
        require(
            doc.revision == data.expected_revision,
            "The student submitted new work or feedback changed. Reload first.",
            "CONFLICT",
            409,
        )
        rubric = frappe.parse_json(homework.rubric)
        require(len(data.marks) == len(rubric), "Grade every rubric criterion.")
        require(
            all(
                mark.is_finite() and 0 <= mark <= row["max_points"] and mark == money(mark)
                for mark, row in zip(data.marks, rubric, strict=True)
            ),
            "Marks must be within each criterion, with up to two decimal places.",
        )
        total = sum(data.marks, Decimal(0))
        maximum = sum(r["max_points"] for r in rubric)
        native = frappe.get_doc("LMS Assignment Submission", doc.native_submission)
        native.status = (
            "Pass" if total * 100 / maximum >= Decimal(str(homework.pass_percent)) else "Fail"
        )
        native.comments = "<p>" + escape_html(data.feedback) + "</p>"
        native.evaluator = access.user
        with submission_scope(homework, doc.member, "grade"):
            native.save(ignore_permissions=True)
        doc.revision += 1
        doc.state = "Graded"
        doc.score = float(total)
        doc.max_score = maximum
        save_owned(doc)
        insert_owned(
            "Daymark Feedback",
            {
                "campus": access.campus,
                "submission": doc.name,
                "version": doc.version,
                "revision": doc.revision,
                "marks": frappe.as_json([str(m) for m in data.marks]),
                "score": float(total),
                "max_score": maximum,
                "feedback": data.feedback,
                "graded_by": access.user,
                "graded_at": now_datetime(),
            },
        )
        audit(
            access,
            "homework.graded",
            doc.doctype,
            doc.name,
            {"version": doc.version, "revision": doc.revision, "score": str(total)},
        )
        enqueue(
            access,
            "homework.feedback",
            f"feedback:{doc.name}:{doc.revision}",
            {
                "recipients": [doc.member],
                "student": doc.student,
                "title": "Your homework feedback is ready",
                "body": homework.title,
                "route": "/homework/" + homework.name,
            },
        )
        return {
            "revision": doc.revision,
            "score": str(total),
            "max_score": maximum,
            "status": native.status,
        }

    return execute(
        access, "homework.grade", data.idempotency_key, data.model_dump(mode="json"), action
    )
