from contextlib import contextmanager
from uuid import uuid4

import frappe
from erpnext.setup.doctype.holiday_list.holiday_list import is_holiday


class DaymarkAttendanceMixin:
    def validate_student(self):
        campus = self.get("custom_daymark_campus")
        if not campus:
            return super().validate_student()
        from daymark.core.context import authorize
        from daymark.core.errors import require
        from daymark.students.services import class_roster

        batch = frappe.flags.get("daymark_attendance_batch")
        if (
            batch
            and batch["user"] == frappe.session.user
            and batch["campus"] == campus
            and batch["group"] == self.student_group
            and str(batch["date"]) == str(self.date)
        ):
            require(
                self.student in batch["students"],
                "The student is not enrolled in this class on the selected date.",
            )
            return
        school_class = frappe.db.get_value(
            "Daymark Class", {"campus": campus, "student_group": self.student_group}, "name"
        )
        require(school_class, "This class is unavailable.", "FORBIDDEN", 403)
        roster = class_roster(authorize(campus, "attendance"), school_class, self.date)
        require(
            self.student in {row["student"] for row in roster},
            "The student is not enrolled in this class on the selected date.",
        )

    def validate_duplication(self):
        if not self.get("custom_daymark_campus"):
            return super().validate_duplication()
        from daymark.core.errors import require

        filters = {
            "student": self.student,
            "student_group": self.student_group,
            "date": self.date,
            "docstatus": ["!=", 2],
            "name": ["!=", self.name],
        }
        filters["course_schedule"] = self.course_schedule or ["is", "not set"]
        require(
            not frappe.db.exists("Student Attendance", filters),
            "Attendance already exists for this student and register.",
            "CONFLICT",
            409,
        )

    def validate_is_holiday(self):
        campus = self.get("custom_daymark_campus")
        if not campus:
            return super().validate_is_holiday()
        batch = frappe.flags.get("daymark_attendance_batch")
        if (
            batch
            and batch["user"] == frappe.session.user
            and batch["campus"] == campus
            and str(batch["date"]) == str(self.date)
        ):
            return
        validate_calendar(campus, self.date)


def validate_calendar(campus, day):
    from daymark.academics.calendar import calendar_for

    calendar = calendar_for(campus, day)
    if not calendar:
        frappe.throw("Configure this campus's academic calendar first.")
    from frappe.utils import getdate

    from daymark.core.errors import require

    start, end = frappe.db.get_value("Holiday List", calendar, ["from_date", "to_date"])
    require(
        getdate(start) <= getdate(day) <= getdate(end),
        "The configured campus calendar does not cover this date. Review the academic calendar first.",
        "NOT_CONFIGURED",
        409,
    )
    if is_holiday(calendar, day):
        frappe.throw("Attendance cannot be submitted on a campus holiday.")


@contextmanager
def validated_batch(access, group, day, roster):
    # The use case has authorized and locked this class and validated its complete
    # effective roster. Reuse that exact snapshot only within this transaction.
    validate_calendar(access.campus, day)
    previous = frappe.flags.get("daymark_attendance_batch")
    frappe.flags.daymark_attendance_batch = {
        "user": access.user,
        "campus": access.campus,
        "group": group,
        "date": day,
        "students": {row["student"] for row in roster},
    }
    try:
        yield
    finally:
        frappe.flags.daymark_attendance_batch = previous


def post_attendance(campus, group, student, day, status, previous=None, schedule=None):
    if previous:
        old = frappe.get_doc("Student Attendance", previous)
        if old.docstatus == 1:
            old.flags.ignore_permissions = True
            old.cancel()
    # Explicit native document naming avoids holding one site-wide tabSeries
    # counter throughout an entire register transaction. The locked register key
    # and native duplicate validation still enforce school-day uniqueness.
    doc = frappe.get_doc(
        {
            "doctype": "Student Attendance",
            "student": student,
            "student_group": group,
            "date": day,
            "status": {
                "Late": "Present",
                "Absent-excused": "Leave",
                "Absent-unexcused": "Absent",
            }.get(status, status),
            "custom_daymark_campus": campus,
            "course_schedule": schedule,
            "amended_from": previous,
        }
    ).insert(ignore_permissions=True, set_name="DM-ATT-" + uuid4().hex)
    doc.flags.ignore_permissions = True
    doc.submit()
    return doc.name
