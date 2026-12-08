from datetime import timedelta

import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.fleet import policies as fleet
from daymark.transport import policies


def command(data, operation, action, *, reviewer=False):
    access = authorize(data.campus, "transport")
    require_roles(
        access, *(("Owner", "Principal") if reviewer else ("Owner", "Principal", "Transport"))
    )

    def run():
        fleet.lock(access.campus)
        return action(access)

    return execute(access, operation, data.idempotency_key, data.model_dump(mode="json"), run)


def create_route(data):
    def action(access):
        require(
            len({s.code for s in data.stops}) == len(data.stops),
            "Stop codes must be unique within a route.",
        )
        require(
            not frappe.db.exists(
                "Daymark Transport Route", {"campus": access.campus, "route_code": data.route_code}
            ),
            "This route code is already used.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Transport Route",
            {
                "campus": access.campus,
                "route_code": data.route_code,
                "title": data.title,
                "stops": frappe.as_json([s.model_dump() for s in data.stops]),
                "active": 1,
            },
        )
        audit(access, "transport.route_created", doc.doctype, doc.name)
        return {"route": doc.name}

    return command(data, "transport.create_route", action)


def assign_service(data):
    def action(access):
        fleet.interval(data.from_date, data.to_date)
        policies.route(access.campus, data.route)
        fleet.available(access.campus, data.vehicle, data.from_date, data.to_date)
        driver = fleet.driver(access.campus, data.vehicle, data.from_date, data.to_date)
        require(
            not fleet.overlaps(
                "Daymark Route Service", {"vehicle": data.vehicle}, data.from_date, data.to_date
            )
            and not fleet.overlaps(
                "Daymark Route Service", {"route": data.route}, data.from_date, data.to_date
            ),
            "This vehicle or route already has service during these dates.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Route Service",
            data.model_dump(mode="json", exclude={"idempotency_key"})
            | {
                "driver_assignment": driver.name,
                "state": "Active",
                "revision": 1,
                "assigned_by": access.user,
            },
        )
        policies.validate_route(access.campus, data.route, data.from_date, data.to_date)
        audit(access, "transport.service_assigned", doc.doctype, doc.name)
        return {"service": doc.name, "revision": 1}

    return command(data, "transport.assign_service", action)


def validate_vehicle_bookings(campus, vehicle):
    for service in frappe.get_all(
        "Daymark Route Service",
        filters={
            "campus": campus,
            "vehicle": vehicle,
            "state": "Active",
            "to_date": [">=", today()],
        },
        fields=["route", "from_date", "to_date"],
    ):
        policies.validate_route(
            campus,
            service.route,
            max(getdate(today()), getdate(service.from_date)),
            service.to_date,
        )


def replace_service(data):
    def action(access):
        require(
            frappe.db.exists(
                "Daymark Route Service", {"campus": access.campus, "name": data.service}
            ),
            "Service unavailable.",
            "NOT_FOUND",
            404,
        )
        old = frappe.get_doc("Daymark Route Service", data.service)
        require(
            old.state == "Active" and old.revision == data.expected_revision,
            "The service changed. Reload before replacing it.",
            "CONFLICT",
            409,
        )
        require(
            getdate(today()) <= data.effective_from
            and getdate(old.from_date) <= data.effective_from <= getdate(old.to_date),
            "Replace service from today or a future date within its active interval.",
        )
        end = getdate(old.to_date)
        if getdate(old.from_date) == data.effective_from:
            old.state = "Cancelled"
        else:
            old.to_date = data.effective_from - timedelta(days=1)
        old.revision += 1
        save_owned(old)
        fleet.available(access.campus, data.vehicle, data.effective_from, end)
        driver = fleet.driver(access.campus, data.vehicle, data.effective_from, end)
        require(
            not fleet.overlaps(
                "Daymark Route Service", {"vehicle": data.vehicle}, data.effective_from, end
            ),
            "The replacement vehicle is already assigned.",
            "CONFLICT",
            409,
        )
        new = insert_owned(
            "Daymark Route Service",
            {
                "campus": access.campus,
                "route": old.route,
                "vehicle": data.vehicle,
                "driver_assignment": driver.name,
                "from_date": data.effective_from,
                "to_date": end,
                "state": "Active",
                "revision": 1,
                "reason": data.reason,
                "assigned_by": access.user,
            },
        )
        policies.validate_route(access.campus, old.route, data.effective_from, end)
        audit(
            access,
            "transport.service_replaced",
            old.doctype,
            old.name,
            {
                "reason": data.reason,
                "effective_from": str(data.effective_from),
                "replacement": new.name,
            },
        )
        from daymark.notifications.events import route_event

        route_event(
            access,
            old.route,
            data.effective_from,
            f"service-replaced:{new.name}",
            "School transport service updated",
        )
        return {"service": new.name, "revision": 1}

    return command(data, "transport.replace_service", action)


def propose_fare(data):
    def action(access):
        policies.route(access.campus, data.route, data.stop_code)
        require(
            not frappe.db.exists(
                "Daymark Transport Fare",
                {
                    "route": data.route,
                    "stop_code": data.stop_code,
                    "rider_kind": data.rider_kind,
                    "effective_from": data.effective_from,
                },
            ),
            "A fare already uses this effective date.",
            "CONFLICT",
            409,
        )
        values = data.model_dump(mode="json", exclude={"idempotency_key"})
        values["billable_months"] = frappe.as_json(data.billable_months)
        doc = insert_owned(
            "Daymark Transport Fare",
            values | {"state": "Pending", "revision": 1, "requested_by": access.user},
        )
        audit(access, "transport.fare_proposed", doc.doctype, doc.name)
        from daymark.notifications.events import role_event

        role_event(
            access,
            "transport.fare_proposed",
            f"fare-request:{doc.name}",
            {"Owner", "Principal"},
            "Transport fare approval requested",
            "/transport",
            [access.user],
        )
        return {"fare": doc.name, "revision": 1}

    return command(data, "transport.propose_fare", action)


def review_fare(data):
    def action(access):
        require(
            frappe.db.exists(
                "Daymark Transport Fare", {"name": data.fare, "campus": access.campus}
            ),
            "Fare unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc("Daymark Transport Fare", data.fare)
        require(
            doc.state == "Pending" and doc.revision == data.expected_revision,
            "The fare changed. Reload before review.",
            "CONFLICT",
            409,
        )
        require(
            doc.requested_by != access.user,
            "A separate owner or principal must review this fare.",
            "FORBIDDEN",
            403,
        )
        if data.action == "Approve":
            require(
                not frappe.db.exists(
                    "Daymark Transport Fare",
                    {
                        "route": doc.route,
                        "stop_code": doc.stop_code,
                        "rider_kind": doc.rider_kind,
                        "state": "Approved",
                        "effective_from": [">=", doc.effective_from],
                    },
                ),
                "Fare versions must follow the latest approved effective date.",
                "CONFLICT",
                409,
            )
            policies.assert_unbilled(
                access.campus, doc.effective_from, route_id=doc.route, kind=doc.rider_kind
            )
        doc.state, doc.approved_by, doc.revision = (
            ("Approved" if data.action == "Approve" else "Rejected"),
            access.user,
            doc.revision + 1,
        )
        save_owned(doc)
        audit(
            access,
            "transport.fare_reviewed",
            doc.doctype,
            doc.name,
            {"reason": data.reason, "state": doc.state},
        )
        if doc.state == "Approved":
            from daymark.notifications.events import route_event

            route_event(
                access,
                doc.route,
                doc.effective_from,
                f"fare-approved:{doc.name}",
                "Approved transport fare updated",
                doc.rider_kind,
                doc.stop_code,
            )
        return {"fare": doc.name, "state": doc.state, "revision": doc.revision}

    return command(data, "transport.review_fare", action, reviewer=True)


def assign_rider(data):
    def action(access):
        fleet.interval(data.from_date, data.to_date)
        policies.route(access.campus, data.route, data.stop_code)
        identity = data.student if data.rider_kind == "Student" else data.employee
        policies.eligible(access.campus, data.rider_kind, identity, data.from_date, data.to_date)
        policies.assert_unbilled(
            access.campus, data.from_date, identity=identity, kind=data.rider_kind
        )
        filters = {"student" if data.rider_kind == "Student" else "employee": identity}
        require(
            not fleet.overlaps("Daymark Rider Assignment", filters, data.from_date, data.to_date),
            "This rider already has transport during these dates.",
            "CONFLICT",
            409,
        )
        policies.fare_on(access.campus, data.route, data.stop_code, data.rider_kind, data.from_date)
        doc = insert_owned(
            "Daymark Rider Assignment",
            data.model_dump(mode="json", exclude={"idempotency_key"})
            | {"state": "Active", "revision": 1, "assigned_by": access.user},
        )
        policies.validate_route(access.campus, data.route, data.from_date, data.to_date)
        audit(access, "transport.rider_assigned", doc.doctype, doc.name)
        from daymark.notifications.events import rider_event

        rider_event(
            access, doc, f"rider-assigned:{doc.name}", "School transport assignment confirmed"
        )
        return {"assignment": doc.name, "revision": 1}

    return command(data, "transport.assign_rider", action)


def end_assignment(data):
    def action(access):
        doctype = "Daymark Rider Assignment" if data.kind == "Rider" else "Daymark Route Service"
        require(
            frappe.db.exists(doctype, {"name": data.record, "campus": access.campus}),
            "Assignment unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc(doctype, data.record)
        require(
            doc.state == "Active" and doc.revision == data.expected_revision,
            "The assignment changed. Reload before editing.",
            "CONFLICT",
            409,
        )
        require(
            getdate(doc.from_date) - timedelta(days=1) <= data.ends_on < getdate(doc.to_date),
            "Choose an earlier end date, or the day before the start to cancel.",
        )
        policies.assert_unbilled(
            access.campus,
            data.ends_on + timedelta(days=1),
            route_id=doc.route,
            identity=(doc.student or doc.employee) if data.kind == "Rider" else None,
            kind=doc.rider_kind if data.kind == "Rider" else None,
        )
        before = str(doc.to_date)
        if data.ends_on < getdate(doc.from_date):
            doc.state = "Cancelled"
        else:
            doc.to_date = data.ends_on
        doc.revision += 1
        save_owned(doc)
        if data.kind == "Service":
            # Require replacement coverage before removing any existing rider service.
            policies.validate_route(
                access.campus, doc.route, data.ends_on + timedelta(days=1), before
            )
        audit(
            access,
            "transport.assignment_ended",
            doctype,
            doc.name,
            {"reason": data.reason, "old_end": before, "new_end": str(data.ends_on)},
        )
        from daymark.notifications.events import rider_event, route_event

        if data.kind == "Rider":
            rider_event(
                access,
                doc,
                f"rider-ended:{doc.name}:{doc.revision}",
                "School transport end date updated",
            )
        else:
            route_event(
                access,
                doc.route,
                data.ends_on,
                f"service-ended:{doc.name}:{doc.revision}",
                "School transport service dates updated",
            )
        return {"state": doc.state, "revision": doc.revision}

    return command(data, "transport.end_assignment", action)
