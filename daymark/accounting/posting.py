import frappe

from daymark.accounting.policies import account_for
from daymark.core.documents import save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import scoped_student
from daymark.integrations.erpnext import reconciliation as erp
from daymark.integrations.erpnext.finance import account_read_scope, ensure_open_period


def student_document(access, config, student, doctype, name):
    require(
        frappe.db.exists(
            doctype,
            {
                "name": name,
                "company": config.company,
                "custom_daymark_campus": access.campus,
                "custom_daymark_student": student.name,
                "docstatus": 1,
            },
        ),
        "This student's posted record is unavailable.",
        "NOT_FOUND",
        404,
    )
    frappe.db.sql(f"SELECT name FROM `tab{doctype}` WHERE name=%s FOR UPDATE", name)
    doc = frappe.get_doc(doctype, name)
    require(
        doc.get("customer", doc.get("party")) == student.customer,
        "The payer does not match this student account.",
        "FORBIDDEN",
        403,
    )
    ensure_open_period(config.company, doc.posting_date)
    return doc


def validate_entry(access, config, policy, data, *, create_account=True):
    ensure_open_period(config.company, data.posting_date)
    allowed = frappe.parse_json(policy.journal_accounts)
    if data.kind == "Journal":
        for row in data.lines:
            require(
                row.account in allowed, "This account is not allowed by the current journal policy."
            )
            account_for(config, row.account)
    if data.kind == "Expense":
        require(data.account in allowed, "The expense account is not in the approved policy.")
        account_for(config, data.account, expense=True)
    if data.kind == "Opening":
        require(
            policy.opening_account,
            "Configure the opening-balance clearing account first.",
            "NOT_CONFIGURED",
            409,
        )
        account_for(config, policy.opening_account, opening=True)
    student = (
        scoped_student(access, data.student, create_account=create_account)
        if data.student
        else None
    )
    source = None
    if data.kind in {"AdvanceRefund", "CreditRefund"}:
        doctype = "Payment Entry" if data.kind == "AdvanceRefund" else "Sales Invoice"
        source = student_document(access, config, student, doctype, data.source_document)
        if data.kind == "AdvanceRefund":
            require(
                source.payment_type == "Receive"
                and source.party_type == "Customer"
                and source.paid_from == config.receivable_account,
                "Choose an unallocated student receipt.",
            )
            require(
                data.amount <= money(source.unallocated_amount),
                "The refund exceeds the remaining advance.",
                "CONFLICT",
                409,
            )
        else:
            require(
                source.is_return and source.update_outstanding_for_self,
                "Choose a credit note with its own available balance.",
            )
            require(
                data.amount <= -money(source.outstanding_amount),
                "The refund exceeds the remaining credit.",
                "CONFLICT",
                409,
            )
    if data.kind == "Reverse":
        require(
            frappe.db.exists(
                "Daymark Finance Request",
                {"name": data.source_document, "campus": access.campus, "state": "Posted"},
            ),
            "This posted accounting request is unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Finance Request` WHERE name=%s FOR UPDATE",
            data.source_document,
        )
        source = frappe.get_doc("Daymark Finance Request", data.source_document)
        require(
            source.state == "Posted" and source.kind != "Reverse",
            "This entry has already been reversed.",
            "CONFLICT",
            409,
        )
        original = frappe.get_doc(source.document_type, source.document_name)
        require(
            original.docstatus == 1
            and original.company == config.company
            and original.custom_daymark_campus == access.campus,
            "The source posting is no longer available.",
            "CONFLICT",
            409,
        )
        ensure_open_period(config.company, original.posting_date)
    return student, source


def cash_account(config, data):
    name = config.cash_account if data.method == "Cash" else config.bank_account
    require(name, "Configure the selected cash or bank account first.", "NOT_CONFIGURED", 409)
    account_for(config, name)
    if data.method == "Bank":
        # Serializes identical bank references across independently submitted requests.
        frappe.db.sql("SELECT name FROM `tabAccount` WHERE name=%s FOR UPDATE", name)
        require(
            not frappe.db.exists(
                "Journal Entry",
                {"company": config.company, "cheque_no": data.payment_reference, "docstatus": 1},
            )
            and not frappe.db.exists(
                "Payment Entry",
                {"company": config.company, "reference_no": data.payment_reference, "docstatus": 1},
            ),
            "This bank reference already has a posted entry. Review the original transaction.",
            "CONFLICT",
            409,
        )
    return name


def journal_line(config, account, amount, debit=True, **kwargs):
    return {
        "account": account,
        "account_currency": "PKR",
        "exchange_rate": 1,
        "cost_center": config.cost_center,
        "debit_in_account_currency" if debit else "credit_in_account_currency": float(amount),
        **kwargs,
    }


def post_request(access, config, policy, data):
    student, source = validate_entry(access, config, policy, data)
    if data.kind == "Opening":
        return erp.opening_invoice(config, student, data, policy.opening_account)
    if data.kind == "Reverse":
        original = frappe.get_doc(source.document_type, source.document_name)
        # Native cancellation removes linked payment allocations and reverses the ledger.
        with account_read_scope(
            access.campus,
            config.company,
            [original.name] if original.doctype == "Sales Invoice" else [],
            student.customer if student else None,
        ):
            original.flags.ignore_permissions = True
            original.cancel()
        source.state = "Reversed"
        source.revision += 1
        save_owned(source)
        return original
    if data.kind == "Journal":
        rows = [
            journal_line(config, row.account, row.debit or row.credit, bool(row.debit))
            for row in data.lines
        ]
    else:
        payment_account = cash_account(config, data)
        party = {"party_type": "Customer", "party": student.customer} if student else {}
        reference = (
            {"reference_type": "Sales Invoice", "reference_name": source.name}
            if data.kind == "CreditRefund"
            else {}
        )
        rows = [
            journal_line(
                config,
                data.account if data.kind == "Expense" else config.receivable_account,
                data.amount,
                **party,
                **reference,
            ),
            journal_line(config, payment_account, data.amount, False),
        ]
    values = {
        "doctype": "Journal Entry",
        "voucher_type": "Journal Entry",
        "posting_date": data.posting_date,
        "user_remark": data.reason + " · " + data.source_reference,
        "cheque_no": data.payment_reference or None,
        "cheque_date": data.posting_date if data.payment_reference else None,
        "accounts": rows,
    }
    doc = erp.post(
        config,
        values,
        student=student,
        invoices=[source.name] if data.kind == "CreditRefund" else [],
    )
    if data.kind == "AdvanceRefund":
        erp.allocate_advance(config, student, source, doc, data.amount)
    return doc
