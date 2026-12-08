"""Approved session, term and prospective calendar changes."""

import frappe
from frappe.utils import getdate, today

from daymark.academics.calendar import new_calendar, session_for, sessions
from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require


def create(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal")

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        require(
            not any(
                getdate(r.starts_on) <= data.ends_on and getdate(r.ends_on) >= data.starts_on
                for r in sessions(access.campus)
            ),
            "Academic sessions cannot overlap within a campus.",
            "CONFLICT",
            409,
        )
        if frappe.db.exists("Academic Year", data.academic_year):
            year = frappe.get_doc("Academic Year", data.academic_year)
            require(
                getdate(year.year_start_date) == data.starts_on
                and getdate(year.year_end_date) == data.ends_on,
                "This session name already has different dates.",
                "CONFLICT",
                409,
            )
        else:
            frappe.get_doc(
                {
                    "doctype": "Academic Year",
                    "academic_year_name": data.academic_year,
                    "year_start_date": data.starts_on,
                    "year_end_date": data.ends_on,
                }
            ).insert(ignore_permissions=True)
        calendar = new_calendar(
            access.campus, data.academic_year, data.starts_on, data.ends_on, data.working_days
        )
        doc = insert_owned(
            "Daymark Academic Session",
            {
                **data.model_dump(exclude={"idempotency_key", "working_days"}, mode="json"),
                "working_days": frappe.as_json(data.working_days),
                "holiday_list": calendar,
                "approved_by": access.user,
            },
            name=stable_id(access.campus, data.academic_year, "academic-session"),
        )
        audit(access, "academic.session_created", doc.doctype, doc.name)
        return {"session": doc.name, "academic_year": data.academic_year}

    return execute(
        access, "academic.session", data.idempotency_key, data.model_dump(mode="json"), action
    )


def activate(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal")

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        row = session_for(access.campus, data.academic_year)
        require(
            getdate(row.starts_on) <= getdate(today()) <= getdate(row.ends_on),
            "The current session must cover today. Future sessions can already have classes and admissions.",
        )
        doc = frappe.get_doc("Daymark Campus", access.campus)
        before = doc.academic_year
        doc.academic_year, doc.holiday_list, doc.working_days = (
            row.academic_year,
            row.holiday_list,
            row.working_days,
        )
        save_owned(doc)
        audit(
            access,
            "academic.session_activated",
            doc.doctype,
            doc.name,
            {"before": before, "after": row.academic_year, "reason": data.reason},
        )
        return {"academic_year": row.academic_year}

    return execute(
        access, "academic.activate", data.idempotency_key, data.model_dump(mode="json"), action
    )


def term(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        row = session_for(access.campus, data.academic_year)
        require(
            getdate(row.starts_on) <= data.starts_on <= data.ends_on <= getdate(row.ends_on),
            "Term dates must fit inside this campus session.",
        )
        require(
            not frappe.db.exists(
                "Academic Term",
                {
                    "custom_daymark_campus": access.campus,
                    "academic_year": data.academic_year,
                    "term_start_date": ["<=", data.ends_on],
                    "term_end_date": [">=", data.starts_on],
                },
            ),
            "Academic terms cannot overlap in this campus/session.",
            "CONFLICT",
            409,
        )
        doc = frappe.get_doc(
            {
                "doctype": "Academic Term",
                "academic_year": data.academic_year,
                "term_name": f"{data.title} · {access.campus}",
                "term_start_date": data.starts_on,
                "term_end_date": data.ends_on,
                "custom_daymark_campus": access.campus,
            }
        ).insert(ignore_permissions=True)
        audit(access, "academic.term_created", doc.doctype, doc.name)
        return {"term": doc.name}

    return execute(
        access, "academic.term", data.idempotency_key, data.model_dump(mode="json"), action
    )


def holiday(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")

    def action():
        require(
            data.school_date > getdate(today()),
            "Calendar amendments must concern a future day; historical days retain their calendar.",
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        row = session_for(access.campus, data.academic_year)
        require(
            getdate(row.starts_on) <= data.school_date <= getdate(row.ends_on),
            "Choose a day inside this session.",
        )
        require(
            not frappe.db.exists(
                "Daymark Lesson", {"campus": access.campus, "school_date": data.school_date}
            )
            and not frappe.db.exists(
                "Daymark Exam", {"campus": access.campus, "exam_date": data.school_date}
            ),
            "A lesson or exam already uses this date. Resolve its schedule before changing the calendar.",
            "CONFLICT",
            409,
        )
        from daymark.transport.policies import assert_unbilled

        assert_unbilled(access.campus, data.school_date)
        require(
            not frappe.db.exists(
                "Daymark Staff Period",
                {
                    "campus": access.campus,
                    "period": str(data.school_date)[:7],
                    "state": ["!=", "Open"],
                },
            ),
            "Staff attendance is finalized for this month. Reopen and reconcile it before changing the calendar.",
            "CONFLICT",
            409,
        )
        calendar = frappe.get_doc("Holiday List", row.holiday_list)
        before = any(getdate(r.holiday_date) == data.school_date for r in calendar.holidays)
        require(
            before != data.is_holiday, "The calendar already has this setting.", "CONFLICT", 409
        )
        if data.is_holiday:
            calendar.append(
                "holidays", {"holiday_date": data.school_date, "description": data.reason}
            )
        else:
            calendar.set(
                "holidays",
                [r for r in calendar.holidays if getdate(r.holiday_date) != data.school_date],
            )
        calendar.save(ignore_permissions=True)
        event = insert_owned(
            "Daymark Calendar Event",
            {
                **data.model_dump(exclude={"idempotency_key"}, mode="json"),
                "holiday_list": row.holiday_list,
                "previous_holiday": int(before),
                "approved_by": access.user,
            },
        )
        audit(
            access,
            "academic.calendar_changed",
            event.doctype,
            event.name,
            {
                "date": str(data.school_date),
                "before": before,
                "after": data.is_holiday,
                "reason": data.reason,
            },
        )
        return {"event": event.name, "is_holiday": data.is_holiday}

    return execute(
        access, "academic.holiday", data.idempotency_key, data.model_dump(mode="json"), action
    )
