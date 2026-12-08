import frappe
from frappe.utils import getdate, today

from daymark.academics.calendar import calendar_for
from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import EMPLOYMENT_ROLES, active_roles, authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.employees.policies import profile, require_open_period
from daymark.fees.configuration import settings_for


def configure(data):
    access = authorize(data.campus, "people")
    require_roles(access, "Owner", "Principal")

    def action():
        finance = settings_for(access.campus)
        require(
            data.effective_from.day == 1,
            "Staff policy versions must begin on the first day of a month.",
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        later = frappe.get_all(
            "Daymark Staff Policy",
            filters={"campus": access.campus},
            fields=["effective_from"],
            order_by="effective_from desc",
            limit=1,
        )
        require(
            not later or data.effective_from > getdate(later[0].effective_from),
            "A new staff policy must begin after the previous version.",
            "CONFLICT",
            409,
        )
        require_open_period(access.campus, data.effective_from, "2199-12-31")
        require(
            not frappe.db.exists(
                "Daymark Staff Policy",
                {"campus": access.campus, "effective_from": data.effective_from},
            ),
            "This effective date already has a staff policy.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Staff Policy",
            {
                **data.model_dump(exclude={"idempotency_key"}, mode="json"),
                "company": finance.company,
                "holiday_list": calendar_for(access.campus, data.effective_from),
                "approved_by": access.user,
            },
        )
        from daymark.integrations.hrms.calendar import assign_calendar

        for employee in frappe.get_all(
            "Employee",
            filters={"custom_daymark_campus": access.campus},
            fields=["name", "date_of_joining", "relieving_date"],
        ):
            day = max(data.effective_from, getdate(employee.date_of_joining))
            if not employee.relieving_date or getdate(employee.relieving_date) >= day:
                assign_calendar(access.campus, employee.name, day)
        audit(access, "staff.policy_approved", doc.doctype, doc.name)
        return {"policy": doc.name}

    return execute(
        access, "staff.policy", data.idempotency_key, data.model_dump(mode="json"), action
    )


def create(data):
    access = authorize(data.campus, "people")

    def action():
        finance = settings_for(access.campus)
        require(
            data.date_of_birth < data.date_of_joining, "Birth date must be before joining date."
        )
        require(frappe.db.exists("Gender", data.gender), "Choose a valid gender value.")
        require(
            bool(
                active_roles(data.manager, access.campus)
                & {"Owner", "Principal", "Coordinator", "HR"}
            ),
            "Choose an active campus manager or HR reviewer.",
        )
        if data.user:
            frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", data.user)
            require(
                data.user != data.manager, "Choose a different person as this employee's manager."
            )
            require(
                frappe.db.exists(
                    "Daymark Campus Membership",
                    {"campus": access.campus, "user": data.user, "active": 1},
                ),
                "Link an existing verified campus account.",
            )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        number = data.employee_number.upper()
        require(
            not frappe.db.exists(
                "Employee", {"custom_daymark_campus": access.campus, "employee_number": number}
            ),
            "This campus employee number is already in use.",
            "CONFLICT",
            409,
        )
        require(
            not data.user or not frappe.db.exists("Daymark Employee Profile", {"user": data.user}),
            "This account is already linked to an employee. Use an approved transfer workflow.",
            "CONFLICT",
            409,
        )
        doc = frappe.get_doc(
            {
                "doctype": "Employee",
                "first_name": data.first_name,
                "last_name": data.last_name,
                "employee_number": number,
                "company": finance.company,
                "date_of_birth": data.date_of_birth,
                "gender": data.gender,
                "date_of_joining": data.date_of_joining,
                "status": "Active",
                "user_id": data.user,
                "leave_approver": data.manager,
                "create_user_permission": 0,
                "create_user_automatically": 0,
                "custom_daymark_campus": access.campus,
                "holiday_list": calendar_for(access.campus, data.date_of_joining),
            }
        ).insert(
            ignore_permissions=True, set_name="DM-EMP-" + stable_id(access.campus, number)[:20]
        )
        insert_owned(
            "Daymark Employee Profile",
            {
                "campus": access.campus,
                "employee": doc.name,
                "user": data.user or None,
                "manager": data.manager,
                "revision": 1,
            },
        )
        calendar = frappe.get_doc("Holiday List", doc.holiday_list)
        require(
            getdate(calendar.from_date) <= data.date_of_joining <= getdate(calendar.to_date),
            "Configure a campus calendar covering the employee's joining date.",
            "NOT_CONFIGURED",
            409,
        )
        assignment = frappe.get_doc(
            {
                "doctype": "Holiday List Assignment",
                "applicable_for": "Employee",
                "assigned_to": doc.name,
                "holiday_list": calendar.name,
                "from_date": data.date_of_joining,
                "custom_daymark_campus": access.campus,
            }
        ).insert(ignore_permissions=True)
        assignment.flags.ignore_permissions = True
        assignment.submit()
        audit(access, "employee.created", doc.doctype, doc.name)
        return {"employee": doc.name}

    return execute(
        access, "employee.create", data.idempotency_key, data.model_dump(mode="json"), action
    )


def exit_employee(data):
    access = authorize(data.campus, "people")
    require_roles(access, "Owner", "Principal")

    def action():
        record = profile(access.campus, data.employee, lock=True)
        require(
            record.revision == data.expected_revision and not record.exit_date,
            "Employee status changed. Reload before ending employment.",
            "CONFLICT",
            409,
        )
        employee = frappe.get_doc("Employee", data.employee)
        require(data.exit_date >= getdate(employee.date_of_joining), "Exit cannot precede joining.")
        require_open_period(access.campus, data.exit_date, "2199-12-31")
        require(
            not record.user or record.user != access.user,
            "Another owner or principal must approve your employment exit.",
            "FORBIDDEN",
            403,
        )
        record.exit_date, record.exit_reason, record.revision = (
            data.exit_date,
            data.reason,
            record.revision + 1,
        )
        save_owned(record)
        employee.relieving_date = data.exit_date
        employee.save(ignore_permissions=True)
        audit(
            access,
            "employee.exit_scheduled",
            employee.doctype,
            employee.name,
            {"exit_date": str(data.exit_date), "reason": data.reason},
        )
        if data.exit_date < getdate(today()):
            revoke_employment_access(record)
        return {
            "employee": employee.name,
            "exit_date": str(data.exit_date),
            "revision": record.revision,
        }

    return execute(
        access, "employee.exit", data.idempotency_key, data.model_dump(mode="json"), action
    )


def revoke_employment_access(record):
    if record.access_revoked:
        return
    roles = EMPLOYMENT_ROLES
    if record.user:
        for name in frappe.get_all(
            "Daymark Campus Membership",
            filters={
                "campus": record.campus,
                "user": record.user,
                "active": 1,
                "school_role": ["in", list(roles)],
            },
            pluck="name",
        ):
            row = frappe.get_doc("Daymark Campus Membership", name)
            row.active = 0
            save_owned(row)
        for name in frappe.get_all(
            "Daymark Teaching Assignment",
            filters={"campus": record.campus, "teacher": record.user},
            pluck="name",
        ):
            row = frappe.get_doc("Daymark Teaching Assignment", name)
            if not row.end_date or getdate(row.end_date) > getdate(record.exit_date):
                row.end_date = record.exit_date
                save_owned(row)
    record.access_revoked = 1
    save_owned(record)


def process_exits():
    for name in frappe.get_all(
        "Daymark Employee Profile",
        filters={"exit_date": ["<", today()], "access_revoked": 0},
        pluck="name",
        limit=500,
    ):
        revoke_employment_access(frappe.get_doc("Daymark Employee Profile", name))
