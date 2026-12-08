"""Approved effective policies and student concessions; posted obligations are immutable."""

from datetime import timedelta

import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import scoped_student, settings_for
from daymark.integrations.erpnext import finance as erp

POSTERS = ("Owner", "Principal", "Accountant")


def lock(campus):
    frappe.db.sql("SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", campus)


def overlaps(start, end, row):
    return not (
        (end and end < getdate(row.effective_from))
        or (row.effective_to and getdate(row.effective_to) < start)
    )


def replace_interval(data, doctype, filters, version_field):
    """Close only an explicitly selected predecessor, prospectively, under the campus lock."""
    rows = frappe.get_all(
        doctype, filters=filters, fields=["name", "effective_from", "effective_to", version_field]
    )
    old = None
    if data.supersedes:
        old = next((r for r in rows if r.name == data.supersedes), None)
        require(old, "The selected prior version is unavailable.", "NOT_FOUND", 404)
        expected = data.expected_version if version_field == "version" else data.expected_revision
        require(
            expected == old[version_field],
            "The prior version changed. Reload before approving.",
            "CONFLICT",
            409,
        )
        require(
            data.effective_from > getdate(today()) and data.effective_from.day == 1,
            "A replacement starts on the first day of a future month.",
        )
        require(
            data.effective_from > getdate(old.effective_from),
            "A replacement must begin after its predecessor.",
        )
        require(
            not old.effective_to or getdate(old.effective_to) >= data.effective_from,
            "This version has already ended. Create a new non-overlapping period.",
            "CONFLICT",
            409,
        )
        reason = data.reason if version_field == "version" else data.discount_reason
        require(len(reason) >= 10, "Explain this future policy or concession change.")
    require(
        all(
            r.name == data.supersedes or not overlaps(data.effective_from, data.effective_to, r)
            for r in rows
        ),
        "An approved version already covers these dates. Select it explicitly for a future replacement.",
        "CONFLICT",
        409,
    )
    if old:
        doc = frappe.get_doc(doctype, old.name)
        doc.effective_to = data.effective_from - timedelta(days=1)
        if version_field == "revision":
            doc.revision += 1
        save_owned(doc)
    return max((r[version_field] or 1 for r in rows), default=0) + 1


def create_policy(data):
    access = authorize(data.campus, "fees")
    require_roles(access, "Owner", "Principal")

    def action():
        lock(access.campus)
        settings_for(access.campus)
        require(
            frappe.db.exists("Daymark Class", {"name": data.school_class, "campus": access.campus}),
            "This class is unavailable.",
            "NOT_FOUND",
            404,
        )
        require(
            not data.effective_to or data.effective_to >= data.effective_from,
            "Policy dates are invalid.",
        )
        require(
            data.effective_from.day == 1,
            "Class tariffs begin on the first day of a month. Student entry dates are handled by proration.",
        )
        if data.effective_to:
            require(
                (data.effective_to + timedelta(days=1)).day == 1,
                "A class tariff ends on the final day of a month.",
            )
        require(
            data.due_month_offset or data.due_day >= data.invoice_day,
            "The due day cannot precede the invoice day in the same month.",
        )
        version = replace_interval(
            data,
            "Daymark Fee Policy",
            {"campus": access.campus, "school_class": data.school_class, "state": "Approved"},
            "version",
        )
        values = data.model_dump(
            mode="json", exclude={"idempotency_key", "lines", "expected_version"}
        )
        values.update(
            {
                "state": "Approved",
                "approved_by": access.user,
                "version": version,
                "lines": [
                    {
                        "item": erp.service_item(access.campus, row.label),
                        "label": row.label,
                        "amount": str(row.amount),
                        "frequency": row.frequency,
                        "billable_months": ",".join(map(str, row.months)),
                        "discountable": int(row.discountable),
                        "category": row.category,
                        "waivable": int(row.waivable),
                    }
                    for row in data.lines
                ],
            }
        )
        doc = insert_owned("Daymark Fee Policy", values)
        audit(
            access,
            "fee.policy_approved",
            doc.doctype,
            doc.name,
            {"version": doc.version, "supersedes": data.supersedes, "reason": data.reason},
        )
        return {"policy": doc.name}

    return execute(access, "fee.policy", data.idempotency_key, data.model_dump(mode="json"), action)


def admission_eligible(campus, student):
    return bool(
        frappe.db.exists(
            "Daymark Admission",
            {"campus": campus, "student": student, "kind": "New", "state": "Approved"},
        )
    )


def concession(campus, student, plan, policy, day):
    """Recheck linked eligibility at the billing date; no names/email heuristics."""
    kind = plan.discount_kind or "Manual"
    if kind == "Manual":
        require(
            money(plan.discount_percent) <= money(policy.manual_discount_limit),
            "The manual discount exceeds this policy's approved limit.",
            "CONFLICT",
            409,
        )
        return money(plan.discount_percent)
    if kind == "Sibling":
        require(plan.sibling and plan.sibling != student, "Choose another enrolled sibling.")
        active = frappe.get_all(
            "Daymark Enrollment",
            filters={"campus": campus, "student": plan.sibling, "start_date": ["<=", day]},
            fields=["end_date"],
        )
        require(
            any(not r.end_date or getdate(r.end_date) >= day for r in active),
            "The sibling is not enrolled on this billing date.",
            "CONFLICT",
            409,
        )
        guardians = set(
            frappe.get_all(
                "Student Guardian",
                filters={"parent": student, "parenttype": "Student"},
                pluck="guardian",
            )
        )
        sibling_guardians = set(
            frappe.get_all(
                "Student Guardian",
                filters={"parent": plan.sibling, "parenttype": "Student"},
                pluck="guardian",
            )
        )
        verified = set(
            frappe.get_all(
                "Daymark Guardian Link",
                filters={"campus": campus, "student": student, "verified": 1},
                pluck="guardian_user",
            )
        )
        sibling_verified = set(
            frappe.get_all(
                "Daymark Guardian Link",
                filters={"campus": campus, "student": plan.sibling, "verified": 1},
                pluck="guardian_user",
            )
        )
        require(
            bool(guardians & sibling_guardians or verified & sibling_verified),
            "A shared recorded guardian or verified guardian relationship is required.",
            "CONFLICT",
            409,
        )
        amount = money(policy.sibling_discount)
    else:
        require(
            plan.staff_parent
            and frappe.db.exists(
                "Daymark Employee Profile", {"campus": campus, "employee": plan.staff_parent}
            ),
            "Choose an employee from this campus for the approved parent relationship.",
        )
        employee = frappe.db.get_value(
            "Employee", plan.staff_parent, ["date_of_joining", "relieving_date"], as_dict=True
        )
        require(
            employee
            and getdate(employee.date_of_joining) <= day
            and (not employee.relieving_date or getdate(employee.relieving_date) >= day),
            "The staff parent is outside their employment dates.",
            "CONFLICT",
            409,
        )
        amount = money(policy.staff_discount)
    require(
        amount > 0, "This concession is not enabled in the approved policy.", "NOT_CONFIGURED", 409
    )
    return amount


def assign_plan(data):
    access = authorize(data.campus, "fees")
    require_roles(access, "Owner", "Principal")

    def action():
        lock(access.campus)
        scoped_student(access, data.student)
        require(
            frappe.db.exists(
                "Daymark Fee Policy",
                {"name": data.policy, "campus": access.campus, "state": "Approved"},
            ),
            "Choose an approved policy from this campus.",
        )
        policy = frappe.get_doc("Daymark Fee Policy", data.policy)
        require(
            frappe.db.exists(
                "Daymark Enrollment",
                {
                    "campus": access.campus,
                    "student": data.student,
                    "school_class": policy.school_class,
                },
            ),
            "The policy is not for this student's class.",
        )
        require(
            not data.effective_to or data.effective_to >= data.effective_from,
            "Plan dates are invalid.",
        )
        if data.discount_percent or data.discount_kind != "Manual" or data.waived_items:
            require(
                len(data.discount_reason) >= 10,
                "Record the approved concession and its eligibility evidence (at least 10 characters).",
            )
        require(
            data.discount_kind == "Manual" or not data.discount_percent,
            "Sibling and staff percentages come from the policy; do not enter a manual percentage.",
        )
        concession(access.campus, data.student, data, policy, data.effective_from)
        items = {row.item: row for row in policy.lines}
        require(
            len(set(data.waived_items)) == len(data.waived_items), "Choose each waived item once."
        )
        for item in data.waived_items:
            require(
                item in items and items[item].waivable,
                "This policy does not permit the selected item waiver.",
            )
            if items[item].category == "Security":
                require(
                    policy.security_waiver == "Allowed",
                    "An approved security-waiver rule is required.",
                    "NOT_CONFIGURED",
                    409,
                )
        prior = frappe.get_all(
            "Daymark Fee Plan",
            filters={"campus": access.campus, "student": data.student},
            fields=["name", "effective_from", "effective_to"],
        )
        require(
            all(
                row.name == data.supersedes
                or (data.effective_to and str(data.effective_to)[:7] < str(row.effective_from)[:7])
                or (row.effective_to and str(row.effective_to)[:7] < str(data.effective_from)[:7])
                for row in prior
            ),
            "Only one student fee plan may cover a billing month. Use a future month-boundary replacement.",
            "CONFLICT",
            409,
        )
        replace_interval(
            data, "Daymark Fee Plan", {"campus": access.campus, "student": data.student}, "revision"
        )
        values = data.model_dump(
            mode="json", exclude={"idempotency_key", "expected_revision", "existing_student"}
        )
        values.update(
            {
                "waived_items": frappe.as_json(data.waived_items),
                "revision": 1,
                "approved_by": access.user,
                "admission_charge_paid": int(
                    data.existing_student or not admission_eligible(access.campus, data.student)
                ),
            }
        )
        doc = insert_owned("Daymark Fee Plan", values)
        audit(
            access,
            "fee.plan_approved",
            doc.doctype,
            doc.name,
            {
                "student": data.student,
                "kind": data.discount_kind,
                "reason": data.discount_reason,
                "supersedes": data.supersedes,
            },
        )
        return {"plan": doc.name}

    return execute(access, "fee.plan", data.idempotency_key, data.model_dump(mode="json"), action)
