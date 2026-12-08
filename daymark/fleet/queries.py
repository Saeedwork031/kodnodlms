from decimal import Decimal

import frappe
from frappe.utils import getdate, today

from daymark.core.context import authorize
from daymark.core.money import money
from daymark.fleet.policies import vehicle


def workspace(campus, day=None):
    access = authorize(campus, "fleet")
    day = getdate(day or today())
    rows = []
    for profile in frappe.get_all(
        "Daymark Vehicle Profile",
        filters={"campus": campus},
        fields=[
            "name",
            "vehicle",
            "capacity",
            "enabled",
            "revision",
            "registration_expires",
            "permit_expires",
        ],
        order_by="vehicle",
        limit=500,
    ):
        native = frappe.get_doc("Vehicle", profile.vehicle)
        assignment = frappe.db.get_value(
            "Daymark Driver Assignment",
            {
                "campus": campus,
                "vehicle": native.name,
                "state": "Active",
                "from_date": ["<=", day],
                "to_date": [">=", day],
            },
            "employee",
        )
        expiry = min(
            getdate(profile.registration_expires),
            getdate(profile.permit_expires),
            getdate(native.end_date),
        )
        rows.append(
            dict(profile)
            | {
                "make": native.make,
                "model": native.model,
                "last_odometer": native.last_odometer,
                "insurance_expires": str(native.end_date),
                "insurance_start": str(native.start_date),
                "expires_in_days": (expiry - day).days,
                "driver": assignment,
                "driver_name": frappe.db.get_value("Employee", assignment, "employee_name")
                if assignment
                else None,
                "off_road": bool(
                    frappe.db.exists(
                        "Daymark Vehicle Outage",
                        {
                            "vehicle": native.name,
                            "state": "Active",
                            "from_date": ["<=", day],
                            "to_date": [">=", day],
                        },
                    )
                ),
            }
        )
    return {
        "date": str(day),
        "roles": sorted(access.roles),
        "user": access.user,
        "vehicles": rows,
        "employees": [
            {
                "employee": r.employee,
                "employee_name": frappe.db.get_value("Employee", r.employee, "employee_name"),
            }
            for r in frappe.get_all(
                "Daymark Employee Profile",
                filters={"campus": campus},
                fields=["employee"],
                limit=2000,
            )
        ],
    }


def detail(campus, name):
    access = authorize(campus, "fleet")
    profile = vehicle(campus, name)
    rows = frappe.get_all(
        "Vehicle Log",
        filters={"license_plate": name, "custom_daymark_campus": campus, "docstatus": 1},
        fields=[
            "name",
            "date",
            "employee",
            "odometer",
            "last_odometer",
            "fuel_qty",
            "price",
            "invoice",
        ],
        order_by="date desc, creation desc",
        limit=2000,
    )
    events = {
        r.vehicle_log: r
        for r in frappe.get_all(
            "Daymark Vehicle Event",
            filters={"campus": campus, "vehicle": name},
            fields=["vehicle_log", "fuel_cost", "service_cost", "reason"],
            limit=2000,
        )
    }
    fuel, service, distance = Decimal(0), Decimal(0), 0
    for row in rows:
        event = events.get(row.name)
        row.fuel_cost, row.service_cost = (
            str(money(event.fuel_cost)) if event else None,
            str(money(event.service_cost)) if event else None,
        )
        if event:
            fuel += money(event.fuel_cost)
            service += money(event.service_cost)
        distance += row.odometer - row.last_odometer
    corrections = frappe.get_all(
        "Daymark Odometer Correction",
        filters={"campus": campus, "vehicle": name},
        fields=[
            "name",
            "old_reading",
            "new_reading",
            "reason",
            "state",
            "revision",
            "requested_by",
            "approved_by",
        ],
        order_by="creation desc",
        limit=500,
    )
    corrected = any(r.state == "Approved" for r in corrections)
    return {
        "vehicle": profile.vehicle,
        "roles": sorted(access.roles),
        "user": access.user,
        "logs": rows,
        "driver_history": frappe.get_all(
            "Daymark Driver Assignment",
            filters={"campus": campus, "vehicle": name},
            fields=["name", "employee", "from_date", "to_date", "state", "revision", "reason"],
            order_by="from_date desc",
            limit=500,
        ),
        "outages": frappe.get_all(
            "Daymark Vehicle Outage",
            filters={"campus": campus, "vehicle": name},
            fields=["name", "from_date", "to_date", "state", "revision", "reason"],
            order_by="from_date desc",
            limit=500,
        ),
        "corrections": corrections,
        "fuel_cost": str(fuel),
        "service_cost": str(service),
        "recorded_cost": str(fuel + service),
        "distance": None if corrected else distance,
        "cost_per_km": str(money((fuel + service) / distance))
        if distance > 0 and not corrected
        else None,
        "distance_note": "Odometer corrections require a reviewed distance reconciliation."
        if corrected
        else "No distance has been recorded."
        if not distance
        else "Distance between submitted readings.",
        "cost_note": "Recorded fuel and service bills; this report does not assert that an accounting expense or payment has been posted.",
    }
