"""Original-date opening receivables through the normal independent approvals."""

import frappe

from daymark.accounting.policies import policy_for
from daymark.accounting.posting import validate_entry
from daymark.accounting.schemas import DecisionCommand, RequestCommand, RequestPayload
from daymark.accounting.services import create, decide
from daymark.core.commands import stable_id
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import settings_for


def entry(values):
    return RequestPayload(
        kind="Opening", **{k: v for k, v in values.items() if k not in {"external_id", "campus"}}
    )


def validate(access, values):
    payload = entry(values)
    validate_entry(
        access,
        settings_for(access.campus),
        policy_for(access.campus),
        payload,
        create_account=False,
    )
    key = stable_id(access.campus, "Opening", payload.source_reference.strip().casefold())
    require(
        not frappe.db.exists("Daymark Finance Request", {"source_key": key}),
        "This opening source reference already has an accounting request.",
        "CONFLICT",
        409,
    )


def approve_batch(access, batch):
    require(
        access.user != batch.requested_by,
        "A different authorized owner or principal must approve opening balances.",
        "FORBIDDEN",
        403,
    )
    policy = policy_for(access.campus)
    require(
        policy.name == batch.policy_reference,
        "Accounting policy changed. Create a new dry review.",
        "CONFLICT",
        409,
    )
    rows = frappe.get_all(
        "Daymark Import Row",
        filters={"batch": batch.name, "state": ["!=", "Rejected"]},
        pluck="normalized_data",
    )
    total = sum((money(frappe.parse_json(row)["amount"]) for row in rows), money(0))
    require(
        "Owner" in access.roles or total <= money(policy.principal_limit),
        "The full opening batch exceeds the principal approval limit. An independent owner must approve it.",
        "FORBIDDEN",
        403,
    )


def accept(access, batch, values, key):
    # The reviewed batch authorizes these exact source rows; both identities are
    # checked again by the worker and native accounting approval service.
    reviewer = frappe.session.user
    try:
        frappe.set_user(batch.requested_by)
        requested = create(
            RequestCommand(
                campus=access.campus, idempotency_key="import-opening:" + key, entry=entry(values)
            )
        )
        frappe.set_user(reviewer)
        posted = decide(
            DecisionCommand(
                campus=access.campus,
                idempotency_key="import-opening-approve:" + key,
                request=requested["request"],
                revision=1,
                decision="Approve",
                reason="Approved opening-balance import " + batch.name,
            )
        )
        return posted["document"]
    finally:
        frappe.set_user(reviewer)
