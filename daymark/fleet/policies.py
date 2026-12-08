import frappe
from frappe.utils import getdate

from daymark.core.errors import require
from daymark.employees.policies import profile


def vehicle(campus, name):
    key = frappe.db.get_value(
        "Daymark Vehicle Profile", {"campus": campus, "vehicle": name}, "name"
    )
    require(key, "Vehicle unavailable.", "NOT_FOUND", 404)
    return frappe.get_doc("Daymark Vehicle Profile", key)


def interval(start, end):
    require(
        0 <= (getdate(end) - getdate(start)).days <= 730,
        "Choose a dated interval of at most two years.",
    )


def overlaps(doctype, filters, start, end):
    return frappe.get_all(
        doctype,
        filters=filters | {"state": "Active", "from_date": ["<=", end], "to_date": [">=", start]},
        fields=["name", "from_date", "to_date"],
        limit=2000,
    )


def employment(campus, employee, start, end):
    record = profile(campus, employee)
    joined = getdate(frappe.db.get_value("Employee", employee, "date_of_joining"))
    require(
        joined <= getdate(start) <= getdate(end)
        and (not record.exit_date or getdate(end) <= getdate(record.exit_date)),
        "Driver or rider dates must fall within the employee's employment dates.",
    )
    return record


def available(campus, name, start, end):
    record = vehicle(campus, name)
    native = frappe.get_doc("Vehicle", name)
    require(record.enabled, "This vehicle is disabled.", "CONFLICT", 409)
    require(
        getdate(native.start_date) <= getdate(start)
        and all(
            getdate(d) >= getdate(end)
            for d in [record.registration_expires, record.permit_expires, native.end_date]
        ),
        "Renew vehicle registration, permit or insurance to cover the assignment dates.",
        "CONFLICT",
        409,
    )
    require(
        not overlaps("Daymark Vehicle Outage", {"campus": campus, "vehicle": name}, start, end),
        "This vehicle is off-road during the selected dates.",
        "CONFLICT",
        409,
    )
    return record


def driver(campus, name, start, end):
    names = frappe.get_all(
        "Daymark Driver Assignment",
        filters={
            "campus": campus,
            "vehicle": name,
            "state": "Active",
            "from_date": ["<=", start],
            "to_date": [">=", end],
        },
        pluck="name",
    )
    require(
        len(names) == 1, "One approved driver assignment must cover these dates.", "CONFLICT", 409
    )
    doc = frappe.get_doc("Daymark Driver Assignment", names[0])
    employment(campus, doc.employee, start, end)
    return doc


def lock(campus):
    frappe.db.sql("SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", campus)
