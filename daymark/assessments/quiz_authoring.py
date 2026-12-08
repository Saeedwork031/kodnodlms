import frappe
from frappe.utils import escape_html, strip_html

from daymark.core.commands import audit, execute
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.courses.policies import course_access


def question(data):
    access, link, _ = course_access(data.campus, data.course_link, write=True)

    def action():
        values = {
            "doctype": "LMS Question",
            "type": "Choices",
            "question": "<p>" + escape_html(data.prompt) + "</p>",
            "marks": data.marks,
            "custom_daymark_campus": access.campus,
            "authors": [{"author": access.user}],
        }
        for index, option in enumerate(data.options, 1):
            values[f"option_{index}"] = option
            values[f"is_correct_{index}"] = int(index in data.correct_options)
        native = frappe.get_doc(values).insert(ignore_permissions=True)
        doc = insert_owned(
            "Daymark Question",
            {
                "campus": access.campus,
                "course_link": link.name,
                "question": native.name,
                "created_by": access.user,
            },
        )
        audit(access, "quiz.question_created", doc.doctype, doc.name)
        return {"question": doc.name}

    return execute(
        access, "quiz.question", data.idempotency_key, data.model_dump(mode="json"), action
    )


def bank(campus, course_link):
    _, link, _ = course_access(campus, course_link, write=True)
    rows = []
    for doc in frappe.get_all(
        "Daymark Question",
        filters={"campus": campus, "course_link": link.name},
        fields=["name", "question"],
        limit=500,
    ):
        native = frappe.get_doc("LMS Question", doc.question)
        rows.append(
            {
                "name": doc.name,
                "prompt": strip_html(native.question),
                "marks": native.marks,
                "options": [
                    native.get(f"option_{i}") for i in range(1, 11) if native.get(f"option_{i}")
                ],
                "correct_options": [i for i in range(1, 11) if native.get(f"is_correct_{i}")],
            }
        )
    return rows


def create(data):
    access, link, _ = course_access(data.campus, data.course_link, write=True)

    def action():
        require(len(set(data.questions)) == len(data.questions), "Choose each question only once.")
        require(
            frappe.db.exists("Course Lesson", {"name": data.lesson, "course": link.course}),
            "Choose a lesson in this course.",
        )
        rows = []
        for name in data.questions:
            native = frappe.db.get_value(
                "Daymark Question",
                {"name": name, "campus": access.campus, "course_link": link.name},
                "question",
            )
            require(native, "This question is unavailable.", "NOT_FOUND", 404)
            rows.append(
                {"question": native, "marks": frappe.db.get_value("LMS Question", native, "marks")}
            )
        quiz = frappe.get_doc(
            {
                "doctype": "LMS Quiz",
                "title": data.title,
                "questions": rows,
                "course": link.course,
                "lesson": data.lesson,
                "show_answers": 0,
                "show_submission_history": 0,
                "passing_percentage": data.passing_percent,
                "max_attempts": data.max_attempts,
                "duration": str(data.duration_seconds // 60),
                "custom_daymark_campus": access.campus,
                "authors": [{"author": access.user}],
            }
        ).insert(ignore_permissions=True)
        doc = insert_owned(
            "Daymark Quiz",
            {
                "campus": access.campus,
                "course_link": link.name,
                "lesson": data.lesson,
                "quiz": quiz.name,
                "title": data.title,
                "duration_seconds": data.duration_seconds,
                "max_attempts": data.max_attempts,
                "state": "Draft",
                "revision": 1,
            },
        )
        audit(access, "quiz.created", doc.doctype, doc.name)
        return {"quiz_link": doc.name, "revision": 1}

    return execute(
        access, "quiz.create", data.idempotency_key, data.model_dump(mode="json"), action
    )


def publish(data):
    from daymark.assessments.quizzes import quiz_access

    access, _, quiz, _ = quiz_access(data.campus, data.quiz_link, write=True)

    def action():
        frappe.db.sql("SELECT name FROM `tabDaymark Quiz` WHERE name=%s FOR UPDATE", quiz.name)
        quiz.reload()
        require(
            quiz.state == "Draft" and quiz.revision == data.expected_revision,
            "Quiz changed. Reload before publishing.",
            "CONFLICT",
            409,
        )
        frappe.db.sql("SELECT name FROM `tabCourse Lesson` WHERE name=%s FOR UPDATE", quiz.lesson)
        require(
            not frappe.db.exists(
                "LMS Course Progress", {"lesson": quiz.lesson, "status": "Complete"}
            ),
            "Create a new lesson version for required work after learners have completed this lesson.",
            "CONFLICT",
            409,
        )
        native = frappe.get_doc("LMS Quiz", quiz.quiz)
        if access.user not in [r.author for r in native.authors]:
            native.append("authors", {"author": access.user})
            native.save(ignore_permissions=True)
        lesson = frappe.get_doc("Course Lesson", quiz.lesson)
        content = frappe.parse_json(lesson.content) if lesson.content else {"blocks": []}
        content["blocks"].append({"type": "quiz", "data": {"quiz": native.name}})
        lesson.content = frappe.as_json(content)
        lesson.save(ignore_permissions=True)
        quiz.state = "Published"
        quiz.revision += 1
        save_owned(quiz)
        audit(access, "quiz.published", quiz.doctype, quiz.name)
        return {"state": quiz.state, "revision": quiz.revision}

    return execute(
        access, "quiz.publish", data.idempotency_key, data.model_dump(mode="json"), action
    )
