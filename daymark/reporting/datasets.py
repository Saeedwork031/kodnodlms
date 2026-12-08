from collections import Counter
from datetime import timedelta
from decimal import Decimal

import frappe
from frappe.utils import getdate, now_datetime, today

from daymark.attendance.domain import totals
from daymark.core.context import authorize_class
from daymark.core.errors import DomainError, require
from daymark.core.money import money
from daymark.reporting.policies import authorize_query, company_scope

LIMIT = 50_000


def records(doctype, filters, fields, order_by="name"):
    rows = frappe.get_all(
        doctype, filters=filters, fields=fields, order_by=order_by, limit=LIMIT + 1
    )
    require(
        len(rows) <= LIMIT, "This report exceeds 50,000 source rows. Narrow its dates or campuses."
    )
    return rows


def attendance(access, query):
    classes = records(
        "Daymark Class", {"campus": access.campus}, ["name", "class_name", "academic_year"]
    )
    register_rows = records(
        "Daymark Register",
        {
            "campus": access.campus,
            "state": "Submitted",
            "register_kind": "Daily",
            "school_date": ["between", [query.starts_on, query.ends_on]],
        },
        ["name", "school_class", "school_date"],
    )
    by_key = {(r.school_class, getdate(r.school_date)): r for r in register_rows}
    entries = records(
        "Daymark Register Entry",
        {"parent": ["in", [r.name for r in register_rows] or [""]]},
        ["parent", "attendance"],
    )
    counts = {}
    for entry in entries:
        counts.setdefault(entry.parent, []).append(entry)
    from daymark.academics.calendar import calendar_index

    days = calendar_index(access.campus, query.starts_on, query.ends_on)
    enrollments = records(
        "Daymark Enrollment",
        {"campus": access.campus, "start_date": ["<=", query.ends_on]},
        ["school_class", "start_date", "end_date"],
    )
    by_class = {}
    for enrollment in enrollments:
        by_class.setdefault(enrollment.school_class, []).append(enrollment)
    years = {
        row.name: row
        for row in records(
            "Academic Year",
            {"name": ["in", list({c.academic_year for c in classes}) or [""]]},
            ["name", "year_start_date", "year_end_date"],
        )
    }
    rows = []
    day = query.starts_on
    while day <= min(query.ends_on, getdate(today())):
        for school_class in classes:
            year = years[school_class.academic_year]
            if not getdate(year.year_start_date) <= day <= getdate(year.year_end_date):
                continue
            if not access.manager:
                try:
                    authorize_class(access, school_class.name, day)
                except DomainError:
                    continue
            native = by_key.get((school_class.name, day))
            eligible = sum(
                getdate(e.start_date) <= day and (not e.end_date or day <= getdate(e.end_date))
                for e in by_class.get(school_class.name, [])
            )
            calendar_known = day in days
            if not native and (not eligible or (calendar_known and not days[day])):
                continue
            values = (
                totals(counts.get(native.name, []))
                if native
                else {key: None for key in ["present", "absent", "late", "excused", "students"]}
            )
            rows.append(
                {
                    "date": str(day),
                    "class": school_class.class_name,
                    "class_id": school_class.name,
                    "state": "Submitted"
                    if native
                    else "Unmarked"
                    if calendar_known
                    else "Calendar unavailable",
                    "eligible_students": eligible,
                    "register": native.name if native else "",
                    **values,
                }
            )
        day += timedelta(days=1)
    return (
        rows,
        [
            "date",
            "class",
            "class_id",
            "state",
            "eligible_students",
            "students",
            "present",
            "absent",
            "late",
            "excused",
            "register",
        ],
        "Unmarked registers have blank attendance totals. Calendar unavailable means this historical date is outside the configured calendar. Late counts as present. Counts are student-days, not unique students across a date range.",
    )


def campus_rows(access, query):
    campus = access.campus
    date_filter = ["between", [query.starts_on, query.ends_on]]
    if query.report == "Attendance":
        return attendance(access, query)
    if query.report == "Lectures":
        rows = records(
            "Daymark Lesson",
            {"campus": campus, "school_date": date_filter},
            ["name", "school_date", "school_class", "course", "teacher", "substitute", "state"],
            "school_date, starts_at",
        )
        if not access.manager:
            rows = [r for r in rows if access.user in {r.teacher, r.substitute}]
        return (
            rows,
            ["name", "school_date", "school_class", "course", "teacher", "substitute", "state"],
            "Only scheduled lecture records are included; no scheduled rows means no scheduled teaching, not a missed lecture.",
        )
    if query.report == "Fees":
        fields = [
            "name",
            "custom_daymark_student",
            "customer_name",
            "posting_date",
            "due_date",
            "grand_total",
            "outstanding_amount",
            "is_return",
            "status",
        ]
        return (
            records(
                "Sales Invoice",
                {"custom_daymark_campus": campus, "docstatus": 1, "posting_date": date_filter},
                fields,
                "posting_date, name",
            ),
            fields,
            "Current native balances for invoices issued in this date range, measured when generated. This is not a historical receivable balance. Credit notes are shown separately by is_return.",
        )
    if query.report == "Collections":
        fields = [
            "name",
            "custom_daymark_student",
            "party_name",
            "posting_date",
            "base_received_amount",
            "unallocated_amount",
        ]
        return (
            records(
                "Payment Entry",
                {
                    "custom_daymark_campus": campus,
                    "docstatus": 1,
                    "payment_type": "Receive",
                    "party_type": "Customer",
                    "posting_date": date_filter,
                },
                fields,
                "posting_date, name",
            ),
            fields,
            "Actual posted customer cash/bank receipts, including advances. Supplier payments and credit-note allocations do not increase cash collections.",
        )
    if query.report == "Stock":
        warehouse = frappe.db.get_value("Daymark Campus", campus, "warehouse")
        require(
            warehouse,
            "Configure this campus warehouse before reporting stock.",
            "NOT_CONFIGURED",
            409,
        )
        rows = frappe.db.sql(
            """SELECT item_code, warehouse, SUM(actual_qty) AS quantity,
            SUM(stock_value_difference) AS stock_value FROM `tabStock Ledger Entry`
            WHERE warehouse=%s AND posting_date<=%s AND is_cancelled=0
            GROUP BY item_code,warehouse ORDER BY item_code LIMIT 50001""",
            (warehouse, query.ends_on),
            as_dict=True,
        )
        require(len(rows) <= LIMIT, "Stock report exceeds its row limit.")
        return (
            rows,
            ["item_code", "warehouse", "quantity", "stock_value"],
            "Quantity and valuation from non-cancelled native stock ledger entries through the selected end date. Start date does not limit the opening stock.",
        )
    if query.report == "Payroll":
        rows = []
        for run in records(
            "Daymark Payroll Run",
            {
                "campus": campus,
                "state": ["in", ["Posted", "Paid"]],
                "period": ["between", [str(query.starts_on)[:7], str(query.ends_on)[:7]]],
            },
            ["name", "period", "state", "preview", "accrual_entry", "payment_entry"],
        ):
            for employee in frappe.parse_json(run.preview)["rows"]:
                rows.append(
                    {
                        "run": run.name,
                        "period": run.period,
                        "state": run.state,
                        "employee": employee["employee"],
                        "employee_name": employee["employee_name"],
                        "gross": employee["gross"],
                        "deductions": employee["deductions"],
                        "net": employee["net"],
                        "accrual": run.accrual_entry,
                        "payment": run.payment_entry,
                    }
                )
        return (
            rows,
            [
                "run",
                "period",
                "state",
                "employee",
                "employee_name",
                "gross",
                "deductions",
                "net",
                "accrual",
                "payment",
            ],
            "Approved payroll months touched by the selected range. Prepared/rejected/reversed runs are excluded; Paid requires its native payment journal.",
        )
    if query.report == "Transport":
        rows = []
        for bill in records(
            "Daymark Transport Bill",
            {
                "campus": campus,
                "state": "Posted",
                "period": ["between", [str(query.starts_on)[:7], str(query.ends_on)[:7]]],
            },
            ["name", "student", "period", "invoice", "snapshot"],
        ):
            snapshot = frappe.parse_json(bill.snapshot)
            rows.append(
                {
                    "bill": bill.name,
                    "student": bill.student,
                    "student_name": snapshot["student_name"],
                    "period": bill.period,
                    "invoice": bill.invoice,
                    "amount": snapshot["total"],
                }
            )
        return (
            rows,
            ["bill", "student", "student_name", "period", "invoice", "amount"],
            "Posted student transport invoices. Employee transport is included in native payroll deductions; it is not counted again as student billing.",
        )
    raise ValueError("Unsupported campus report")


def trial_balance(company, query):
    company_scope(company)
    return frappe.db.sql(
        """SELECT account,
        SUM(CASE WHEN posting_date<%s THEN debit-credit ELSE 0 END) AS opening,
        SUM(CASE WHEN posting_date>=%s THEN debit ELSE 0 END) AS debit,
        SUM(CASE WHEN posting_date>=%s THEN credit ELSE 0 END) AS credit,
        SUM(debit-credit) AS closing FROM `tabGL Entry`
        WHERE company=%s AND posting_date<=%s AND is_cancelled=0
        GROUP BY account ORDER BY account LIMIT 50001""",
        (query.starts_on, query.starts_on, query.starts_on, company, query.ends_on),
        as_dict=True,
    )


def build(query):
    accesses = authorize_query(query)
    all_rows, seen_companies = [], set()
    for access in accesses:
        campus = frappe.get_doc("Daymark Campus", access.campus)
        company = campus.company or "Unconfigured"
        currency = (
            frappe.db.get_value("Company", company, "default_currency")
            if campus.company
            else campus.currency
        )
        if query.report == "Trial Balance":
            require(campus.company, "Configure the legal company first.", "NOT_CONFIGURED", 409)
            if company in seen_companies:
                continue
            seen_companies.add(company)
            rows = trial_balance(company, query)
            columns = ["account", "opening", "debit", "credit", "closing"]
            note = "Full legal-company native trial balance, including non-Daymark upstream entries. Requires finance access to every campus in that company; each company is included once."
            campus_label = "All company campuses"
        else:
            rows, columns, note = campus_rows(access, query)
            campus_label = campus.campus_name
        all_rows.extend(
            {
                "campus": campus_label,
                "campus_id": access.campus if query.report != "Trial Balance" else "",
                "company": company,
                "currency": currency,
                **dict(row),
            }
            for row in rows
        )
        require(
            len(all_rows) <= LIMIT,
            "This report exceeds 50,000 rows. Narrow its date/campus filters.",
        )
    money_columns = {
        "Fees": ["grand_total", "outstanding_amount"],
        "Collections": ["base_received_amount"],
        "Stock": ["stock_value"],
        "Payroll": ["gross", "deductions", "net"],
        "Transport": ["amount"],
        "Trial Balance": ["opening", "debit", "credit", "closing"],
    }.get(query.report, [])
    company_totals = {}
    for row in all_rows:
        key = (row["company"], row["currency"])
        total = company_totals.setdefault(key, {column: Decimal(0) for column in money_columns})
        for column in money_columns:
            total[column] += money(row[column])
            row[column] = str(money(row[column]))
    return {
        "columns": ["campus", "campus_id", "company", "currency"] + columns,
        "rows": all_rows,
        "note": note,
        "state_counts": dict(Counter(r.get("state", "Recorded") for r in all_rows)),
        "company_totals": [
            {"company": key[0], "currency": key[1], **{k: str(v) for k, v in values.items()}}
            for key, values in company_totals.items()
        ],
        "generated_at": str(now_datetime()),
        "row_count": len(all_rows),
    }
