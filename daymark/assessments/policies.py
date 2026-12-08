import frappe

from daymark.core.context import authorize, authorize_class
from daymark.core.errors import require


def exam_access(campus, exam):
    access = authorize(campus, "attendance")
    require(
        frappe.db.exists("Daymark Exam", {"name": exam, "campus": campus}),
        "This exam is unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Exam", exam)
    authorize_class(access, doc.school_class, doc.exam_date)
    require(
        access.manager or doc.teacher == access.user,
        "You are not assigned to this exam.",
        "FORBIDDEN",
        403,
    )
    return access, doc
