"""Minimal student transport view, independently authorized at the module boundary."""

import frappe
from frappe.utils import getdate, today

from daymark.core.errors import require


def schedule(access, student):
    guardian = "Guardian" in access.roles and frappe.db.exists(
        "Daymark Guardian Link",
        {"campus": access.campus, "student": student, "guardian_user": access.user, "verified": 1},
    )
    learner = "Student" in access.roles and frappe.db.exists(
        "Daymark Student User",
        {"campus": access.campus, "student": student, "user": access.user, "active": 1},
    )
    require(guardian or learner, "This student is unavailable.", "NOT_FOUND", 404)
    day = getdate(today())
    enrollments = frappe.get_all(
        "Daymark Enrollment",
        filters={"campus": access.campus, "student": student, "start_date": ["<=", day]},
        fields=["end_date"],
    )
    require(
        any(not row.end_date or getdate(row.end_date) >= day for row in enrollments),
        "This student is unavailable.",
        "NOT_FOUND",
        404,
    )
    rows = frappe.get_all(
        "Daymark Rider Assignment",
        filters={
            "campus": access.campus,
            "rider_kind": "Student",
            "student": student,
            "state": "Active",
            "to_date": [">=", day],
        },
        fields=["name", "route", "stop_code", "from_date", "to_date"],
        order_by="from_date",
        limit=20,
    )
    result = []
    for row in rows:
        route = frappe.get_doc("Daymark Transport Route", row.route)
        require(route.campus == access.campus, "Transport scope needs review.", "CONFLICT", 409)
        stop = next(
            (value for value in frappe.parse_json(route.stops) if value["code"] == row.stop_code),
            None,
        )
        if not stop:
            continue
        effective = max(day, getdate(row.from_date))
        vehicles = frappe.get_all(
            "Daymark Route Service",
            filters={
                "campus": access.campus,
                "route": route.name,
                "state": "Active",
                "from_date": ["<=", effective],
                "to_date": [">=", effective],
            },
            pluck="vehicle",
        )
        result.append(
            {
                "assignment": row.name,
                "route": route.title,
                "route_code": route.route_code,
                "stop": stop["title"],
                "pickup_time": stop["pickup_time"],
                "from_date": str(row.from_date),
                "to_date": str(row.to_date),
                "vehicles": vehicles,
                "state": "Upcoming" if getdate(row.from_date) > day else "Current",
            }
        )
    return result
