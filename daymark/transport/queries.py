import frappe

from daymark.core.context import authorize
from daymark.fleet.queries import workspace as fleet_workspace


def workspace(campus):
    access = authorize(campus, "transport")
    fleet = fleet_workspace(campus)
    company = frappe.db.get_value("Daymark Campus", campus, "company")
    students = sorted(
        set(frappe.get_all("Daymark Enrollment", filters={"campus": campus}, pluck="student"))
    )
    settings = frappe.db.get_value(
        "Daymark Transport Settings", {"campus": campus}, ["name", "income_account"], as_dict=True
    )
    return {
        "roles": sorted(access.roles),
        "user": access.user,
        "settings": settings,
        "routes": [
            {**r, "stops": frappe.parse_json(r.stops)}
            for r in frappe.get_all(
                "Daymark Transport Route",
                filters={"campus": campus},
                fields=["name", "route_code", "title", "stops", "active"],
                order_by="title",
                limit=500,
            )
        ],
        "services": frappe.get_all(
            "Daymark Route Service",
            filters={"campus": campus},
            fields=[
                "name",
                "route",
                "vehicle",
                "driver_assignment",
                "from_date",
                "to_date",
                "state",
                "revision",
            ],
            order_by="from_date desc",
            limit=2000,
        ),
        "vehicles": fleet["vehicles"],
        "employees": fleet["employees"],
        "students": [
            {"student": name, "student_name": frappe.db.get_value("Student", name, "student_name")}
            for name in students
        ],
        "riders": frappe.get_all(
            "Daymark Rider Assignment",
            filters={"campus": campus},
            fields=[
                "name",
                "route",
                "stop_code",
                "rider_kind",
                "student",
                "employee",
                "from_date",
                "to_date",
                "state",
                "revision",
            ],
            order_by="from_date desc",
            limit=3000,
        ),
        "fares": [
            {**r, "billable_months": frappe.parse_json(r.billable_months)}
            for r in frappe.get_all(
                "Daymark Transport Fare",
                filters={"campus": campus},
                fields=[
                    "name",
                    "route",
                    "stop_code",
                    "rider_kind",
                    "amount",
                    "effective_from",
                    "proration",
                    "billable_months",
                    "due_day",
                    "policy_reference",
                    "state",
                    "revision",
                    "requested_by",
                    "approved_by",
                ],
                order_by="effective_from desc",
                limit=2000,
            )
        ],
        "bills": [
            {**r, "snapshot": frappe.parse_json(r.snapshot)}
            for r in frappe.get_all(
                "Daymark Transport Bill",
                filters={"campus": campus},
                fields=["name", "student", "period", "version", "invoice", "state", "snapshot"],
                order_by="period desc, creation desc",
                limit=500,
            )
        ],
        "income_accounts": frappe.get_all(
            "Account",
            filters={
                "company": company,
                "is_group": 0,
                "disabled": 0,
                "root_type": "Income",
                "account_currency": "PKR",
            },
            pluck="name",
            order_by="name",
            limit=200,
        )
        if company and not settings
        else [],
    }
