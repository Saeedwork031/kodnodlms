import calendar
from datetime import date, timedelta

import frappe
from frappe.utils import getdate, today

from daymark.core.context import authorize, authorize_class
from daymark.core.errors import require


def monthly(campus, school_class, month):
    access = authorize(campus, "attendance")
    from daymark.attendance.domain import reporting_credit
    from daymark.attendance.policies import policy_on, versions

    policies = versions(campus)
    import re

    require(bool(re.fullmatch(r"\d{4}-\d{2}", month)), "Choose a valid month.")
    year, number = map(int, month.split("-"))
    require(1900 <= year <= 2200 and 1 <= number <= 12, "Choose a valid month.")
    start = date(year, number, 1)
    end = date(year, number, calendar.monthrange(year, number)[1])
    authorize_class(access, school_class, start)
    from daymark.academics.calendar import session_for

    session = session_for(
        campus, frappe.db.get_value("Daymark Class", school_class, "academic_year")
    )
    holidays = set(
        frappe.get_all(
            "Holiday",
            filters={"parent": session.holiday_list, "holiday_date": ["between", [start, end]]},
            pluck="holiday_date",
        )
    )
    academic = frappe.get_doc(
        "Academic Year", frappe.db.get_value("Daymark Class", school_class, "academic_year")
    )
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    days = [
        d
        for d in days
        if d not in holidays
        and getdate(academic.year_start_date)
        <= d
        <= min(getdate(academic.year_end_date), getdate(today()))
    ]
    enrollments = frappe.get_all(
        "Daymark Enrollment",
        filters={"campus": campus, "school_class": school_class, "start_date": ["<=", end]},
        fields=["student", "start_date", "end_date", "roll_number"],
    )
    enrollments = [r for r in enrollments if not r.end_date or getdate(r.end_date) >= start]
    names = dict(
        frappe.get_all(
            "Student",
            filters={"name": ["in", [r.student for r in enrollments] or [""]]},
            fields=["name", "student_name"],
            as_list=True,
        )
    )
    registers = frappe.get_all(
        "Daymark Register",
        filters={
            "campus": campus,
            "school_class": school_class,
            "register_kind": "Daily",
            "state": "Submitted",
            "school_date": ["between", [start, end]],
        },
        fields=["name", "school_date"],
    )
    marks = {}
    for register in registers:
        for row in frappe.get_all(
            "Daymark Register Entry",
            filters={"parent": register.name},
            fields=["student", "attendance"],
        ):
            marks[(row.student, getdate(register.school_date))] = row.attendance
    result = []
    for enrollment in enrollments:
        row = {
            "student": enrollment.student,
            "student_name": names[enrollment.student],
            "roll_number": enrollment.roll_number,
            "present": 0,
            "late": 0,
            "absent": 0,
            "excused": 0,
            "unmarked": 0,
            "eligible_days": 0,
            "credited_days": 0,
            "reporting_days": 0,
            "policy_unconfigured_days": 0,
            "days": {},
        }
        for day in days:
            if getdate(enrollment.start_date) <= day and (
                not enrollment.end_date or getdate(enrollment.end_date) >= day
            ):
                row["eligible_days"] += 1
                value = marks.get((enrollment.student, day), "Unmarked")
                row["days"][str(day)] = value
                policy = policy_on(policies, day)
                if policy:
                    credit, denominator = reporting_credit(
                        value, policy.late_credit, policy.excused_denominator
                    )
                    row["credited_days"] += credit
                    row["reporting_days"] += denominator
                else:
                    row["policy_unconfigured_days"] += 1
                if value in {"Present", "Late"}:
                    row["present"] += 1
                if value == "Late":
                    row["late"] += 1
                if value.startswith("Absent"):
                    row["absent"] += 1
                if value == "Absent-excused":
                    row["excused"] += 1
                if value == "Unmarked":
                    row["unmarked"] += 1
        row["attendance_percent"] = (
            round(row["credited_days"] * 100 / row["reporting_days"], 2)
            if row["reporting_days"] and not row["policy_unconfigured_days"]
            else None
        )
        result.append(row)
    return {
        "month": month,
        "days": [str(d) for d in days],
        "students": sorted(result, key=lambda r: r["roll_number"]),
        "policies": policies,
        "definition": "Physical present includes Late; credited days and the percentage denominator follow the policy effective on each date. Unmarked eligible days stay in the denominator. No percentage is reported when a date lacks an approved policy. Holidays, future dates and days outside enrollment/session are excluded.",
    }
