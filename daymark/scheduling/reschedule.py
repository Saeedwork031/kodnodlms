import frappe
from frappe.utils import getdate, today

from daymark.academics.calendar import calendar_index, session_for
from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import save_owned
from daymark.core.errors import require
from daymark.scheduling.availability import require_eligible
from daymark.scheduling.services import check_teacher_busy, instructor
from daymark.students.services import class_roster


def reschedule(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")

    def action():
        require(
            frappe.db.exists("Daymark Lesson", {"name": data.lesson, "campus": access.campus}),
            "This lesson is unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql("SELECT name FROM `tabDaymark Lesson` WHERE name=%s FOR UPDATE", data.lesson)
        doc = frappe.get_doc("Daymark Lesson", data.lesson)
        require(
            doc.revision == data.expected_revision,
            "The lesson changed. Reload first.",
            "CONFLICT",
            409,
        )
        require(
            doc.state in {"Planned", "Substituted"}
            and getdate(doc.school_date) >= getdate(today())
            and data.school_date >= getdate(today()),
            "Only today's or future uncompleted lessons can be rescheduled.",
        )
        require(
            not frappe.db.exists(
                "Daymark Register", {"course_schedule": doc.schedule, "state": "Submitted"}
            ),
            "Submitted period attendance protects this lesson's history.",
            "CONFLICT",
            409,
        )
        frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", data.teacher)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        require_eligible(access.campus, data.teacher, doc.school_class, data.school_date)
        check_teacher_busy(data.teacher, data.school_date, data.starts_at, data.ends_at, doc.name)
        target = frappe.get_doc("Daymark Class", doc.school_class)
        session = session_for(access.campus, target.academic_year)
        require(
            getdate(session.starts_on) <= data.school_date <= getdate(session.ends_on),
            "Choose a date in this class's session.",
        )
        require(
            calendar_index(access.campus, data.school_date, data.school_date).get(data.school_date),
            "Choose a teaching day in the campus calendar.",
        )
        capacity = frappe.db.get_value(
            "Room", {"name": data.room, "custom_daymark_campus": access.campus}, "seating_capacity"
        )
        require(
            capacity
            and int(capacity) >= len(class_roster(access, doc.school_class, data.school_date)),
            "Choose a campus room with enough seats.",
        )
        before = {
            key: str(doc.get(key) or "")
            for key in ("school_date", "starts_at", "ends_at", "room", "teacher", "substitute")
        }
        native = frappe.get_doc("Course Schedule", doc.schedule)
        native.update(
            {
                "schedule_date": data.school_date,
                "from_time": str(data.starts_at),
                "to_time": str(data.ends_at),
                "room": data.room,
                "instructor": instructor(access.campus, data.teacher),
            }
        )
        native.save(
            ignore_permissions=True
        )  # Education rechecks room and student-group collisions.
        doc.update(
            {
                "school_date": data.school_date,
                "starts_at": str(data.starts_at),
                "ends_at": str(data.ends_at),
                "teacher": data.teacher,
                "substitute": None,
                "room": data.room,
                "state": "Planned",
                "notes": data.reason,
                "updated_by": access.user,
                "revision": doc.revision + 1,
            }
        )
        save_owned(doc)
        audit(
            access,
            "lesson.rescheduled",
            doc.doctype,
            doc.name,
            {"before": before, "after": data.model_dump(mode="json", exclude={"idempotency_key"})},
        )
        return {"lesson": doc.name, "revision": doc.revision}

    return execute(
        access, "lesson.reschedule", data.idempotency_key, data.model_dump(mode="json"), action
    )
