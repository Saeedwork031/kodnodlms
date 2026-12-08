import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.fees.policies import assign_plan
from daymark.fees.schemas import PlanCommand


def on_date(campus, day):
    names = frappe.get_all(
        "Daymark Admission Policy",
        filters={"campus": campus, "effective_from": ["<=", day]},
        pluck="name",
        order_by="effective_from desc, version desc",
        limit=1,
    )
    return frappe.get_doc("Daymark Admission Policy", names[0]) if names else None


def configure(data):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner")

    def action():
        frappe.db.sql("SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", data.campus)
        versions = frappe.get_all(
            "Daymark Admission Policy", filters={"campus": data.campus}, pluck="version"
        )
        version = max(versions, default=0)
        require(
            version == data.expected_version,
            "This admission policy changed. Reload before approving.",
            "CONFLICT",
            409,
        )
        require(
            data.effective_from >= getdate(today()),
            "Admission policy changes take effect today or later; historical approvals are retained.",
        )
        doc = insert_owned(
            "Daymark Admission Policy",
            {
                "campus": data.campus,
                "version": version + 1,
                "effective_from": data.effective_from,
                "fee_plan_mode": data.fee_plan_mode,
                # Documents are optional for admission. Keep the legacy field
                # readable for historical policies, but never add a new gate.
                "required_documents": frappe.as_json([]),
                "approved_by": access.user,
                "reason": data.reason,
            },
        )
        audit(
            access,
            "admission.policy_approved",
            doc.doctype,
            doc.name,
            {"reason": data.reason, "version": doc.version},
        )
        return {"policy": doc.name, "version": doc.version}

    return execute(
        access, "admission.policy", data.idempotency_key, data.model_dump(mode="json"), action
    )


def validate_application(access, doc):
    if doc.kind == "Existing":
        return None
    # The product's document-optional rule also covers pending applications
    # created under an older policy. Retain fee rules at the joining date and
    # historical policy/document records; do not manufacture a document waiver.
    return on_date(access.campus, doc.joining_date)


def assign_admission_plan(access, doc, policy, decision):
    if not policy or policy.fee_plan_mode != "Automatic class policy":
        require(
            not decision.discount_percent and decision.discount_kind == "Manual",
            "Concessions require an approved fee plan. Use the fee-plan review workflow.",
        )
        return None
    require_roles(access, "Owner", "Principal")
    candidates = frappe.get_all(
        "Daymark Fee Policy",
        filters={
            "campus": doc.campus,
            "school_class": doc.school_class,
            "state": "Approved",
            "effective_from": ["<=", doc.joining_date],
        },
        fields=["name", "effective_to"],
    )
    policies = [
        r.name
        for r in candidates
        if not r.effective_to or getdate(r.effective_to) >= getdate(doc.joining_date)
    ]
    require(
        len(policies) == 1,
        "Approve exactly one fee policy covering this class and joining date first.",
        "NOT_CONFIGURED",
        409,
    )
    return assign_plan(
        PlanCommand(
            campus=doc.campus,
            idempotency_key="admission-plan:" + doc.name,
            student=doc.student,
            policy=policies[0],
            effective_from=doc.joining_date,
            existing_student=False,
            discount_kind=decision.discount_kind,
            discount_percent=decision.discount_percent,
            discount_reason=decision.discount_reason,
            sibling=decision.sibling,
            staff_parent=decision.staff_parent,
        )
    )["plan"]
