import frappe
from frappe.utils import add_days, get_datetime, now_datetime

from daymark.accounting.policies import policy_for
from daymark.accounting.posting import post_request, student_document, validate_entry
from daymark.accounting.schemas import RequestPayload
from daymark.core.commands import audit, enqueue, execute, stable_id
from daymark.core.context import active_roles, authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import scoped_student, settings_for
from daymark.integrations.erpnext.reconciliation import allocate_advance


def create(data):
    access = authorize(data.campus, "accounting")

    def action():
        config, policy = settings_for(access.campus), policy_for(access.campus)
        _, source = validate_entry(access, config, policy, data.entry)
        entry = (
            data.entry.model_copy(update={"amount": money(source.amount)})
            if data.entry.kind == "Reverse"
            else data.entry
        )
        key = stable_id(access.campus, entry.kind, entry.source_reference.strip().casefold())
        require(
            not frappe.db.exists("Daymark Finance Request", {"source_key": key}),
            "This source reference already has an accounting request. Open its history.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Finance Request",
            {
                "campus": access.campus,
                "kind": entry.kind,
                "source_key": key,
                "source_reference": entry.source_reference,
                "payload": frappe.as_json(entry.model_dump(mode="json")),
                "student": entry.student,
                "amount": str(entry.amount),
                "state": "Pending",
                "revision": 1,
                "policy": policy.name,
                "requested_by": access.user,
                "expires_at": add_days(now_datetime(), policy.approval_days),
            },
        )
        audit(
            access,
            "accounting.requested",
            doc.doctype,
            doc.name,
            {"kind": doc.kind, "amount": str(data.entry.amount)},
        )
        recipients = frappe.get_all(
            "Daymark Campus Membership",
            filters={
                "campus": access.campus,
                "active": 1,
                "school_role": ["in", ["Owner", "Principal"]],
                "user": ["!=", access.user],
            },
            pluck="user",
        )
        enqueue(
            access,
            "accounting.requested",
            "finance-request:" + doc.name,
            {
                "recipients": sorted(set(recipients)),
                "title": "Accounting approval requested",
                "body": f"{doc.kind} · PKR {data.entry.amount:,.2f}",
                "route": "/accounting",
            },
        )
        return {"request": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access, "accounting.request", data.idempotency_key, data.model_dump(mode="json"), action
    )


def decide(data):
    access = authorize(data.campus, "accounting")
    require_roles(access, "Owner", "Principal")

    def action():
        require(
            frappe.db.exists(
                "Daymark Finance Request", {"name": data.request, "campus": access.campus}
            ),
            "This request is unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Finance Request` WHERE name=%s FOR UPDATE", data.request
        )
        doc = frappe.get_doc("Daymark Finance Request", data.request)
        require(
            doc.state == "Pending" and doc.revision == data.revision,
            "This request changed. Reload before deciding.",
            "CONFLICT",
            409,
        )
        require(
            doc.requested_by != access.user,
            "Another authorized person must approve or reject this request.",
            "FORBIDDEN",
            403,
        )
        if data.decision == "Approve":
            require(
                get_datetime(doc.expires_at) >= now_datetime(),
                "This approval has expired. Reject it and create a reviewed request with a new reference.",
                "CONFLICT",
                409,
            )
            require(
                bool(
                    active_roles(doc.requested_by, access.campus)
                    & {"Owner", "Principal", "Accountant"}
                )
                and frappe.db.get_value("User", doc.requested_by, "enabled"),
                "The requester's accounting access has been removed.",
                "FORBIDDEN",
                403,
            )
            policy = policy_for(access.campus)
            require(
                doc.policy == policy.name,
                "Accounting policy changed. Reject and resubmit against the current policy.",
                "CONFLICT",
                409,
            )
            require(
                "Owner" in access.roles or money(doc.amount) <= money(policy.principal_limit),
                "This amount requires an independent owner approval.",
                "FORBIDDEN",
                403,
            )
            native = post_request(
                access,
                settings_for(access.campus),
                policy,
                RequestPayload.model_validate(frappe.parse_json(doc.payload)),
            )
            doc.state, doc.document_type, doc.document_name = "Posted", native.doctype, native.name
            doc.result = frappe.as_json(
                {
                    "document_type": native.doctype,
                    "document": native.name,
                    "docstatus": native.docstatus,
                }
            )
        else:
            doc.state = "Rejected"
        doc.approved_by, doc.decision_reason = access.user, data.reason
        doc.revision += 1
        save_owned(doc)
        audit(
            access,
            "accounting." + doc.state.lower(),
            doc.doctype,
            doc.name,
            {"reason": data.reason, "document": doc.document_name, "requester": doc.requested_by},
        )
        return {
            "request": doc.name,
            "state": doc.state,
            "revision": doc.revision,
            "document_type": doc.document_type,
            "document": doc.document_name,
        }

    return execute(
        access, "accounting.decide", data.idempotency_key, data.model_dump(mode="json"), action
    )


def allocate(data):
    access = authorize(data.campus, "accounting")

    def action():
        config = settings_for(access.campus)
        student = scoped_student(access, data.student)
        # Acquire the receipt first consistently; refund and allocation serialize on it.
        payment = student_document(access, config, student, "Payment Entry", data.receipt)
        invoice = student_document(access, config, student, "Sales Invoice", data.invoice)
        require(
            payment.payment_type == "Receive"
            and payment.party_type == "Customer"
            and payment.paid_from == config.receivable_account
            and not invoice.is_return,
            "Choose an advance receipt and an unpaid invoice.",
        )
        require(
            data.amount <= money(payment.unallocated_amount)
            and data.amount <= money(invoice.outstanding_amount),
            "This amount exceeds the available advance or invoice balance.",
            "CONFLICT",
            409,
        )
        allocate_advance(config, student, payment, invoice, data.amount)
        result = {
            "receipt": payment.name,
            "invoice": invoice.name,
            "unallocated": str(
                money(frappe.db.get_value("Payment Entry", payment.name, "unallocated_amount"))
            ),
            "outstanding": str(
                money(frappe.db.get_value("Sales Invoice", invoice.name, "outstanding_amount"))
            ),
        }
        audit(
            access,
            "advance.allocated",
            payment.doctype,
            payment.name,
            {**result, "amount": str(data.amount), "reason": data.reason},
        )
        return result

    return execute(
        access, "accounting.allocate", data.idempotency_key, data.model_dump(mode="json"), action
    )
