from decimal import Decimal

import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import save_owned
from daymark.core.errors import require
from daymark.employees.policies import policy_on, profile, require_open_period, working_dates
from daymark.staff_attendance.policies import month_bounds, period_record, snapshot


def mark(data):
    access = authorize(data.campus, "people")

    def action():
        require(
            data.attendance_date <= getdate(today()), "Future staff attendance cannot be marked."
        )
        require(
            len({r.employee for r in data.entries}) == len(data.entries),
            "Each employee may appear only once.",
        )
        require_open_period(access.campus, data.attendance_date)
        period = period_record(access.campus, str(data.attendance_date)[:7], create=True)
        require(
            period.revision == data.expected_revision,
            "The staff register changed. Reload before saving.",
            "CONFLICT",
            409,
        )
        policy = policy_on(access.campus, data.attendance_date)
        require(
            working_dates(policy, data.attendance_date, data.attendance_date),
            "This date is a staff holiday.",
        )
        changes = []
        for entry in sorted(data.entries, key=lambda r: r.employee):
            record = profile(access.campus, entry.employee, lock=True)
            employee = frappe.get_doc("Employee", entry.employee)
            require(
                getdate(employee.date_of_joining) <= data.attendance_date
                and (not record.exit_date or data.attendance_date <= getdate(record.exit_date)),
                "Attendance must fall within employment dates.",
            )
            leaves = frappe.get_all(
                "Daymark Leave Request",
                filters={
                    "employee": entry.employee,
                    "state": "Validated",
                    "from_date": ["<=", data.attendance_date],
                    "to_date": [">=", data.attendance_date],
                },
                fields=["hours", "name"],
            )
            require(
                not any(not row.hours for row in leaves),
                "This date is controlled by validated leave. Correct the leave request first.",
                "CONFLICT",
                409,
            )
            hours = sum(Decimal(str(row.hours or 0)) for row in leaves)
            require(
                not hours or entry.status == "Present",
                "Hourly leave requires verified attendance for the remaining working hours.",
            )
            existing = frappe.db.get_value(
                "Attendance",
                {
                    "employee": entry.employee,
                    "attendance_date": data.attendance_date,
                    "docstatus": 1,
                },
                "name",
            )
            prior = frappe.get_doc("Attendance", existing) if existing else None
            if prior:
                require(
                    not prior.leave_application,
                    "Correct the validated leave request first.",
                    "CONFLICT",
                    409,
                )
                prior.flags.ignore_permissions = True
                prior.cancel()
            doc = frappe.get_doc(
                {
                    "doctype": "Attendance",
                    "employee": entry.employee,
                    "company": employee.company,
                    "attendance_date": data.attendance_date,
                    "status": entry.status,
                    "custom_daymark_campus": access.campus,
                    "working_hours": str(
                        max(
                            Decimal(0),
                            Decimal(str(policy.daily_hours))
                            * (
                                Decimal("0.5")
                                if entry.status == "Half Day"
                                else Decimal(0)
                                if entry.status == "Absent"
                                else Decimal(1)
                            )
                            - hours,
                        )
                    ),
                    "amended_from": existing,
                }
            ).insert(ignore_permissions=True)
            doc.flags.ignore_permissions = True
            doc.submit()
            changes.append(
                {
                    "employee": entry.employee,
                    "before": prior.status if prior else None,
                    "after": entry.status,
                    "original": existing,
                    "attendance": doc.name,
                }
            )
        period.revision += 1
        save_owned(period)
        audit(
            access,
            "staff_attendance.marked",
            period.doctype,
            period.name,
            {"reason": data.reason, "date": str(data.attendance_date), "changes": changes},
        )
        return {"period": period.period, "revision": period.revision, "marked": len(changes)}

    return execute(
        access, "staff_attendance.mark", data.idempotency_key, data.model_dump(mode="json"), action
    )


def transition(data):
    access = authorize(data.campus, "people")
    require_roles(access, "Owner", "Principal")

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        doc = period_record(access.campus, data.period, create=True)
        require(
            doc.revision == data.expected_revision,
            "The staff period changed. Reload before reviewing.",
            "CONFLICT",
            409,
        )
        before = {"state": doc.state, "fingerprint": doc.fingerprint, "snapshot": doc.snapshot}
        if data.action == "Finalize":
            require(doc.state == "Open", "Only an open month can be finalized.", "CONFLICT", 409)
            require(
                month_bounds(data.period)[1] < getdate(today()),
                "Finalize after the complete month has ended.",
            )
            value = snapshot(access.campus, data.period)
            require(value["rows"], "No eligible staff were found for this month.")
            require(
                not value["exceptions"],
                "Complete missing attendance and approved contracts before finalizing.",
                "CONFLICT",
                409,
            )
            doc.snapshot, doc.fingerprint = frappe.as_json(value), value["fingerprint"]
            doc.state, doc.finalized_by = "Finalized", access.user
        else:
            require(
                doc.state == "Finalized",
                "Only a finalized, unpaid month can reopen. Closed payroll needs an audited payroll adjustment.",
                "CONFLICT",
                409,
            )
            require(
                not frappe.db.exists(
                    "Salary Slip",
                    {
                        "custom_daymark_campus": access.campus,
                        "docstatus": 1,
                        "start_date": ["<=", month_bounds(data.period)[1]],
                        "end_date": [">=", month_bounds(data.period)[0]],
                    },
                ),
                "Submitted payroll prevents reopening this month. Use a payroll adjustment.",
                "CONFLICT",
                409,
            )
            doc.state = "Open"
        doc.reason, doc.revision = data.reason, doc.revision + 1
        save_owned(doc)
        audit(
            access,
            "staff_period." + data.action.lower(),
            doc.doctype,
            doc.name,
            {
                "reason": data.reason,
                "before": before,
                "after": {"state": doc.state, "fingerprint": doc.fingerprint},
            },
        )
        return {"period": doc.period, "state": doc.state, "revision": doc.revision}

    return execute(
        access,
        "staff_period.transition",
        data.idempotency_key,
        data.model_dump(mode="json"),
        action,
    )
