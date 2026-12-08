from contextlib import nullcontext

import frappe
from frappe.utils import getdate, now_datetime, today

from daymark.attendance.domain import totals, validate_roster
from daymark.attendance.schemas import RegisterCommand
from daymark.core.commands import audit, enqueue, execute, stable_id
from daymark.core.context import authorize, authorize_class
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.integrations.education.attendance import post_attendance, validated_batch
from daymark.students.services import class_roster


def get_register(campus, school_class, school_date, register_kind="Daily", slot="daily"):
    access = authorize(campus, "attendance")
    require(
        register_kind in {"Daily", "Period", "Exam"} and 1 <= len(slot) <= 100,
        "Choose a valid register type and slot.",
    )
    require(register_kind != "Daily" or slot == "daily", "Daily register slot must be daily.")
    school_date = getdate(school_date)
    roster = class_roster(access, school_class, school_date)
    if register_kind == "Exam":
        from daymark.assessments.policies import exam_access

        _, exam = exam_access(campus, slot)
        require(
            exam.school_class == school_class and getdate(exam.exam_date) == school_date,
            "Exam attendance must match the scheduled class and date.",
        )
    name = stable_id(campus, school_class, str(school_date), register_kind, slot)
    doc = (
        frappe.get_doc("Daymark Register", name)
        if frappe.db.exists("Daymark Register", name)
        else None
    )
    saved = {row.student: row.attendance for row in doc.entries} if doc else {}
    entries = [row | {"attendance": saved.get(row["student"], "Present")} for row in roster]
    return {
        "name": name if doc else None,
        "state": doc.state if doc else "Draft",
        "revision": doc.revision if doc else 0,
        "school_class": school_class,
        "school_date": str(school_date),
        "entries": entries,
        "totals": totals(entries) if doc and doc.state == "Submitted" else None,
        "can_correct": access.manager and not access.support_read_only,
        "modified": str(doc.modified) if doc else None,
    }


def submit(data: RegisterCommand):
    access = authorize(data.campus, "attendance")
    return execute(
        access,
        "attendance.submit",
        data.idempotency_key,
        data.model_dump(mode="json"),
        lambda: _submit(access, data),
    )


def _submit(access, data):
    row = authorize_class(access, data.school_class, data.school_date)
    require(
        data.school_date <= getdate(today()), "Attendance cannot be submitted for a future day."
    )
    year = frappe.db.get_value(
        "Academic Year", row.academic_year, ["year_start_date", "year_end_date"], as_dict=True
    )
    require(
        getdate(year.year_start_date) <= data.school_date <= getdate(year.year_end_date),
        "Choose a date inside this academic session.",
    )
    require(
        data.register_kind != "Daily" or (data.slot == "daily" and not data.course_schedule),
        "Daily registers cannot reference a class period.",
    )
    school_class = frappe.get_doc("Daymark Class", data.school_class)
    if data.register_kind == "Exam":
        from daymark.assessments.policies import exam_access

        _, exam = exam_access(data.campus, data.slot)
        require(not data.course_schedule, "Exam attendance cannot reference a teaching period.")
        require(
            exam.school_class == data.school_class and getdate(exam.exam_date) == data.school_date,
            "Exam attendance must match the scheduled class and date.",
        )
        require(
            exam.state != "Released",
            "Open an approved result correction before changing released exam attendance.",
            "CONFLICT",
            409,
        )
    if data.register_kind == "Period":
        schedule = (
            frappe.db.get_value(
                "Course Schedule",
                data.course_schedule,
                ["student_group", "schedule_date", "custom_daymark_campus"],
                as_dict=True,
            )
            if data.course_schedule
            else None
        )
        require(
            schedule
            and schedule.student_group == school_class.student_group
            and getdate(schedule.schedule_date) == data.school_date
            and schedule.custom_daymark_campus == access.campus,
            "Choose an authorized class period on this date.",
        )
        require(data.slot == data.course_schedule, "Period register slot must match the schedule.")
    frappe.db.sql("SELECT name FROM `tabDaymark Class` WHERE name=%s FOR UPDATE", data.school_class)
    roster = class_roster(access, data.school_class, data.school_date)
    entries = [entry.model_dump() for entry in data.entries]
    validate_roster([r["student"] for r in roster], entries)
    by_student = {row["student"]: row for row in roster}
    name = stable_id(
        access.campus, data.school_class, str(data.school_date), data.register_kind, data.slot
    )
    doc = (
        frappe.get_doc("Daymark Register", name)
        if frappe.db.exists("Daymark Register", name)
        else None
    )
    before = {row.student: row.attendance for row in doc.entries} if doc else {}
    previous = {row.student: row.upstream_attendance for row in doc.entries} if doc else {}
    require(
        data.expected_revision == (doc.revision if doc else 0),
        "Someone saved this register first. Reload it and review their changes.",
        "CONFLICT",
        409,
    )
    if doc:
        require(
            access.manager,
            "Only a coordinator or principal can correct a saved register.",
            "FORBIDDEN",
            403,
        )
        require(
            data.correction_reason and len(data.correction_reason.strip()) >= 5,
            "Explain why the submitted register needs correcting.",
        )
    stored = []
    scope = (
        validated_batch(access, school_class.student_group, data.school_date, roster)
        if data.register_kind != "Exam"
        else nullcontext()
    )
    with scope:
        for entry in entries:
            upstream = previous.get(entry["student"])
            if data.register_kind != "Exam" and before.get(entry["student"]) != entry["attendance"]:
                upstream = post_attendance(
                    access.campus,
                    school_class.student_group,
                    entry["student"],
                    data.school_date,
                    entry["attendance"],
                    previous=upstream,
                    schedule=data.course_schedule,
                )
            stored.append(by_student[entry["student"]] | entry | {"upstream_attendance": upstream})
    values = {
        "campus": access.campus,
        "school_class": data.school_class,
        "academic_year": row.academic_year,
        "school_date": data.school_date,
        "register_kind": data.register_kind,
        "slot": data.slot,
        "course_schedule": data.course_schedule,
        "state": "Submitted",
        "revision": (doc.revision + 1) if doc else 1,
        "submitted_by": access.user,
        "submitted_at": now_datetime(),
        "correction_reason": data.correction_reason,
        "entries": stored,
    }
    if doc:
        doc.update(values)
        save_owned(doc)
    else:
        doc = insert_owned("Daymark Register", values, name=name)
    summary = totals(stored)
    audit(
        access,
        "attendance.corrected" if before else "attendance.submitted",
        doc.doctype,
        doc.name,
        {
            "before": before,
            "after": {r["student"]: r["attendance"] for r in entries},
            "reason": data.correction_reason,
            "totals": summary,
        },
    )
    enqueue(
        access,
        "attendance.saved",
        f"register:{doc.name}:{doc.revision}",
        {
            "recipients": [access.user],
            "title": f"{school_class.class_name} attendance saved",
            "body": f"{summary['present']} present, {summary['absent']} absent",
            "route": "/attendance",
        },
    )
    from daymark.notifications.events import absence

    absence(access, doc, entries)

    # One atomic monotonic onboarding marker. Concurrent class submissions must
    # not overwrite campus settings or fail on an unrelated modified timestamp.
    frappe.db.sql(
        "UPDATE `tabDaymark Campus` SET setup_step=3 WHERE name=%s AND setup_step<3",
        access.campus,
    )
    return get_register(
        access.campus, data.school_class, data.school_date, data.register_kind, data.slot
    )
