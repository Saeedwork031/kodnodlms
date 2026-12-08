import frappe
from frappe.utils import getdate, today

from daymark.api.response import endpoint
from daymark.core.context import authorize, authorize_class
from daymark.core.errors import DomainError
from daymark.students.services import class_roster


def scoped_classes(access, day=None):
    day = day or today()
    rows = frappe.get_all(
        "Daymark Class",
        filters={"campus": access.campus, "active": 1},
        fields=["name", "class_name", "academic_year", "program", "capacity"],
        order_by="class_name asc",
    )
    permitted = []
    for row in rows:
        try:
            authorize_class(access, row.name, day)
            permitted.append(row)
        except DomainError as error:
            if error.code != "FORBIDDEN":
                raise
    return permitted


@frappe.whitelist(methods=["GET"])
@endpoint
def classes(campus: str):
    return scoped_classes(authorize(campus, "students"))


@frappe.whitelist(methods=["GET"])
@endpoint
def roster(campus: str, school_class: str, school_date: str | None = None):
    return class_roster(
        authorize(campus, "students"), school_class, getdate(school_date or today())
    )


@frappe.whitelist(methods=["GET"])
@endpoint
def overview(campus: str, school_date: str | None = None):
    from daymark.attendance.domain import totals

    access = authorize(campus, "students")
    day = getdate(school_date or today())
    classes = scoped_classes(access, day)
    # A class can remain active for historical reads after its session closes.
    # Only sessions covering the requested day contribute to registers due.
    years = {
        row.name
        for row in frappe.get_all(
            "Academic Year",
            filters={"year_start_date": ["<=", day], "year_end_date": [">=", day]},
            fields=["name"],
        )
    }
    classes = [row for row in classes if row.academic_year in years]
    ids = [row.name for row in classes]
    registers = frappe.get_all(
        "Daymark Register",
        filters={
            "campus": campus,
            "school_class": ["in", ids or [""]],
            "school_date": day,
            "register_kind": "Daily",
            "state": "Submitted",
        },
        fields=["name", "school_class", "revision"],
    )
    by_class = {row.school_class: row for row in registers}
    summary = {"present": 0, "absent": 0, "late": 0, "students": 0, "excused": 0}
    students = set()
    for row in classes:
        roster = class_roster(access, row.name, day)
        students.update(r["student"] for r in roster)
        register = by_class.get(row.name)
        row["student_count"] = len(roster)
        row["state"] = "Submitted" if register else "Unmarked"
        row["totals"] = None
        if register:
            entries = frappe.get_all(
                "Daymark Register Entry", filters={"parent": register.name}, fields=["attendance"]
            )
            row["totals"] = totals(entries)
            for key in summary:
                summary[key] += row["totals"][key]
    return {
        "school_date": str(day),
        "student_count": len(students),
        "classes": classes,
        "marked": len(registers),
        "due": len(classes) - len(registers),
        "attendance": summary if registers else None,
    }


@frappe.whitelist(methods=["GET"])
@endpoint
def notifications(campus: str):
    from daymark.notifications.services import notices

    return notices(campus)[:30]
