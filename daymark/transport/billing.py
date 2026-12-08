from datetime import date
from decimal import Decimal

import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute, fingerprint
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import scoped_student
from daymark.fees.configuration import settings_for as finance_settings
from daymark.fleet.policies import lock
from daymark.integrations.erpnext import finance as erp
from daymark.staff_attendance.policies import month_bounds
from daymark.transport import policies


def settings_for(campus):
    name = frappe.db.get_value("Daymark Transport Settings", {"campus": campus}, "name")
    require(name, "Approve the student transport income account first.", "NOT_CONFIGURED", 409)
    return frappe.get_doc("Daymark Transport Settings", name)


def configure(data):
    access = authorize(data.campus, "transport")
    require_roles(access, "Owner", "Principal")

    def action():
        lock(access.campus)
        require(
            not frappe.db.exists("Daymark Transport Settings", {"campus": access.campus}),
            "Transport billing is already configured.",
            "CONFLICT",
            409,
        )
        finance = finance_settings(access.campus)
        require(
            frappe.db.exists(
                "Account",
                {
                    "name": data.income_account,
                    "company": finance.company,
                    "is_group": 0,
                    "disabled": 0,
                    "root_type": "Income",
                    "account_currency": "PKR",
                },
            ),
            "Select an active PKR income account in this campus company.",
        )
        doc = insert_owned(
            "Daymark Transport Settings",
            {
                "campus": access.campus,
                "company": finance.company,
                "income_account": data.income_account,
                "item": erp.service_item(access.campus, "School transport"),
                "approved_by": access.user,
            },
        )
        audit(access, "transport.billing_configured", doc.doctype, doc.name)
        return {"settings": doc.name}

    return execute(
        access, "transport.configure", data.idempotency_key, data.model_dump(mode="json"), action
    )


def charges(campus, kind, identity, period):
    start, end = month_bounds(period)
    calendar_days = policies.dates(start, end)
    working = set(policies.service_dates(campus, start, end))
    filters = {
        "campus": campus,
        "rider_kind": kind,
        "student" if kind == "Student" else "employee": identity,
        "state": "Active",
        "from_date": ["<=", end],
        "to_date": [">=", start],
    }
    assignments = frappe.get_all(
        "Daymark Rider Assignment",
        filters=filters,
        fields=["name", "route", "stop_code", "from_date", "to_date"],
        order_by="from_date, name",
    )
    groups = {}
    fare_cache = {}
    for assignment in assignments:
        first, last = (
            max(start, getdate(assignment.from_date)),
            min(end, getdate(assignment.to_date)),
        )
        policies.eligible(campus, kind, identity, first, last)
        policies.validate_route(campus, assignment.route, first, last)
        route = policies.route(campus, assignment.route, assignment.stop_code)
        stop = next(s for s in frappe.parse_json(route.stops) if s["code"] == assignment.stop_code)
        services = frappe.get_all(
            "Daymark Route Service",
            filters={
                "campus": campus,
                "route": assignment.route,
                "state": "Active",
                "from_date": ["<=", last],
                "to_date": [">=", first],
            },
            fields=["name", "vehicle", "driver_assignment", "from_date", "to_date"],
            order_by="from_date, name",
        )
        service_snapshots = [
            dict(s)
            | {
                "employee": frappe.db.get_value(
                    "Daymark Driver Assignment", s.driver_assignment, "employee"
                ),
                "from_date": str(max(first, getdate(s.from_date))),
                "to_date": str(min(last, getdate(s.to_date))),
            }
            for s in services
        ]
        versions = frappe.get_all(
            "Daymark Transport Fare",
            filters={
                "campus": campus,
                "route": assignment.route,
                "stop_code": assignment.stop_code,
                "rider_kind": kind,
                "state": "Approved",
                "effective_from": ["<=", last],
            },
            fields=["name", "effective_from"],
            order_by="effective_from desc",
        )
        for day in policies.dates(first, last):
            selected = next((f.name for f in versions if getdate(f.effective_from) <= day), None)
            require(selected, "No approved fare covers this rider date.", "NOT_CONFIGURED", 409)
            if selected not in fare_cache:
                fare_cache[selected] = frappe.get_doc("Daymark Transport Fare", selected)
            fare = fare_cache[selected]
            if start.month not in frappe.parse_json(fare.billable_months):
                continue
            if fare.proration == "Service Days" and day not in working:
                continue
            denominator = len(working) if fare.proration == "Service Days" else len(calendar_days)
            require(denominator, "The transport calendar has no service days.")
            key = (assignment.name, selected)
            group = groups.setdefault(
                key,
                {
                    "assignment": assignment.name,
                    "fare": selected,
                    "route": assignment.route,
                    "stop_code": assignment.stop_code,
                    "route_title": route.title,
                    "stop_title": stop["title"],
                    "pickup_time": stop["pickup_time"],
                    "services": service_snapshots,
                    "rate": str(money(fare.amount)),
                    "proration": fare.proration,
                    "denominator": denominator,
                    "eligible_days": 0,
                    "from_date": str(day),
                    "to_date": str(day),
                    "due_day": fare.due_day,
                },
            )
            group["eligible_days"] += 1
            group["to_date"] = str(day)
    return [
        g | {"amount": str(money(money(g["rate"]) * g["eligible_days"] / g["denominator"]))}
        for g in groups.values()
    ]


def employee_charges(campus, employee, period):
    """Public payroll input contract: only effective, independently approved fares."""
    return charges(campus, "Employee", employee, period)


def preview(campus, period, *, allow_future=False):
    authorize(campus, "transport")
    settings_for(campus)
    start, end = month_bounds(period)
    require(
        allow_future or start <= getdate(today()), "Future billing periods are not available yet."
    )
    students = sorted(
        set(
            frappe.get_all(
                "Daymark Rider Assignment",
                filters={
                    "campus": campus,
                    "rider_kind": "Student",
                    "state": "Active",
                    "from_date": ["<=", end],
                    "to_date": [">=", start],
                },
                pluck="student",
            )
        )
    )
    rows = []
    for student in students:
        if frappe.db.exists(
            "Daymark Transport Bill",
            {"campus": campus, "student": student, "period": period, "state": "Posted"},
        ):
            continue
        sources = charges(campus, "Student", student, period)
        total = sum((money(s["amount"]) for s in sources), Decimal(0))
        if not total:
            continue
        posting_date = min(getdate(s["from_date"]) for s in sources)
        require(
            allow_future or posting_date <= getdate(today()),
            "A rider starts later this month. Bill after the service begins.",
            "CONFLICT",
            409,
        )
        due = max(posting_date, date(start.year, start.month, min(s["due_day"] for s in sources)))
        rows.append(
            {
                "student": student,
                "student_name": frappe.db.get_value("Student", student, "student_name"),
                "sources": sources,
                "total": str(total),
                "posting_date": str(posting_date),
                "due_date": str(due),
            }
        )
    result = {
        "period": period,
        "rows": rows,
        "total": str(sum((money(r["total"]) for r in rows), Decimal(0))),
    }
    return result | {"fingerprint": fingerprint(result)}


def post(data):
    access = authorize(data.campus, "transport")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        lock(access.campus)
        current = preview(access.campus, data.period)
        require(
            current["fingerprint"] == data.preview_fingerprint,
            "Transport charges changed. Review the preview again.",
            "CONFLICT",
            409,
        )
        require(current["rows"], "No unbilled transport charges remain.")
        settings = settings_for(access.campus)
        finance = finance_settings(access.campus)
        # In-memory posting configuration; the approved fee account is not edited.
        finance.income_account = settings.income_account
        result = []
        for row in current["rows"]:
            student = scoped_student(access, row["student"], create_account=True)
            invoice = erp.invoice(
                finance,
                student,
                row["posting_date"],
                row["due_date"],
                [{"item": settings.item, "net": row["total"]}],
                "School transport · " + data.period,
            )
            versions = frappe.get_all(
                "Daymark Transport Bill",
                filters={"campus": access.campus, "student": row["student"], "period": data.period},
                pluck="version",
            )
            doc = insert_owned(
                "Daymark Transport Bill",
                {
                    "campus": access.campus,
                    "student": row["student"],
                    "period": data.period,
                    "version": max(versions, default=0) + 1,
                    "snapshot": frappe.as_json(row),
                    "invoice": invoice.name,
                    "state": "Posted",
                    "posted_by": access.user,
                },
            )
            result.append(
                {
                    "bill": doc.name,
                    "invoice": invoice.name,
                    "student": row["student"],
                    "amount": row["total"],
                }
            )
            audit(
                access,
                "transport.billed",
                doc.doctype,
                doc.name,
                {"invoice": invoice.name, "total": row["total"]},
            )
        return {"bills": result, "total": current["total"]}

    return execute(
        access, "transport.post_billing", data.idempotency_key, data.model_dump(mode="json"), action
    )


def reverse(data):
    access = authorize(data.campus, "transport")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        lock(access.campus)
        require(
            frappe.db.exists(
                "Daymark Transport Bill", {"name": data.bill, "campus": access.campus}
            ),
            "Transport bill unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc("Daymark Transport Bill", data.bill)
        require(doc.state == "Posted", "This transport bill is already reversed.", "CONFLICT", 409)
        native = frappe.get_doc("Sales Invoice", doc.invoice)
        erp.ensure_open_period(native.company, native.posting_date)
        with erp.account_read_scope(access.campus, native.company, [native.name], native.customer):
            native.flags.ignore_permissions = True
            native.cancel()
        doc.state = "Reversed"
        save_owned(doc)
        audit(
            access,
            "transport.bill_reversed",
            doc.doctype,
            doc.name,
            {"reason": data.reason, "invoice": native.name},
        )
        return {"bill": doc.name, "state": doc.state}

    return execute(
        access,
        "transport.reverse_billing",
        data.idempotency_key,
        data.model_dump(mode="json"),
        action,
    )
