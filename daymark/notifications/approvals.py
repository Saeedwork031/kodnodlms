"""Scoped read model only. Decisions still run in each owning domain."""

import frappe
from frappe.utils import get_datetime, now_datetime


def pending(access):
    tasks = []

    def include(doctype, states, kind, route, proposer=None, filters=None, fields=None):
        rows = frappe.get_all(
            doctype,
            filters={"campus": access.campus, "state": ["in", states], **(filters or {})},
            fields=[
                "name",
                "state",
                "creation",
                *(fields or []),
                *([proposer] if proposer else []),
            ],
            order_by="creation asc",
            limit=100,
        )
        for row in rows:
            if proposer and row.get(proposer) == access.user:
                continue
            tasks.append(
                {
                    "kind": kind,
                    "record": row.name,
                    "state": row.state,
                    "created_at": row.creation,
                    "route": route(row),
                    "expires_at": row.get("expires_at"),
                    "expired": bool(
                        row.get("expires_at") and get_datetime(row.expires_at) < now_datetime()
                    ),
                }
            )

    if access.roles & {"Owner", "Principal"}:
        include("Daymark Admission", ["Applied"], "Admission", lambda r: "/students/admissions")
        include(
            "Daymark Purchase Request",
            ["Pending"],
            "Purchase",
            lambda r: "/purchasing/" + r.name,
            "requested_by",
        )
        include(
            "Daymark Contract",
            ["Pending"],
            "Employee contract",
            lambda r: "/employees/" + r.employee,
            "proposed_by",
            fields=["employee"],
        )
        include(
            "Daymark Payroll Run",
            ["Prepared"],
            "Payroll",
            lambda r: "/payroll/" + r.name,
            "prepared_by",
        )
        include(
            "Daymark Transport Fare",
            ["Pending"],
            "Transport fare",
            lambda r: "/transport",
            "requested_by",
        )
        include(
            "Daymark Finance Request",
            ["Pending"],
            "Accounting",
            lambda r: "/accounting/" + r.name,
            "requested_by",
            fields=["expires_at"],
        )
    include(
        "Daymark Leave Request",
        ["Pending"],
        "Manager leave approval",
        lambda r: "/leave",
        "requested_by",
        filters={"manager": access.user},
    )
    if access.roles & {"Owner", "Principal", "HR"}:
        include(
            "Daymark Leave Request",
            ["Manager Approved"],
            "HR leave validation",
            lambda r: "/leave",
            "requested_by",
            filters={"manager_approved_by": ["!=", access.user]},
        )
    if access.roles & {"Owner", "Principal", "Admissions"}:
        include(
            "Daymark Followup",
            ["Open"],
            "Document follow-up",
            lambda r: "/students/admissions",
            filters={"assigned_to": access.user},
        )
    return sorted(tasks, key=lambda row: str(row["created_at"]))
