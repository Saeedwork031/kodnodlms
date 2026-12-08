import frappe

from daymark.core.context import authorize
from daymark.core.errors import require
from daymark.courses.policies import course_access


def homework_access(campus, name, *, write=False):
    authorize(campus, "learning")
    require(
        frappe.db.exists("Daymark Homework", {"name": name, "campus": campus}),
        "This homework is unavailable.",
        "NOT_FOUND",
        404,
    )
    homework = frappe.get_doc("Daymark Homework", name)
    access, course, student = course_access(campus, homework.course_link, write=write)
    if student:
        require(homework.state == "Published", "This homework is not published.", "FORBIDDEN", 403)
        from lms.lms.permissions import get_locked_lessons

        require(
            homework.lesson not in get_locked_lessons(course.course),
            "Complete the preceding lessons first.",
            "FORBIDDEN",
            403,
        )
    return access, course, homework, student
