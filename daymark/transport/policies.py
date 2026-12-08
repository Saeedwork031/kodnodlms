from datetime import timedelta

import frappe
from frappe.utils import getdate

from daymark.core.errors import require
from daymark.fleet.policies import available, employment, interval


def route(campus, name, stop=None):
    require(
        frappe.db.exists("Daymark Transport Route", {"name": name, "campus": campus, "active": 1}),
        "Route unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Transport Route", name)
    if stop:
        require(
            any(s["code"] == stop for s in frappe.parse_json(doc.stops)),
            "This stop does not belong to the route.",
        )
    return doc


def dates(start, end):
    interval(start, end)
    return [
        getdate(start) + timedelta(days=n) for n in range((getdate(end) - getdate(start)).days + 1)
    ]


def service_dates(campus, start, end):
    from daymark.academics.calendar import calendar_index

    days = dates(start, end)
    calendars = calendar_index(campus, start, end)
    require(
        all(day in calendars for day in days),
        "The campus calendar does not cover these transport dates.",
        "NOT_CONFIGURED",
        409,
    )
    return [day for day in days if calendars[day]]


def eligible(campus, kind, identity, start, end):
    if kind == "Employee":
        employment(campus, identity, start, end)
        return
    enrollments = frappe.get_all(
        "Daymark Enrollment",
        filters={"campus": campus, "student": identity, "start_date": ["<=", end]},
        fields=["start_date", "end_date"],
    )
    require(
        all(
            any(
                getdate(e.start_date) <= day and (not e.end_date or day <= getdate(e.end_date))
                for e in enrollments
            )
            for day in dates(start, end)
        ),
        "The student must be enrolled in this campus throughout the assignment.",
        "CONFLICT",
        409,
    )


def fare_on(campus, route_id, stop, kind, day):
    names = frappe.get_all(
        "Daymark Transport Fare",
        filters={
            "campus": campus,
            "route": route_id,
            "stop_code": stop,
            "rider_kind": kind,
            "state": "Approved",
            "effective_from": ["<=", day],
        },
        pluck="name",
        order_by="effective_from desc",
        limit=1,
    )
    require(
        names,
        "Approve a fare for this stop and rider type before assigning transport.",
        "NOT_CONFIGURED",
        409,
    )
    return frappe.get_doc("Daymark Transport Fare", names[0])


def assert_unbilled(campus, from_date, *, route_id=None, identity=None, kind=None):
    first = str(from_date)[:7]
    if kind != "Employee":
        for bill in frappe.get_all(
            "Daymark Transport Bill",
            filters={"campus": campus, "state": "Posted", "period": [">=", first]},
            fields=["student", "snapshot"],
        ):
            if identity and bill.student != identity:
                continue
            sources = frappe.parse_json(bill.snapshot)["sources"]
            require(
                not any(not route_id or s["route"] == route_id for s in sources),
                "A posted transport invoice covers these dates. Reverse it through the accounting workflow before changing its source.",
                "CONFLICT",
                409,
            )
    if kind != "Student":
        for run in frappe.get_all(
            "Daymark Payroll Run",
            filters={
                "campus": campus,
                "state": ["in", ["Posted", "Paid"]],
                "period": [">=", first],
            },
            fields=["preview"],
        ):
            rows = frappe.parse_json(run.preview)["rows"]
            affected = [r for r in rows if not identity or r["employee"] == identity]
            require(
                not any(
                    any(not route_id or s["route"] == route_id for s in r["transport"])
                    for r in affected
                ),
                "Posted payroll contains transport for these dates. Use a reviewed payroll correction.",
                "CONFLICT",
                409,
            )
        # A newly added assignment could change a zero transport deduction in closed payroll too.
        if identity:
            require(
                not frappe.db.exists(
                    "Daymark Staff Period",
                    {"campus": campus, "period": [">=", first], "state": "Payroll Closed"},
                ),
                "Payroll is closed for these assignment dates. Choose a later open month.",
                "CONFLICT",
                409,
            )


def validate_route(campus, route_id, start, end):
    route(campus, route_id)
    services = frappe.get_all(
        "Daymark Route Service",
        filters={
            "campus": campus,
            "route": route_id,
            "state": "Active",
            "from_date": ["<=", end],
            "to_date": [">=", start],
        },
        fields=["name", "vehicle", "driver_assignment", "from_date", "to_date"],
    )
    riders = frappe.get_all(
        "Daymark Rider Assignment",
        filters={
            "campus": campus,
            "route": route_id,
            "state": "Active",
            "from_date": ["<=", end],
            "to_date": [">=", start],
        },
        fields=["name", "from_date", "to_date"],
    )
    capacities = {}
    for service in services:
        first, last = (
            max(getdate(start), getdate(service.from_date)),
            min(getdate(end), getdate(service.to_date)),
        )
        profile = available(campus, service.vehicle, first, last)
        assigned = frappe.get_doc("Daymark Driver Assignment", service.driver_assignment)
        require(
            assigned.state == "Active"
            and assigned.vehicle == service.vehicle
            and getdate(assigned.from_date) <= first <= last <= getdate(assigned.to_date),
            "The route driver assignment no longer covers these dates.",
            "CONFLICT",
            409,
        )
        employment(campus, assigned.employee, first, last)
        capacities[service.name] = profile.capacity
    for day in service_dates(campus, start, end):
        count = sum(getdate(r.from_date) <= day <= getdate(r.to_date) for r in riders)
        active = [s for s in services if getdate(s.from_date) <= day <= getdate(s.to_date)]
        if not count and not active:
            continue
        require(
            len(active) == 1,
            "One vehicle/driver service must cover every active rider service day.",
            "CONFLICT",
            409,
        )
        service = active[0]
        require(
            count <= capacities[service.name],
            "The route exceeds the vehicle's passenger capacity on " + str(day) + ".",
            "CONFLICT",
            409,
        )
