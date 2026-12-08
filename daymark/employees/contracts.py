import frappe
from frappe.utils import getdate

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.employees.policies import profile, require_open_period


def validate(record, data, exclude=None):
    joining = getdate(frappe.db.get_value("Employee", record.employee, "date_of_joining"))
    start = getdate(data.effective_from)
    require(start >= joining, "A contract cannot begin before employment.")
    require(
        not data.effective_to or getdate(data.effective_to) >= start,
        "Contract end must follow its start.",
    )
    require(
        not record.exit_date or start <= getdate(record.exit_date),
        "A contract cannot begin after employment ends.",
    )
    require(
        not data.probation_until or getdate(data.probation_until) >= start,
        "Probation cannot end before the contract begins.",
    )
    require(
        not data.probation_until
        or not data.effective_to
        or getdate(data.probation_until) <= getdate(data.effective_to),
        "Probation must end within the contract.",
    )
    require_open_period(record.campus, start, "2199-12-31")
    prior = frappe.get_all(
        "Daymark Contract",
        filters={"employee": record.employee, "state": "Approved"},
        fields=["name", "kind", "effective_from", "effective_to", "probation_until"],
        order_by="effective_from desc",
    )
    prior = [row for row in prior if row.name != exclude]
    if data.kind == "Initial":
        require(
            not prior,
            "An approved contract already exists. Propose a revision or confirmation.",
            "CONFLICT",
            409,
        )
    else:
        require(prior, "Approve an initial contract first.")
        require(
            start > getdate(prior[0].effective_from),
            "Contract changes must follow the latest approved effective date.",
            "CONFLICT",
            409,
        )
    if data.kind == "Confirmation":
        require(
            not any(row.kind == "Confirmation" for row in prior),
            "Confirmation is already approved.",
            "CONFLICT",
            409,
        )
        probation = next((row.probation_until for row in prior if row.probation_until), None)
        require(
            not probation or start > getdate(probation),
            "Confirmation must follow the approved probation period.",
        )
    require(
        not frappe.db.exists(
            "Daymark Contract",
            {
                "employee": record.employee,
                "effective_from": start,
                "state": ["in", ["Pending", "Approved"]],
                "name": ["!=", exclude or ""],
            },
        ),
        "A contract change already uses this effective date.",
        "CONFLICT",
        409,
    )


def propose(data):
    access = authorize(data.campus, "people")

    def action():
        record = profile(access.campus, data.employee, lock=True)
        validate(record, data)
        doc = insert_owned(
            "Daymark Contract",
            data.model_dump(exclude={"idempotency_key"}, mode="json")
            | {"state": "Pending", "revision": 1, "proposed_by": access.user},
        )
        audit(access, "contract.proposed", doc.doctype, doc.name)
        from daymark.notifications.events import role_event

        role_event(
            access,
            "contract.proposed",
            f"contract-request:{doc.name}",
            {"Owner", "Principal"},
            "Employee contract approval requested",
            "/employees/" + doc.employee,
            [access.user, record.user],
        )
        return {"contract": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access, "contract.propose", data.idempotency_key, data.model_dump(mode="json"), action
    )


def review(data):
    access = authorize(data.campus, "people")
    require_roles(access, "Owner", "Principal")

    def action():
        require(
            frappe.db.exists("Daymark Contract", {"name": data.contract, "campus": access.campus}),
            "Contract unavailable.",
            "NOT_FOUND",
            404,
        )
        employee = frappe.db.get_value("Daymark Contract", data.contract, "employee")
        record = profile(access.campus, employee, lock=True)
        doc = frappe.get_doc("Daymark Contract", data.contract)
        require(
            doc.state == "Pending" and doc.revision == data.expected_revision,
            "Contract changed. Reload before reviewing.",
            "CONFLICT",
            409,
        )
        require(
            access.user not in {doc.proposed_by, record.user},
            "Another owner or principal must review this contract.",
            "FORBIDDEN",
            403,
        )
        if data.action == "Approve":
            validate(record, doc, doc.name)
        doc.state = "Approved" if data.action == "Approve" else "Rejected"
        doc.revision += 1
        doc.approved_by = access.user
        save_owned(doc)
        audit(
            access,
            "contract." + doc.state.lower(),
            doc.doctype,
            doc.name,
            {"reason": data.reason, "effective_from": str(doc.effective_from)},
        )
        return {"contract": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access, "contract.review", data.idempotency_key, data.model_dump(mode="json"), action
    )
