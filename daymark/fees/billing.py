from datetime import timedelta
from decimal import Decimal

import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute, fingerprint, stable_id
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError, require
from daymark.core.money import money
from daymark.fees.calculations import amount_for, billing_dates, month_bounds
from daymark.fees.configuration import scoped_student, settings_for
from daymark.fees.policies import admission_eligible, concession, lock
from daymark.integrations.erpnext import finance as erp

POSTERS = ("Owner", "Principal", "Accountant")


def student_row(campus, period, plan, config):
    start, end = month_bounds(period)
    anchor = frappe.get_doc("Daymark Fee Policy", plan.policy)
    candidates = frappe.get_all(
        "Daymark Fee Policy",
        filters={
            "campus": campus,
            "school_class": anchor.school_class,
            "state": "Approved",
            "effective_from": ["<=", start],
        },
        fields=["name", "effective_to"],
    )
    selected = [r for r in candidates if not r.effective_to or getdate(r.effective_to) >= end]
    require(
        len(selected) == 1,
        "Exactly one approved class policy must cover the complete month.",
        "NOT_CONFIGURED",
        409,
    )
    policy = frappe.get_doc("Daymark Fee Policy", selected[0].name)
    enrollments = frappe.get_all(
        "Daymark Enrollment",
        filters={
            "campus": campus,
            "student": plan.student,
            "school_class": policy.school_class,
            "start_date": ["<=", end],
        },
        fields=["start_date", "end_date"],
    )
    days = set()
    for row in enrollments:
        first = max(start, getdate(row.start_date), getdate(plan.effective_from))
        last = min(
            end,
            getdate(row.end_date) if row.end_date else end,
            getdate(plan.effective_to) if plan.effective_to else end,
        )
        days.update(first + timedelta(days=n) for n in range(max(0, (last - first).days + 1)))
    if not days:
        return None
    require(
        policy.billing_calendar == "Monthly",
        "Approve the monthly invoice and due-date calendar before billing.",
        "NOT_CONFIGURED",
        409,
    )
    posting, due = billing_dates(
        start, policy.invoice_day, policy.due_day, policy.due_month_offset or 0
    )
    posting = max(posting, min(days))
    due = max(posting, due)
    percent = concession(campus, plan.student, plan, policy, min(days))
    waivers = set(frappe.parse_json(plan.waived_items or "[]"))
    lines = []
    for line in policy.lines:
        if start.month not in [int(m) for m in line.billable_months.split(",")]:
            continue
        if line.frequency == "Admission" and (
            plan.admission_charge_paid or not admission_eligible(campus, plan.student)
        ):
            continue
        occurrence = (
            period
            if line.frequency == "Monthly"
            else str(start.year)
            if line.frequency == "Annual"
            else "admission"
        )
        key = stable_id(campus, plan.student, line.item, occurrence)
        if frappe.db.exists("Daymark Billing Charge", {"charge_key": key}):
            continue
        account = config.income_account
        waived = line.item in waivers
        require(
            not waived or line.waivable,
            "A carried-forward item waiver is not permitted by this policy.",
            "CONFLICT",
            409,
        )
        effective_percent = percent if line.discountable else 0
        if line.category == "Security":
            require(
                policy.security_treatment in {"Fee Income", "Refundable Deposit"}
                and policy.security_waiver in {"Allowed", "Forbidden"},
                "Approve the security-charge treatment and waiver rule before billing.",
                "NOT_CONFIGURED",
                409,
            )
            require(
                not (waived or effective_percent) or policy.security_waiver == "Allowed",
                "The security-charge policy forbids this concession.",
                "CONFLICT",
                409,
            )
            if policy.security_treatment == "Refundable Deposit":
                require(
                    config.deposit_account,
                    "Map the school security-deposit liability first.",
                    "NOT_CONFIGURED",
                    409,
                )
                account = config.deposit_account
        values = amount_for(
            line.amount,
            effective_percent,
            waived,
            line.frequency,
            len(days),
            end.day,
            policy.proration,
        )
        lines.append(
            {
                "item": line.item,
                "label": line.label,
                "key": key,
                "category": line.category or "Fee",
                "income_account": account,
                "discount_kind": plan.discount_kind,
                "discount_percent": str(effective_percent),
                "plan": plan.name,
                "policy_version": policy.version,
                **values,
            }
        )
    if not lines:
        return None
    return {
        "student": plan.student,
        "student_name": frappe.db.get_value("Student", plan.student, "student_name"),
        "policy": policy.name,
        "posting_date": str(posting),
        "due_date": str(due),
        "lines": lines,
        "total": str(sum((money(line["net"]) for line in lines), Decimal(0))),
    }


def billing_preview(campus, period):
    access = authorize(campus, "fees")
    require_roles(access, *POSTERS)
    start, end = month_bounds(period)
    config = settings_for(campus)
    plans = frappe.get_all(
        "Daymark Fee Plan",
        filters={"campus": campus, "effective_from": ["<=", end]},
        fields=[
            "name",
            "student",
            "policy",
            "effective_from",
            "effective_to",
            "discount_percent",
            "discount_kind",
            "sibling",
            "staff_parent",
            "waived_items",
            "admission_charge_paid",
        ],
        order_by="student asc",
    )
    rows, exceptions = [], []
    for plan in plans:
        if plan.effective_to and getdate(plan.effective_to) < start:
            continue
        try:
            row = student_row(campus, period, plan, config)
            if row:
                rows.append(row)
        except DomainError as error:
            exceptions.append({"student": plan.student, "reason": error.message})
    # Public transport service retains its own approved tariff snapshot and bill ownership.
    transport = None
    if frappe.db.exists("Daymark Transport Settings", {"campus": campus}):
        from daymark.transport.billing import preview as transport_preview

        try:
            transport = transport_preview(campus, period, allow_future=True)
        except DomainError as error:
            exceptions.append({"student": "Transport", "reason": error.message})
    total = sum((money(r["total"]) for r in rows), Decimal(0)) + money(
        transport["total"] if transport else 0
    )
    ready = (
        start <= getdate(today())
        and all(getdate(r["posting_date"]) <= getdate(today()) for r in rows)
        and all(
            getdate(r["posting_date"]) <= getdate(today())
            for r in (transport or {}).get("rows", [])
        )
    )
    result = {
        "period": period,
        "rows": rows,
        "transport": transport,
        "exceptions": exceptions,
        "total": str(money(total)),
        "can_post": ready,
    }
    return result | {"fingerprint": fingerprint(result)}


def post_billing(data):
    access = authorize(data.campus, "fees")
    require_roles(access, *POSTERS)

    def action():
        lock(access.campus)
        preview = billing_preview(access.campus, data.period)
        require(
            preview["fingerprint"] == data.preview_fingerprint,
            "The billing preview changed. Review it again.",
            "CONFLICT",
            409,
        )
        require(
            not preview["exceptions"],
            "Resolve the billing exceptions before posting.",
            "CONFLICT",
            409,
        )
        require(
            preview["can_post"],
            "This billing date is in the future. Preview now and post on or after the invoice date.",
            "CONFLICT",
            409,
        )
        transport = preview["transport"]
        require(
            preview["rows"] or (transport and transport["rows"]),
            "There are no unbilled charges in this period.",
        )
        settings = settings_for(access.campus)
        invoices, waived = [], 0
        for row in preview["rows"]:
            student = scoped_student(access, row["student"], create_account=True)
            positive = [line for line in row["lines"] if money(line["net"]) > 0]
            invoice = (
                erp.invoice(
                    settings,
                    student,
                    row["posting_date"],
                    row["due_date"],
                    positive,
                    f"Fees · {data.period}",
                )
                if positive
                else None
            )
            for line in row["lines"]:
                insert_owned(
                    "Daymark Billing Charge",
                    {
                        "campus": access.campus,
                        "student": row["student"],
                        "charge_key": line["key"],
                        "invoice": invoice.name if invoice else None,
                        "policy": row["policy"],
                        "period": data.period,
                        "calculation": frappe.as_json(line),
                    },
                )
                waived += int(money(line["net"]) == 0)
            if invoice:
                invoices.append(invoice.name)
        if transport and transport["rows"]:
            from daymark.transport.billing import post as post_transport
            from daymark.transport.schemas import BillCommand

            result = post_transport(
                BillCommand(
                    campus=access.campus,
                    idempotency_key="fees-" + data.idempotency_key[:120],
                    period=data.period,
                    preview_fingerprint=transport["fingerprint"],
                )
            )
            invoices.extend(row["invoice"] for row in result["bills"])
        run = insert_owned(
            "Daymark Billing Run",
            {
                "campus": access.campus,
                "period": data.period,
                "state": "Posted",
                "preview_fingerprint": preview["fingerprint"],
                "result": frappe.as_json(invoices),
                "posted_by": access.user,
            },
        )
        audit(
            access,
            "fee.batch_posted",
            run.doctype,
            run.name,
            {"count": len(invoices), "total": preview["total"], "waived": waived},
        )
        return {"invoices": invoices, "total": preview["total"], "waived": waived}

    return execute(access, "fee.batch", data.idempotency_key, data.model_dump(mode="json"), action)
