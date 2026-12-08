from datetime import timedelta

import frappe
from frappe.utils import get_time, getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, authorize_class, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require


def instructor(campus, teacher):
    name = frappe.db.get_value(
        "Instructor", {"custom_daymark_campus": campus, "custom_daymark_user": teacher}, "name"
    )
    if not name:
        doc = frappe.get_doc(
            {
                "doctype": "Instructor",
                "instructor_name": frappe.db.get_value("User", teacher, "full_name"),
                "status": "Active",
                "custom_daymark_campus": campus,
                "custom_daymark_user": teacher,
            }
        ).insert(ignore_permissions=True)
        name = doc.name
    return name


def validate_teacher(campus, teacher):
    require(
        frappe.db.exists(
            "Daymark Campus Membership",
            {"campus": campus, "user": teacher, "school_role": "Teacher", "active": 1},
        ),
        "Choose an active teacher in this campus.",
    )


def check_teacher_busy(teacher, day, starts, ends, exclude=None):
    rows = frappe.get_all(
        "Daymark Lesson",
        filters={"school_date": day},
        fields=["name", "teacher", "substitute", "starts_at", "ends_at"],
    )
    if frappe.db.exists("DocType", "Daymark Exam"):
        for exam in frappe.get_all(
            "Daymark Exam",
            filters={"teacher": teacher, "exam_date": day},
            fields=["starts_at", "ends_at"],
        ):
            require(
                not (
                    get_time(exam.starts_at) < get_time(ends)
                    and get_time(exam.ends_at) > get_time(starts)
                ),
                "This teacher has an exam at that time.",
                "CONFLICT",
                409,
            )
    require(
        not any(
            r.name != exclude
            and (r.substitute or r.teacher) == teacher
            and get_time(r.starts_at) < get_time(ends)
            and get_time(r.ends_at) > get_time(starts)
            for r in rows
        ),
        "This teacher has another lesson at that time.",
        "CONFLICT",
        409,
    )


def create(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")

    def action():
        school_class = authorize_class(access, data.school_class, data.school_date)
        require(
            frappe.db.exists(
                "Course", {"name": data.course, "custom_daymark_campus": access.campus}
            ),
            "Choose a subject from this campus.",
        )
        require(
            frappe.db.exists("Room", {"name": data.room, "custom_daymark_campus": access.campus}),
            "Choose a room from this campus.",
        )
        validate_teacher(access.campus, data.teacher)
        # User lock serializes cross-campus teacher bookings; campus lock serializes room/class bookings.
        frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", data.teacher)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        room_capacity = int(frappe.db.get_value("Room", data.room, "seating_capacity") or 0)
        from daymark.academics.calendar import session_for

        session = session_for(access.campus, school_class.academic_year)
        holidays = set(
            frappe.get_all(
                "Holiday", filters={"parent": session.holiday_list}, pluck="holiday_date"
            )
        )
        target = frappe.get_doc("Daymark Class", school_class.name)
        results = []
        for week in range(data.repeat_weeks):
            day = data.school_date + timedelta(weeks=week)
            require(
                getdate(session.starts_on) <= day <= getdate(session.ends_on),
                "Lesson dates must fit inside this academic session.",
            )
            require(
                day not in holidays, f"{day} is a campus holiday. Choose individual teaching days."
            )
            assignments = frappe.get_all(
                "Daymark Teaching Assignment",
                filters={
                    "school_class": target.name,
                    "teacher": data.teacher,
                    "start_date": ["<=", day],
                },
                fields=["end_date"],
            )
            require(
                any(not r.end_date or getdate(r.end_date) >= day for r in assignments),
                "Assign this teacher to the class for the lesson dates first.",
            )
            from daymark.students.services import class_roster

            require(
                room_capacity >= len(class_roster(access, target.name, day)),
                "This room has insufficient seats.",
            )
            check_teacher_busy(data.teacher, day, data.starts_at, data.ends_at)
            native = frappe.get_doc(
                {
                    "doctype": "Course Schedule",
                    "student_group": target.student_group,
                    "instructor": instructor(access.campus, data.teacher),
                    "course": data.course,
                    "room": data.room,
                    "schedule_date": day,
                    "from_time": str(data.starts_at),
                    "to_time": str(data.ends_at),
                    "custom_daymark_campus": access.campus,
                }
            ).insert(ignore_permissions=True)
            doc = insert_owned(
                "Daymark Lesson",
                {
                    "campus": access.campus,
                    "school_class": target.name,
                    "schedule": native.name,
                    "teacher": data.teacher,
                    "school_date": day,
                    "starts_at": str(data.starts_at),
                    "ends_at": str(data.ends_at),
                    "course": data.course,
                    "room": data.room,
                    "state": "Planned",
                    "revision": 1,
                },
            )
            audit(access, "lesson.scheduled", doc.doctype, doc.name)
            results.append(doc.name)
        return {"lessons": results}

    return execute(
        access, "lesson.create", data.idempotency_key, data.model_dump(mode="json"), action
    )


def update(data):
    access = authorize(data.campus, "attendance")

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
            access.manager or access.user in {doc.teacher, doc.substitute},
            "This lesson is unavailable.",
            "FORBIDDEN",
            403,
        )
        require(
            doc.revision == data.expected_revision,
            "The lesson changed. Reload it first.",
            "CONFLICT",
            409,
        )
        before = {"state": doc.state, "substitute": doc.substitute}
        if data.state == "Substituted":
            require_roles(access, "Owner", "Principal", "Coordinator")
            require(
                data.substitute and data.substitute != doc.teacher, "Choose a different teacher."
            )
            validate_teacher(access.campus, data.substitute)
            require(
                getdate(doc.school_date) >= getdate(today())
                and not frappe.db.exists(
                    "Daymark Register", {"course_schedule": doc.schedule, "state": "Submitted"}
                ),
                "Past lessons and submitted period attendance retain their teacher history.",
                "CONFLICT",
                409,
            )
            require(
                doc.state in {"Planned", "Substituted"},
                "A completed lesson cannot be substituted.",
                "CONFLICT",
                409,
            )
            frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", data.substitute)
            from daymark.scheduling.availability import require_eligible

            require_eligible(access.campus, data.substitute, doc.school_class, doc.school_date)
            check_teacher_busy(
                data.substitute, doc.school_date, doc.starts_at, doc.ends_at, doc.name
            )
            native = frappe.get_doc("Course Schedule", doc.schedule)
            native.instructor = instructor(access.campus, data.substitute)
            native.save(ignore_permissions=True)
            doc.substitute = data.substitute
        else:
            require(
                getdate(doc.school_date) <= getdate(today()),
                "A future lesson cannot be marked complete.",
            )
        doc.state = data.state
        doc.notes = data.notes
        doc.updated_by = access.user
        doc.revision += 1
        save_owned(doc)
        audit(
            access,
            "lesson.updated",
            doc.doctype,
            doc.name,
            {"before": before, "state": doc.state, "notes": doc.notes},
        )
        return {"lesson": doc.name, "revision": doc.revision, "state": doc.state}

    return execute(
        access, "lesson.update", data.idempotency_key, data.model_dump(mode="json"), action
    )


def workspace(campus, starts_on, ends_on):
    access = authorize(campus, "attendance")
    start, end = getdate(starts_on), getdate(ends_on)
    require(0 <= (end - start).days <= 31, "Choose a range of up to 32 days.")
    rows = frappe.get_all(
        "Daymark Lesson",
        filters={"campus": campus, "school_date": ["between", [start, end]]},
        fields=[
            "name",
            "school_class",
            "schedule",
            "teacher",
            "substitute",
            "school_date",
            "starts_at",
            "ends_at",
            "course",
            "room",
            "state",
            "revision",
            "notes",
        ],
        order_by="school_date asc, starts_at asc",
        limit=1000,
    )
    if not access.manager:
        rows = [r for r in rows if access.user in {r.teacher, r.substitute}]
    for row in rows:
        row["class_name"] = frappe.db.get_value("Daymark Class", row.school_class, "class_name")
        row["teacher_name"] = frappe.db.get_value(
            "User", row.substitute or row.teacher, "full_name"
        )
        row["starts_at"] = str(row.starts_at)
        row["ends_at"] = str(row.ends_at)
    return {"lessons": rows, "can_manage": access.manager}
