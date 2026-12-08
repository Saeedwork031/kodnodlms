"""Independently reviewed effective-date correction, retaining original posted history.

This workflow explicitly retains posted dues. Financial cancellations/refunds use
their existing native workflows; no school proration or refund rule is inferred.
"""

from datetime import timedelta

import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute, fingerprint
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require


def authority(campus):
    access = authorize(campus, "students")
    require_roles(access, "Owner", "Principal")
    return access


def snapshot(campus, student, effective_date):
    day = getdate(effective_date)
    require(
        day < getdate(today()), "Use the ordinary enrollment change for today or a future date."
    )
    rows = frappe.get_all(
        "Daymark Enrollment",
        filters={"student": student},
        fields=["name", "campus", "school_class", "start_date", "end_date"],
        order_by="start_date, name",
    )
    current = [r for r in rows if r.campus == campus and not r.end_date]
    require(current, "This student's open enrollment is unavailable.", "NOT_FOUND", 404)
    require(
        len(current) == 1
        and getdate(current[0].start_date) < day
        and not any(
            r.name != current[0].name and (not r.end_date or getdate(r.end_date) >= day)
            for r in rows
        ),
        "Resolve overlapping or future enrollments before requesting a historical exit.",
        "CONFLICT",
        409,
    )
    invoices = frappe.get_all(
        "Sales Invoice",
        filters={
            "custom_daymark_campus": campus,
            "custom_daymark_student": student,
            "docstatus": ["in", [1, 2]],
        },
        fields=[
            "name",
            "posting_date",
            "grand_total",
            "outstanding_amount",
            "docstatus",
            "modified",
        ],
        order_by="name",
    )
    plans = frappe.get_all(
        "Daymark Fee Plan",
        filters={"campus": campus, "student": student},
        fields=["name", "effective_from", "effective_to", "revision", "modified"],
        order_by="name",
    )
    attendance = frappe.db.sql(
        """SELECT r.name, r.school_date, r.revision FROM `tabDaymark Register` r
        JOIN `tabDaymark Register Entry` e ON e.parent=r.name WHERE r.campus=%s AND e.student=%s
        AND r.school_date>=%s AND r.state='Submitted' ORDER BY r.name""",
        (campus, student, day),
        as_dict=True,
    )
    riders = frappe.get_all(
        "Daymark Rider Assignment",
        filters={
            "campus": campus,
            "student": student,
            "rider_kind": "Student",
            "state": "Active",
            "to_date": [">=", day],
        },
        fields=["name", "from_date", "to_date", "revision"],
        order_by="name",
    )
    cards = frappe.get_all(
        "Daymark Report Card",
        filters={"campus": campus, "student": student},
        pluck="name",
        order_by="name",
    )
    result = {
        "student": student,
        "effective_date": str(day),
        "enrollment": dict(current[0]),
        "invoices": invoices,
        "fee_plans": plans,
        "retained_attendance": attendance,
        "report_cards": cards,
        "riders": riders,
        "billing_decision": "Retain posted dues; no automatic refund or recalculation",
    }
    # Canonical dates/decimals keep the stored review identical to the preview.
    return frappe.parse_json(frappe.as_json(result))


def preview(campus, student, effective_date):
    authority(campus)
    result = snapshot(campus, student, effective_date)
    return {**result, "fingerprint": fingerprint(result)}


def lock(campus, student):
    frappe.db.sql("SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", campus)
    frappe.db.sql("SELECT name FROM `tabStudent` WHERE name=%s FOR UPDATE", student)
    classes = frappe.get_all(
        "Daymark Enrollment", filters={"campus": campus, "student": student}, pluck="school_class"
    )
    for school_class in sorted(set(classes)):
        frappe.db.sql("SELECT name FROM `tabDaymark Class` WHERE name=%s FOR UPDATE", school_class)
    frappe.db.sql(
        "SELECT name FROM `tabSales Invoice` WHERE custom_daymark_campus=%s AND custom_daymark_student=%s ORDER BY name FOR UPDATE",
        (campus, student),
    )


def request(data):
    access = authority(data.campus)

    def action():
        lock(access.campus, data.student)
        values = snapshot(access.campus, data.student, data.effective_date)
        require(
            fingerprint(values) == data.preview_fingerprint,
            "Records changed. Review a fresh exit preview.",
            "CONFLICT",
            409,
        )
        require(
            not frappe.db.exists(
                "Daymark Student Exit Request",
                {"campus": access.campus, "student": data.student, "state": "Pending"},
            ),
            "Review or reject the existing pending request first.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Student Exit Request",
            {
                "campus": access.campus,
                "student": data.student,
                "enrollment": values["enrollment"]["name"],
                "effective_date": data.effective_date,
                "state": "Pending",
                "revision": 1,
                "requested_by": access.user,
                "reason": data.reason,
                "snapshot": frappe.as_json(values),
                "snapshot_fingerprint": fingerprint(values),
            },
        )
        audit(
            access,
            "student.exit_requested",
            doc.doctype,
            doc.name,
            {"effective_date": str(data.effective_date)},
        )
        return {"request": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access, "student.exit_request", data.idempotency_key, data.model_dump(mode="json"), action
    )


def history(campus, student):
    authority(campus)
    return [
        dict(row, snapshot=frappe.parse_json(row.snapshot))
        for row in frappe.get_all(
            "Daymark Student Exit Request",
            filters={"campus": campus, "student": student},
            fields=[
                "name",
                "state",
                "revision",
                "effective_date",
                "requested_by",
                "reviewed_by",
                "reason",
                "review_reason",
                "snapshot",
            ],
            order_by="creation desc",
        )
    ]


def review(data):
    access = authority(data.campus)
    require(
        frappe.db.exists(
            "Daymark Student Exit Request", {"name": data.request, "campus": access.campus}
        ),
        "This request is unavailable.",
        "NOT_FOUND",
        404,
    )

    def action():
        doc = frappe.get_doc("Daymark Student Exit Request", data.request)
        lock(access.campus, doc.student)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Student Exit Request` WHERE name=%s FOR UPDATE", doc.name
        )
        doc.reload()
        require(
            doc.state == "Pending" and doc.revision == data.expected_revision,
            "This request changed. Reload first.",
            "CONFLICT",
            409,
        )
        require(
            doc.requested_by != access.user,
            "A different owner or principal must review this correction.",
            "FORBIDDEN",
            403,
        )
        if data.action == "Approve":
            values = snapshot(access.campus, doc.student, doc.effective_date)
            require(
                fingerprint(values) == doc.snapshot_fingerprint,
                "The reviewed records changed. Reject this request and prepare a fresh preview.",
                "CONFLICT",
                409,
            )
            last = getdate(doc.effective_date) - timedelta(days=1)
            enrollment = frappe.get_doc("Daymark Enrollment", doc.enrollment)
            enrollment.end_date = last
            save_owned(enrollment)
            for row in values["fee_plans"]:
                if getdate(row["effective_from"]) <= last and (
                    not row["effective_to"] or getdate(row["effective_to"]) > last
                ):
                    plan = frappe.get_doc("Daymark Fee Plan", row["name"])
                    plan.effective_to = last
                    plan.revision = (plan.revision or 1) + 1
                    save_owned(plan)
            for row in values["riders"]:
                rider = frappe.get_doc("Daymark Rider Assignment", row["name"])
                if getdate(rider.from_date) > last:
                    rider.state = "Cancelled"
                else:
                    rider.to_date = last
                rider.revision += 1
                save_owned(rider)
                audit(
                    access,
                    "transport.rider_exit_adjusted",
                    rider.doctype,
                    rider.name,
                    {"exit_request": doc.name, "before": row},
                )
            event = insert_owned(
                "Daymark Student Event",
                {
                    "campus": access.campus,
                    "student": doc.student,
                    "event_type": "Left",
                    "effective_date": doc.effective_date,
                    "reason": doc.reason + " · Reviewed correction " + doc.name,
                    "actor": access.user,
                },
            )
            doc.result = frappe.as_json(
                {
                    "event": event.name,
                    "enrollment": doc.enrollment,
                    "retained_invoices": [r["name"] for r in values["invoices"]],
                    "retained_attendance": [r["name"] for r in values["retained_attendance"]],
                    "report_cards": values["report_cards"],
                }
            )
        doc.state = "Approved" if data.action == "Approve" else "Rejected"
        doc.revision += 1
        doc.reviewed_by = access.user
        doc.review_reason = data.reason
        save_owned(doc)
        audit(
            access,
            "student.exit_" + doc.state.lower(),
            doc.doctype,
            doc.name,
            {"reason": data.reason, "retained_posted_dues": True},
        )
        return {"request": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access, "student.exit_review", data.idempotency_key, data.model_dump(mode="json"), action
    )
