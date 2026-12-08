from datetime import UTC, datetime, timedelta
from math import ceil

import frappe
from frappe.utils import get_datetime, strip_html

from daymark.core.commands import audit, execute
from daymark.core.context import authorize
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.courses.policies import course_access
from daymark.integrations.learning.quizzes import submit as native_submit


def now_datetime():
    """Quiz clocks are stored in UTC to survive school-time DST boundaries."""
    return datetime.now(UTC).replace(tzinfo=None)


def quiz_access(campus, name, write=False):
    authorize(campus, "learning")
    require(
        frappe.db.exists("Daymark Quiz", {"campus": campus, "name": name}),
        "This quiz is unavailable.",
        "NOT_FOUND",
        404,
    )
    quiz = frappe.get_doc("Daymark Quiz", name)
    access, course, student = course_access(campus, quiz.course_link, write=write)
    if student:
        require(quiz.state == "Published", "This quiz is not published.", "FORBIDDEN", 403)
        from lms.lms.permissions import get_locked_lessons

        require(
            quiz.lesson not in get_locked_lessons(course.course),
            "Complete the previous lesson first.",
            "FORBIDDEN",
            403,
        )
    return access, course, quiz, student


def questions_for(quiz):
    rows = []
    for row in frappe.get_doc("LMS Quiz", quiz.quiz).questions:
        doc = frappe.get_doc("LMS Question", row.question)
        rows.append(
            {
                "name": doc.name,
                "prompt": strip_html(doc.question),
                "multiple": bool(doc.multiple),
                "marks": row.marks,
                "options": [
                    {"number": i, "text": doc.get(f"option_{i}")}
                    for i in range(1, 11)
                    if doc.get(f"option_{i}")
                ],
            }
        )
    return rows


def public_attempt(attempt):
    return {
        "name": attempt.name,
        "attempt_number": attempt.attempt_number,
        "state": attempt.state,
        "revision": attempt.revision,
        "deadline": str(attempt.deadline),
        "remaining_seconds": max(
            0, ceil((get_datetime(attempt.deadline) - now_datetime()).total_seconds())
        )
        if attempt.state == "Started"
        else 0,
        "score": attempt.score if attempt.state == "Submitted" else None,
        "maximum_score": attempt.maximum_score if attempt.state == "Submitted" else None,
        "passed": bool(attempt.passed) if attempt.state == "Submitted" else None,
    }


def detail(campus, quiz_link):
    access, _, quiz, student = quiz_access(campus, quiz_link)
    now = now_datetime()
    attempts = []
    questions = []
    answers = []
    if student:
        for name in frappe.get_all(
            "Daymark Quiz Attempt",
            filters={"quiz_link": quiz.name, "member": access.user, "student": student},
            pluck="name",
            order_by="attempt_number desc",
        ):
            doc = frappe.get_doc("Daymark Quiz Attempt", name)
            row = public_attempt(doc)
            if doc.state == "Started":
                if get_datetime(doc.deadline) < now:
                    row["state"] = "Expired"
                else:
                    questions = questions_for(quiz)
                    answers = frappe.parse_json(doc.answers or "[]")
            attempts.append(row)
    else:
        questions = questions_for(quiz)
        for name in frappe.get_all(
            "Daymark Quiz Attempt",
            filters={"quiz_link": quiz.name},
            pluck="name",
            order_by="creation desc",
            limit=500,
        ):
            doc = frappe.get_doc("Daymark Quiz Attempt", name)
            row = public_attempt(doc)
            row["student_name"] = frappe.db.get_value("Student", doc.student, "student_name")
            attempts.append(row)
    return {
        "name": quiz.name,
        "title": quiz.title,
        "course_link": quiz.course_link,
        "state": quiz.state,
        "revision": quiz.revision,
        "duration_seconds": quiz.duration_seconds,
        "max_attempts": quiz.max_attempts,
        "passing_percent": frappe.db.get_value("LMS Quiz", quiz.quiz, "passing_percentage"),
        "server_now": now,
        "timer_timezone": "UTC",
        "can_manage": not bool(student),
        "attempts": attempts,
        "questions": questions,
        "answers": answers,
    }


def start(data):
    access, _, quiz, student = quiz_access(data.campus, data.quiz_link)
    require(student, "Only an enrolled learner can start a quiz.", "FORBIDDEN", 403)

    def action():
        frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", access.user)
        now = now_datetime()
        previous = frappe.get_all(
            "Daymark Quiz Attempt",
            filters={"quiz_link": quiz.name, "student": student},
            fields=["name", "state", "deadline", "attempt_number"],
            order_by="attempt_number desc",
        )
        for row in previous:
            if row.state == "Started":
                doc = frappe.get_doc("Daymark Quiz Attempt", row.name)
                if get_datetime(row.deadline) >= now:
                    return public_attempt(doc)
                doc.state = "Expired"
                doc.revision += 1
                save_owned(doc)
        number = len(previous) + 1
        require(
            number <= quiz.max_attempts,
            "The approved attempt limit has been reached.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Quiz Attempt",
            {
                "campus": access.campus,
                "quiz_link": quiz.name,
                "student": student,
                "member": access.user,
                "attempt_number": number,
                "started_at": now,
                "deadline": now + timedelta(seconds=quiz.duration_seconds),
                "state": "Started",
                "revision": 1,
                "answers": "[]",
            },
        )
        audit(access, "quiz.started", doc.doctype, doc.name, {"attempt": number})
        return public_attempt(doc)

    return execute(access, "quiz.start", data.idempotency_key, data.model_dump(mode="json"), action)


def save(data, finish=False):
    access = authorize(data.campus, "learning")
    require(
        frappe.db.exists(
            "Daymark Quiz Attempt",
            {"name": data.attempt, "campus": access.campus, "member": access.user},
        ),
        "This attempt is unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Quiz Attempt", data.attempt)
    _, _, quiz, student = quiz_access(data.campus, doc.quiz_link)
    require(student == doc.student, "This attempt is unavailable.", "FORBIDDEN", 403)

    def action():
        # Keep native LMS's User-before-attempt locking order for same-learner writes.
        frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", access.user)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Quiz Attempt` WHERE name=%s FOR UPDATE", doc.name
        )
        doc.reload()
        require(
            doc.state == "Started" and doc.revision == data.expected_revision,
            "This attempt changed or has already ended. Reload first.",
            "CONFLICT",
            409,
        )
        if now_datetime() > get_datetime(doc.deadline):
            doc.state = "Expired"
            doc.revision += 1
            save_owned(doc)
            audit(access, "quiz.expired", doc.doctype, doc.name)
            return public_attempt(doc)
        questions = {r["name"]: r for r in questions_for(quiz)}
        answers = {r.question: r.selected for r in data.answers}
        require(
            len(answers) == len(data.answers) and set(answers) <= set(questions),
            "Answers must refer to distinct questions in this attempt.",
        )
        for name, selected in answers.items():
            q = questions[name]
            options = {o["number"] for o in q["options"]}
            require(
                len(set(selected)) == len(selected)
                and set(selected) <= options
                and (q["multiple"] or len(selected) <= 1),
                "Choose valid answers for each question.",
            )
        doc.answers = frappe.as_json([r.model_dump() for r in data.answers])
        doc.revision += 1
        if finish:
            native = []
            for name, q in questions.items():
                native.append(
                    {
                        "question_name": name,
                        "answer": [
                            o["text"] for o in q["options"] if o["number"] in answers.get(name, [])
                        ],
                    }
                )
            result = native_submit(quiz, native)
            doc.native_submission = result["submission"]
            doc.score = result["score"]
            doc.maximum_score = result["score_out_of"]
            doc.percentage = result["percentage"]
            doc.passed = int(result["pass"])
            doc.state = "Submitted"
        save_owned(doc)
        audit(
            access,
            "quiz.submitted" if finish else "quiz.answers_saved",
            doc.doctype,
            doc.name,
            {"revision": doc.revision},
        )
        return public_attempt(doc)

    return execute(
        access,
        "quiz.finish" if finish else "quiz.save",
        data.idempotency_key,
        data.model_dump(mode="json"),
        action,
    )


def expire_attempts():
    """Scheduled per site; preserves saved answers and consumes the elapsed attempt."""
    from daymark.core.context import Access

    for row in frappe.get_all(
        "Daymark Quiz Attempt",
        filters={"state": "Started", "deadline": ["<", now_datetime()]},
        fields=["name", "campus"],
        limit=200,
    ):
        try:
            locked = frappe.db.sql(
                "SELECT name FROM `tabDaymark Quiz Attempt` WHERE name=%s FOR UPDATE SKIP LOCKED",
                row.name,
            )
            if not locked:
                continue
            attempt = frappe.get_doc("Daymark Quiz Attempt", row.name)
            if attempt.state == "Started" and get_datetime(attempt.deadline) < now_datetime():
                attempt.state = "Expired"
                attempt.revision += 1
                save_owned(attempt)
                audit(
                    Access("Administrator", row.campus, frozenset()),
                    "quiz.expired_by_scheduler",
                    attempt.doctype,
                    attempt.name,
                )
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
            frappe.log_error(
                title="Daymark quiz expiry",
                message="Retry required for an expired attempt; private answers omitted.",
            )
