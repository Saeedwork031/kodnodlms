import frappe

from daymark.core.commands import audit, enqueue, execute, stable_id
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import scoped_student, settings_for
from daymark.integrations.erpnext import finance as erp

POSTERS = ("Owner", "Principal", "Accountant")


def create_invoice(data):
    access = authorize(data.campus, "fees")
    require_roles(access, *POSTERS)

    def action():
        settings = settings_for(access.campus)
        frappe.db.sql("SELECT name FROM `tabStudent` WHERE name=%s FOR UPDATE", data.student)
        student = scoped_student(access, data.student, create_account=True)
        charge_key = stable_id(access.campus, data.student, "manual", data.charge_reference)
        require(
            not frappe.db.exists("Daymark Billing Charge", {"charge_key": charge_key}),
            "This charge reference has already been billed for this student.",
            "CONFLICT",
            409,
        )
        item = erp.service_item(access.campus, data.label)
        invoice = erp.invoice(
            settings,
            student,
            data.posting_date,
            data.due_date,
            [{"item": item, "net": data.amount}],
            data.label,
        )
        insert_owned(
            "Daymark Billing Charge",
            {
                "campus": access.campus,
                "student": student.name,
                "charge_key": charge_key,
                "invoice": invoice.name,
                "period": str(data.posting_date)[:7],
                "calculation": frappe.as_json(
                    {
                        "label": data.label,
                        "amount": str(data.amount),
                        "source": "authorized one-time charge",
                        "reference": data.charge_reference,
                    }
                ),
            },
        )
        audit(
            access,
            "fee.invoiced",
            invoice.doctype,
            invoice.name,
            {"student": student.name, "amount": str(money(invoice.grand_total))},
        )
        return invoice_detail(access, invoice.name)

    return execute(
        access, "fee.invoice", data.idempotency_key, data.model_dump(mode="json"), action
    )


def collect_payment(data):
    access = authorize(data.campus, "fees")

    def action():
        settings = settings_for(access.campus)
        frappe.db.sql("SELECT name FROM `tabStudent` WHERE name=%s FOR UPDATE", data.student)
        student = scoped_student(access, data.student, create_account=True)
        invoice = None
        if data.invoice:
            invoice_detail(access, data.invoice)
            frappe.db.sql(
                "SELECT name FROM `tabSales Invoice` WHERE name=%s FOR UPDATE", data.invoice
            )
            invoice = frappe.get_doc("Sales Invoice", data.invoice)
            require(
                invoice.custom_daymark_student == student.name
                and invoice.customer == student.customer
                and invoice.company == settings.company,
                "The invoice is not for this student.",
                "FORBIDDEN",
                403,
            )
        account = settings.cash_account if data.method == "Cash" else settings.bank_account
        require(
            account,
            "Configure the bank account before recording a bank receipt.",
            "NOT_CONFIGURED",
            409,
        )
        if data.method == "Bank":
            require(data.reference, "Enter the bank transaction reference.")
            require(
                not frappe.db.exists(
                    "Payment Entry",
                    {
                        "company": settings.company,
                        "paid_to": account,
                        "reference_no": data.reference,
                        "docstatus": 1,
                    },
                ),
                "This bank transaction has already been recorded.",
                "CONFLICT",
                409,
            )
        receipt = erp.receipt(
            settings, student, data.amount, data.posting_date, account, invoice, data.reference
        )
        due = (
            money(frappe.db.get_value("Sales Invoice", data.invoice, "outstanding_amount"))
            if data.invoice
            else None
        )
        audit(
            access,
            "payment.received",
            receipt.doctype,
            receipt.name,
            {
                "student": student.name,
                "invoice": data.invoice,
                "amount": str(data.amount),
                "due": str(due),
            },
        )
        enqueue(
            access,
            "payment.received",
            f"receipt:{receipt.name}",
            {
                "recipients": [access.user],
                "required_roles": ["Owner", "Principal", "Cashier", "Accountant"],
                "title": "Payment recorded",
                "body": f"PKR {data.amount:,.2f} · {student.student_name}",
                "route": "/fees",
            },
        )
        from daymark.notifications.events import guardians

        enqueue(
            access,
            "payment.received",
            f"guardian-receipt:{receipt.name}",
            {
                "recipients": guardians(access.campus, student.name),
                "student": student.name,
                "required_roles": ["Guardian"],
                "title": "Payment recorded",
                "body": f"PKR {data.amount:,.2f} received. Open your child's account for the receipt and current balance.",
                "route": "/portal",
            },
        )
        return {
            "receipt": receipt.name,
            "amount": str(money(receipt.paid_amount)),
            "outstanding": str(due) if due is not None else None,
            "student": student.name,
            "unallocated": str(money(receipt.unallocated_amount)),
        }

    return execute(
        access, "payment.collect", data.idempotency_key, data.model_dump(mode="json"), action
    )


def invoice_detail(access, name):
    row = frappe.db.get_value(
        "Sales Invoice",
        {"name": name, "custom_daymark_campus": access.campus},
        [
            "name",
            "customer",
            "customer_name",
            "custom_daymark_student",
            "posting_date",
            "due_date",
            "grand_total",
            "outstanding_amount",
            "docstatus",
            "is_return",
            "company",
            "status",
        ],
        as_dict=True,
    )
    require(row, "This invoice is unavailable.", "NOT_FOUND", 404)
    return row


def reverse(data):
    access = authorize(data.campus, "fees")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        require(
            frappe.db.exists(
                data.document_type,
                {"name": data.document_name, "custom_daymark_campus": access.campus},
            ),
            "This record is unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc(data.document_type, data.document_name)
        if frappe.db.exists("DocType", "Daymark Finance Request"):
            require(
                not frappe.db.exists(
                    "Daymark Finance Request",
                    {
                        "campus": access.campus,
                        "document_type": doc.doctype,
                        "document_name": doc.name,
                        "state": "Posted",
                    },
                ),
                "Request an approved reversal from Accounting for this posting.",
                "CONFLICT",
                409,
            )
            if doc.doctype == "Payment Entry":
                refunds = frappe.get_all(
                    "Daymark Finance Request",
                    filters={
                        "campus": access.campus,
                        "kind": "AdvanceRefund",
                        "state": "Posted",
                        "student": doc.custom_daymark_student,
                    },
                    fields=["payload"],
                )
                require(
                    not any(
                        frappe.parse_json(row.payload).get("source_document") == doc.name
                        for row in refunds
                    ),
                    "Reverse the approved advance refunds before cancelling this receipt.",
                    "CONFLICT",
                    409,
                )
        if data.document_type == "Sales Invoice" and frappe.db.exists(
            "DocType", "Daymark Transport Bill"
        ):
            require(
                not frappe.db.exists(
                    "Daymark Transport Bill", {"invoice": doc.name, "state": "Posted"}
                ),
                "Reverse this invoice from Transport billing so its charge history remains consistent.",
                "CONFLICT",
                409,
            )
        require(doc.docstatus == 1, "Only a posted record can be reversed.", "CONFLICT", 409)
        erp.ensure_open_period(doc.company, doc.posting_date)
        doc.flags.ignore_permissions = True
        doc.cancel()
        audit(access, "finance.reversed", doc.doctype, doc.name, {"reason": data.reason})
        return {"name": doc.name, "state": "Cancelled"}

    return execute(
        access, "finance.reverse", data.idempotency_key, data.model_dump(mode="json"), action
    )
