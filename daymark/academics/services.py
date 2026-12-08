import frappe
from frappe.utils import getdate

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, authorize_class, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require


def master(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")

    def action():
        title = f"{data.title} · {access.campus}"
        legacy_title = f"{data.title} · {access.campus[:8]}"
        require(
            not frappe.db.exists(
                data.kind,
                {"name": ["in", [title, legacy_title]], "custom_daymark_campus": access.campus},
            ),
            "This record already exists.",
            "CONFLICT",
            409,
        )
        values = {"doctype": data.kind, "custom_daymark_campus": access.campus}
        if data.kind == "Course":
            values["course_name"] = title
        else:
            values.update(room_name=title, seating_capacity=str(data.capacity))
        doc = frappe.get_doc(values).insert(ignore_permissions=True)
        audit(access, "academic.master.created", doc.doctype, doc.name)
        return {"name": doc.name}

    return execute(
        access, "academic.master", data.idempotency_key, data.model_dump(mode="json"), action
    )


def assign_teacher(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")

    def action():
        row = authorize_class(access, data.school_class, data.starts_on)
        require(
            frappe.db.exists(
                "Daymark Campus Membership",
                {
                    "campus": access.campus,
                    "user": data.teacher,
                    "school_role": "Teacher",
                    "active": 1,
                },
            ),
            "Choose a teacher assigned to this campus.",
        )
        year = frappe.get_doc("Academic Year", row.academic_year)
        end = data.ends_on or getdate(year.year_end_date)
        require(
            getdate(year.year_start_date) <= data.starts_on <= end <= getdate(year.year_end_date),
            "Assignment dates must fit the academic session.",
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Class` WHERE name=%s FOR UPDATE", data.school_class
        )
        rows = frappe.get_all(
            "Daymark Teaching Assignment",
            filters={"school_class": data.school_class, "teacher": data.teacher},
            fields=["start_date", "end_date"],
        )
        require(
            not any(
                getdate(r.start_date) <= end
                and (not r.end_date or getdate(r.end_date) >= data.starts_on)
                for r in rows
            ),
            "This teacher already has an overlapping assignment.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Teaching Assignment",
            {
                "campus": access.campus,
                "school_class": data.school_class,
                "teacher": data.teacher,
                "start_date": data.starts_on,
                "end_date": end,
            },
        )
        audit(access, "teacher.assigned", doc.doctype, doc.name)
        return {"assignment": doc.name}

    return execute(
        access,
        "academic.assign_teacher",
        data.idempotency_key,
        data.model_dump(mode="json"),
        action,
    )


def workspace(campus):
    access = authorize(campus, "school")
    from daymark.academics.calendar import sessions

    teachers = frappe.get_all(
        "Daymark Campus Membership",
        filters={"campus": campus, "school_role": "Teacher", "active": 1},
        pluck="user",
    )
    return {
        "courses": frappe.get_all(
            "Course", filters={"custom_daymark_campus": campus}, fields=["name", "course_name"]
        ),
        "rooms": frappe.get_all(
            "Room",
            filters={"custom_daymark_campus": campus},
            fields=["name", "room_name", "seating_capacity"],
        ),
        "classes": frappe.get_all(
            "Daymark Class",
            filters={"campus": campus, "active": 1},
            fields=["name", "class_name", "academic_year"],
        ),
        "teachers": frappe.get_all(
            "User", filters={"name": ["in", teachers or [""]]}, fields=["name", "full_name"]
        ),
        "assignments": frappe.get_all(
            "Daymark Teaching Assignment",
            filters={"campus": campus},
            fields=["name", "school_class", "teacher", "start_date", "end_date"],
        ),
        "calendar": frappe.db.get_value(
            "Daymark Campus",
            campus,
            ["academic_year", "working_days", "holiday_list"],
            as_dict=True,
        ),
        "can_manage": access.manager,
        "can_approve_session": bool(access.roles & {"Owner", "Principal"}),
        "sessions": sessions(campus),
        "terms": frappe.get_all(
            "Academic Term",
            filters={"custom_daymark_campus": campus},
            fields=["name", "term_name", "academic_year", "term_start_date", "term_end_date"],
            order_by="term_start_date desc",
        ),
        "calendar_events": frappe.get_all(
            "Daymark Calendar Event",
            filters={"campus": campus},
            fields=["name", "academic_year", "school_date", "is_holiday", "reason"],
            order_by="creation desc",
            limit=100,
        ),
    }
