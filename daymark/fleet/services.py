import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fleet import policies


def command(data, operation, action):
    access = authorize(data.campus, "fleet")
    require_roles(access, "Owner", "Principal", "Transport")

    def run():
        policies.lock(access.campus)
        return action(access)

    return execute(access, operation, data.idempotency_key, data.model_dump(mode="json"), run)


def create_vehicle(data):
    def action(access):
        company = frappe.db.get_value("Daymark Campus", access.campus, "company")
        require(company, "Configure the campus company first.", "NOT_CONFIGURED", 409)
        require(data.insurance_start <= data.insurance_expires, "Insurance dates are invalid.")
        require(
            not frappe.db.exists("Vehicle", data.license_plate),
            "This license plate is already registered.",
            "CONFLICT",
            409,
        )
        if not frappe.db.exists("UOM", "Litre"):
            frappe.get_doc({"doctype": "UOM", "uom_name": "Litre"}).insert(ignore_permissions=True)
        native = frappe.get_doc(
            {
                "doctype": "Vehicle",
                "license_plate": data.license_plate,
                "make": data.make,
                "model": data.model,
                "fuel_type": data.fuel_type,
                "last_odometer": data.last_odometer,
                "uom": "Litre",
                "company": company,
                "start_date": data.insurance_start,
                "end_date": data.insurance_expires,
                "custom_daymark_campus": access.campus,
            }
        ).insert(ignore_permissions=True)
        record = insert_owned(
            "Daymark Vehicle Profile",
            {
                "campus": access.campus,
                "vehicle": native.name,
                "capacity": data.capacity,
                "registration_expires": data.registration_expires,
                "permit_expires": data.permit_expires,
                "enabled": 1,
                "revision": 1,
            },
        )
        audit(access, "vehicle.created", record.doctype, record.name)
        return {"vehicle": native.name, "revision": 1}

    return command(data, "vehicle.create", action)


def update_vehicle(data):
    def action(access):
        record = policies.vehicle(access.campus, data.vehicle)
        require(
            record.revision == data.expected_revision,
            "The vehicle changed. Reload before saving.",
            "CONFLICT",
            409,
        )
        native = frappe.get_doc("Vehicle", data.vehicle)
        before = {
            "capacity": record.capacity,
            "registration_expires": str(record.registration_expires),
            "permit_expires": str(record.permit_expires),
            "insurance_expires": str(native.end_date),
            "enabled": record.enabled,
        }
        record.capacity, record.registration_expires, record.permit_expires, record.enabled = (
            data.capacity,
            data.registration_expires,
            data.permit_expires,
            int(data.enabled),
        )
        record.revision += 1
        save_owned(record)
        native.end_date = data.insurance_expires
        native.save(ignore_permissions=True)
        from daymark.transport.services import validate_vehicle_bookings

        validate_vehicle_bookings(access.campus, data.vehicle)
        audit(
            access,
            "vehicle.updated",
            record.doctype,
            record.name,
            {"before": before, "reason": data.reason},
        )
        return {"vehicle": native.name, "revision": record.revision}

    return command(data, "vehicle.update", action)


def assign_driver(data):
    def action(access):
        policies.interval(data.from_date, data.to_date)
        policies.vehicle(access.campus, data.vehicle)
        policies.employment(access.campus, data.employee, data.from_date, data.to_date)
        require(
            not policies.overlaps(
                "Daymark Driver Assignment", {"vehicle": data.vehicle}, data.from_date, data.to_date
            )
            and not policies.overlaps(
                "Daymark Driver Assignment",
                {"employee": data.employee},
                data.from_date,
                data.to_date,
            ),
            "The vehicle or driver already has an assignment during these dates.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Driver Assignment",
            data.model_dump(mode="json", exclude={"idempotency_key"})
            | {"state": "Active", "revision": 1, "assigned_by": access.user},
        )
        audit(access, "driver.assigned", doc.doctype, doc.name)
        return {"assignment": doc.name, "revision": 1}

    return command(data, "driver.assign", action)


def outage(data):
    def action(access):
        policies.interval(data.from_date, data.to_date)
        policies.vehicle(access.campus, data.vehicle)
        require(
            not policies.overlaps(
                "Daymark Route Service", {"vehicle": data.vehicle}, data.from_date, data.to_date
            ),
            "This vehicle serves a route during these dates. Reassign or cancel that service first.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Vehicle Outage",
            data.model_dump(mode="json", exclude={"idempotency_key"})
            | {"state": "Active", "revision": 1, "recorded_by": access.user},
        )
        audit(access, "vehicle.off_road", doc.doctype, doc.name)
        return {"outage": doc.name, "revision": 1}

    return command(data, "vehicle.outage", action)


def cancel_assignment(data):
    def action(access):
        doctype = "Daymark Driver Assignment" if data.kind == "Driver" else "Daymark Vehicle Outage"
        require(
            frappe.db.exists(doctype, {"campus": access.campus, "name": data.record}),
            "Assignment unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc(doctype, data.record)
        require(
            doc.state == "Active" and doc.revision == data.expected_revision,
            "The assignment changed. Reload before cancelling.",
            "CONFLICT",
            409,
        )
        if data.kind == "Driver":
            require(
                not frappe.db.exists(
                    "Daymark Route Service", {"driver_assignment": doc.name, "state": "Active"}
                )
                and not frappe.db.exists(
                    "Vehicle Log",
                    {
                        "license_plate": doc.vehicle,
                        "employee": doc.employee,
                        "date": ["between", [doc.from_date, doc.to_date]],
                        "docstatus": 1,
                    },
                ),
                "Route or vehicle-log history depends on this driver assignment.",
                "CONFLICT",
                409,
            )
        doc.state, doc.revision = "Cancelled", doc.revision + 1
        save_owned(doc)
        audit(access, "fleet.assignment_cancelled", doctype, doc.name, {"reason": data.reason})
        return {"state": doc.state, "revision": doc.revision}

    return command(data, "fleet.cancel_assignment", action)


def record_log(data):
    def action(access):
        policies.vehicle(access.campus, data.vehicle)
        require(data.date <= getdate(today()), "Future vehicle logs cannot be recorded.")
        driver = policies.driver(access.campus, data.vehicle, data.date, data.date)
        native = frappe.get_doc("Vehicle", data.vehicle)
        require(
            data.odometer >= native.last_odometer,
            "Odometer regression requires an independently approved correction.",
            "CONFLICT",
            409,
        )
        require(
            not frappe.db.exists(
                "Vehicle Log",
                {"license_plate": data.vehicle, "docstatus": 1, "date": [">", data.date]},
            ),
            "Record vehicle logs chronologically or request a reviewed correction.",
            "CONFLICT",
            409,
        )
        require(
            (data.fuel_qty == 0) == (data.fuel_price == 0),
            "Fuel quantity and unit cost must both be positive, or both zero.",
        )
        cost = money(data.fuel_qty * data.fuel_price)
        require(
            not (cost or data.service_cost) or len(data.bill_reference) >= 3,
            "Enter the fuel/service bill reference.",
        )
        services = []
        if data.service_cost:
            item = "School vehicle maintenance"
            if not frappe.db.exists("Vehicle Service Item", item):
                frappe.get_doc({"doctype": "Vehicle Service Item", "service_item": item}).insert(
                    ignore_permissions=True
                )
            services = [
                {
                    "service_item": item,
                    "type": "Service",
                    "frequency": "Mileage",
                    "expense_amount": float(data.service_cost),
                }
            ]
        doc = frappe.get_doc(
            {
                "doctype": "Vehicle Log",
                "naming_series": "HR-VLOG-.YYYY.-",
                "license_plate": native.name,
                "employee": driver.employee,
                "date": data.date,
                "odometer": data.odometer,
                "last_odometer": native.last_odometer,
                "fuel_qty": float(data.fuel_qty),
                "price": float(data.fuel_price),
                "invoice": data.bill_reference,
                "service_detail": services,
                "custom_daymark_campus": access.campus,
            }
        ).insert(ignore_permissions=True)
        doc.flags.ignore_permissions = True
        doc.submit()
        event = insert_owned(
            "Daymark Vehicle Event",
            {
                "campus": access.campus,
                "vehicle": native.name,
                "vehicle_log": doc.name,
                "fuel_cost": cost,
                "service_cost": data.service_cost,
                "bill_reference": data.bill_reference,
                "reason": data.reason,
                "recorded_by": access.user,
            },
        )
        audit(access, "vehicle.log_posted", event.doctype, event.name)
        return {
            "vehicle_log": doc.name,
            "odometer": doc.odometer,
            "recorded_cost": str(cost + money(data.service_cost)),
        }

    return command(data, "vehicle.record_log", action)


def correct_odometer(data):
    def action(access):
        policies.vehicle(access.campus, data.vehicle)
        require(
            frappe.db.get_value("Vehicle", data.vehicle, "last_odometer") == data.old_reading,
            "The odometer changed. Reload before requesting correction.",
            "CONFLICT",
            409,
        )
        require(data.old_reading != data.new_reading, "Enter a different corrected reading.")
        doc = insert_owned(
            "Daymark Odometer Correction",
            data.model_dump(mode="json", exclude={"idempotency_key"})
            | {"state": "Pending", "revision": 1, "requested_by": access.user},
        )
        audit(access, "odometer.correction_requested", doc.doctype, doc.name)
        return {"correction": doc.name, "revision": 1}

    return command(data, "vehicle.correct_odometer", action)


def review_correction(data):
    def action(access):
        require_roles(access, "Owner", "Principal")
        require(
            frappe.db.exists(
                "Daymark Odometer Correction", {"campus": access.campus, "name": data.correction}
            ),
            "Correction unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc("Daymark Odometer Correction", data.correction)
        require(
            doc.state == "Pending" and doc.revision == data.expected_revision,
            "The correction changed. Reload before reviewing.",
            "CONFLICT",
            409,
        )
        require(
            doc.requested_by != access.user,
            "Another owner or principal must review this correction.",
            "FORBIDDEN",
            403,
        )
        if data.action == "Approve":
            vehicle = frappe.get_doc("Vehicle", doc.vehicle)
            require(
                vehicle.last_odometer == doc.old_reading,
                "A newer log changed the odometer. Reject this request and review the current reading.",
                "CONFLICT",
                409,
            )
            # Native Vehicle makes this field set-once on save; Vehicle Log updates
            # it with db_set on submit. The reviewed correction uses the same
            # document-field operation, with before/after retained in our audit.
            vehicle.db_set("last_odometer", doc.new_reading)
        doc.state, doc.approved_by, doc.revision = (
            ("Approved" if data.action == "Approve" else "Rejected"),
            access.user,
            doc.revision + 1,
        )
        save_owned(doc)
        audit(
            access,
            "odometer.correction_reviewed",
            doc.doctype,
            doc.name,
            {
                "reason": data.reason,
                "state": doc.state,
                "before": doc.old_reading,
                "after": doc.new_reading,
            },
        )
        return {"state": doc.state, "revision": doc.revision}

    return command(data, "vehicle.review_correction", action)
