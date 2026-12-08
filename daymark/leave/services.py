import frappe
from frappe.utils import today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.employees.policies import policy_on, profile, require_open_period
from daymark.integrations.hrms.access import employee_read
from daymark.leave.policies import check_balance, leave_type, quantity
from daymark.staff_attendance.policies import period_record


def request(data):
    access = authorize(data.campus)

    def action():
        record = profile(access.campus, data.employee, lock=True)
        require(
            record.user == access.user or bool(access.roles & {"Owner", "Principal", "HR"}),
            "You may request leave only for yourself.",
            "FORBIDDEN",
            403,
        )
        require(
            record.manager != record.user and record.manager != access.user,
            "A different assigned manager must review this leave.",
            "FORBIDDEN",
            403,
        )
        require_open_period(access.campus, data.from_date, data.to_date)
        policy = policy_on(access.campus, data.from_date)
        require(
            policy_on(access.campus, data.to_date).name == policy.name,
            "Split leave at the staff-policy change date.",
        )
        days = quantity(record, policy, data)
        require(
            not frappe.db.exists(
                "Daymark Leave Request",
                {
                    "employee": data.employee,
                    "state": ["in", ["Pending", "Manager Approved", "Validated"]],
                    "from_date": ["<=", data.to_date],
                    "to_date": [">=", data.from_date],
                },
            ),
            "This employee already has an overlapping leave request.",
            "CONFLICT",
            409,
        )
        if data.leave_kind == "Paid":
            check_balance(record, policy, data.from_date, days)
        doc = insert_owned(
            "Daymark Leave Request",
            data.model_dump(exclude={"idempotency_key"}, mode="json")
            | {
                "policy": policy.name,
                "requested_days": float(days),
                "state": "Pending",
                "revision": 1,
                "requested_by": access.user,
                "manager": record.manager,
            },
        )
        audit(access, "leave.requested", doc.doctype, doc.name, {"requested_days": str(days)})
        from daymark.core.commands import enqueue

        enqueue(
            access,
            "leave.requested",
            f"leave-request:{doc.name}",
            {"recipients": [doc.manager], "title": "Leave approval requested", "route": "/leave"},
        )
        return {
            "request": doc.name,
            "state": doc.state,
            "revision": doc.revision,
            "requested_days": doc.requested_days,
        }

    return execute(
        access, "leave.request", data.idempotency_key, data.model_dump(mode="json"), action
    )


def review(data):
    access = authorize(data.campus)

    def action():
        require(
            frappe.db.exists(
                "Daymark Leave Request", {"name": data.request, "campus": access.campus}
            ),
            "Leave request unavailable.",
            "NOT_FOUND",
            404,
        )
        employee = frappe.db.get_value("Daymark Leave Request", data.request, "employee")
        record = profile(access.campus, employee, lock=True)
        doc = frappe.get_doc("Daymark Leave Request", data.request)
        require(
            doc.revision == data.expected_revision,
            "Leave changed. Reload before reviewing.",
            "CONFLICT",
            409,
        )
        before = {"state": doc.state, "revision": doc.revision}
        if data.action == "Withdraw":
            require(
                access.user in {doc.requested_by, record.user},
                "Only the requester or employee may withdraw this request.",
                "FORBIDDEN",
                403,
            )
            require(
                doc.state in {"Pending", "Manager Approved"},
                "Only unvalidated leave can be withdrawn.",
                "CONFLICT",
                409,
            )
            doc.state = "Withdrawn"
        elif data.action == "Manager Approve":
            require(
                access.user == doc.manager and access.user not in {record.user, doc.requested_by},
                "Only the assigned independent manager may approve this request.",
                "FORBIDDEN",
                403,
            )
            require(
                doc.state == "Pending",
                "Only pending leave can receive manager approval.",
                "CONFLICT",
                409,
            )
            require_open_period(access.campus, doc.from_date, doc.to_date)
            doc.state, doc.manager_approved_by = "Manager Approved", access.user
            from daymark.notifications.events import role_event

            role_event(
                access,
                "leave.validation",
                f"leave-validation:{doc.name}:{doc.revision}",
                {"Owner", "Principal", "HR"},
                "Leave ready for HR validation",
                "/leave",
                [access.user, doc.requested_by, record.user],
            )
        elif data.action == "Reject":
            require(
                doc.state in {"Pending", "Manager Approved"},
                "Only unvalidated leave can be rejected.",
                "CONFLICT",
                409,
            )
            require(
                access.user not in {record.user, doc.requested_by}
                and (
                    access.user == doc.manager or bool(access.roles & {"Owner", "Principal", "HR"})
                ),
                "An independent manager or HR reviewer must reject this request.",
                "FORBIDDEN",
                403,
            )
            doc.state = "Rejected"
        else:
            require_roles(access, "Owner", "Principal", "HR")
            require(
                access.user not in {record.user, doc.requested_by, doc.manager_approved_by},
                "An independent HR reviewer must validate or cancel leave.",
                "FORBIDDEN",
                403,
            )
            require_open_period(access.campus, doc.from_date, doc.to_date)
            if data.action == "Validate":
                require(
                    doc.state == "Manager Approved",
                    "Manager approval is required before HR validation.",
                    "CONFLICT",
                    409,
                )
                policy = frappe.get_doc("Daymark Staff Policy", doc.policy)
                if doc.leave_kind == "Paid":
                    check_balance(record, policy, doc.from_date, doc.requested_days, doc.name)
                with employee_read(access.campus, doc.employee):
                    native = frappe.get_doc(
                        {
                            "doctype": "Leave Application",
                            "employee": doc.employee,
                            "company": policy.company,
                            "leave_type": leave_type(policy, doc.leave_kind),
                            "from_date": doc.from_date,
                            "to_date": doc.to_date,
                            "half_day": doc.half_day,
                            "half_day_date": doc.half_day_date,
                            "custom_daymark_hours": doc.hours or 0,
                            "description": doc.reason,
                            "status": "Approved",
                            "posting_date": today(),
                            "leave_approver": doc.manager_approved_by,
                            "follow_via_email": 0,
                            "custom_daymark_campus": access.campus,
                        }
                    ).insert(ignore_permissions=True)
                    native.flags.ignore_permissions = True
                    native.submit()
                doc.state, doc.validated_by, doc.leave_application = (
                    "Validated",
                    access.user,
                    native.name,
                )
                require(
                    abs(native.total_leave_days - doc.requested_days) < 0.00001,
                    f"Native leave quantity ({native.total_leave_days}) differs from the approved request ({doc.requested_days}). No leave was posted.",
                    "CONFLICT",
                    409,
                )
            else:
                require(
                    doc.state == "Validated",
                    "Only validated leave can be cancelled.",
                    "CONFLICT",
                    409,
                )
                with employee_read(access.campus, doc.employee):
                    native = frappe.get_doc("Leave Application", doc.leave_application)
                    native.flags.ignore_permissions = True
                    native.cancel()
                doc.state = "Cancelled"
                # Hourly leave does not own attendance. Require re-verification of previously marked hours.
                if doc.hours:
                    for name in frappe.get_all(
                        "Attendance",
                        filters={
                            "employee": doc.employee,
                            "attendance_date": doc.from_date,
                            "docstatus": 1,
                        },
                        pluck="name",
                    ):
                        attendance = frappe.get_doc("Attendance", name)
                        attendance.flags.ignore_permissions = True
                        attendance.cancel()
            periods = {str(doc.from_date)[:7], str(doc.to_date)[:7]}
            # Requests span at most 63 days; include intermediate months too.
            from frappe.utils import add_months

            cursor = str(doc.from_date)[:7] + "-01"
            while cursor[:7] <= str(doc.to_date)[:7]:
                periods.add(cursor[:7])
                cursor = str(add_months(cursor, 1))
            for value in sorted(periods):
                period = period_record(access.campus, value, create=True)
                period.revision += 1
                save_owned(period)
        doc.revision += 1
        save_owned(doc)
        audit(
            access,
            "leave." + doc.state.lower().replace(" ", "_"),
            doc.doctype,
            doc.name,
            {"before": before, "reason": data.reason, "leave_application": doc.leave_application},
        )
        return {
            "request": doc.name,
            "state": doc.state,
            "revision": doc.revision,
            "leave_application": doc.leave_application,
        }

    return execute(
        access, "leave.review", data.idempotency_key, data.model_dump(mode="json"), action
    )
