import frappe
from frappe.utils import escape_html, get_datetime, now_datetime

from daymark.assignments.files import payload_digest, sanitize_image
from daymark.assignments.policies import homework_access
from daymark.core.commands import audit, enqueue, execute
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.courses.policies import course_access


def create(data):
    access, link, _ = course_access(data.campus, data.course_link, write=True)

    def action():
        require(data.due_at > now_datetime(), "Choose a future due date in the campus time zone.")
        require(
            frappe.db.exists("Course Lesson", {"name": data.lesson, "course": link.course}),
            "Choose a lesson from this course.",
        )
        image = sanitize_image(data.image_base64) if data.image_base64 else None
        native = frappe.get_doc(
            {
                "doctype": "LMS Assignment",
                "title": data.title,
                "question": "<p>" + escape_html(data.instructions) + "</p>",
                "type": "Text",
                "grade_assignment": 1,
                "show_answer": 0,
                "course": link.course,
                "custom_daymark_campus": access.campus,
                "authors": [{"author": access.user}],
            }
        ).insert(ignore_permissions=True)
        doc = insert_owned(
            "Daymark Homework",
            {
                "campus": access.campus,
                "course_link": link.name,
                "lesson": data.lesson,
                "assignment": native.name,
                "title": data.title,
                "instructions": data.instructions,
                "due_at": data.due_at,
                "late_policy": data.late_policy,
                "max_versions": data.max_versions,
                "pass_percent": str(data.pass_percent),
                "rubric": frappe.as_json([r.model_dump() for r in data.rubric]),
                "state": "Draft",
                "revision": 1,
            },
        )
        if image:
            from uuid import uuid4

            from frappe.utils.file_manager import save_file

            attachment = save_file(
                "homework-resource-" + uuid4().hex + ".jpg",
                image,
                doc.doctype,
                doc.name,
                is_private=1,
            )
            doc.attachment = attachment.name
            save_owned(doc)
        audit(access, "homework.created", doc.doctype, doc.name)
        return {"homework": doc.name, "revision": 1}

    return execute(access, "homework.create", data.idempotency_key, payload_digest(data), action)


def publish(data):
    access, link, homework, _ = homework_access(data.campus, data.homework, write=True)

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Homework` WHERE name=%s FOR UPDATE", homework.name
        )
        homework.reload()
        require(
            homework.state == "Draft" and homework.revision == data.expected_revision,
            "Homework changed. Reload before publishing.",
            "CONFLICT",
            409,
        )
        require(
            get_datetime(homework.due_at) > now_datetime(),
            "The due date must still be in the future.",
        )
        frappe.db.sql(
            "SELECT name FROM `tabCourse Lesson` WHERE name=%s FOR UPDATE", homework.lesson
        )
        require(
            not frappe.db.exists(
                "LMS Course Progress", {"lesson": homework.lesson, "status": "Complete"}
            ),
            "This lesson already has completed learners. Create a new lesson version for additional required homework.",
            "CONFLICT",
            409,
        )
        lesson = frappe.get_doc("Course Lesson", homework.lesson)
        content = frappe.parse_json(lesson.content) if lesson.content else {"blocks": []}
        content["blocks"].append(
            {"type": "assignment", "data": {"assignment": homework.assignment}}
        )
        lesson.content = frappe.as_json(content)
        # The creator is an explicit native assessment author; no broad LMS role is granted.
        native = frappe.get_doc("LMS Assignment", homework.assignment)
        if access.user not in [r.author for r in native.authors]:
            native.append("authors", {"author": access.user})
            native.save(ignore_permissions=True)
        lesson.save(ignore_permissions=True)
        homework.state = "Published"
        homework.revision += 1
        homework.published_by = access.user
        save_owned(homework)
        for row in frappe.get_all(
            "Daymark Course Enrollment",
            filters={"course_link": link.name, "active": 1},
            fields=["student", "member"],
        ):
            enqueue(
                access,
                "homework.published",
                f"homework:{homework.name}:{row.member}",
                {
                    "recipients": [row.member],
                    "student": row.student,
                    "title": "New homework: " + homework.title,
                    "body": f"Due {homework.due_at}",
                    "route": "/homework/" + homework.name,
                },
            )
        audit(
            access,
            "homework.published",
            homework.doctype,
            homework.name,
            {"late_policy": homework.late_policy, "max_versions": homework.max_versions},
        )
        return {"homework": homework.name, "revision": homework.revision, "state": homework.state}

    return execute(
        access, "homework.publish", data.idempotency_key, data.model_dump(mode="json"), action
    )
