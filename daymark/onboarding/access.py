"""Site service access is separate from school fees and classroom membership."""

import frappe
from frappe.utils import getdate, today

from daymark.core.errors import require

EXPORT_METHODS = {
    "imports.export_students",
    "reporting.workspace",
    "reporting.create",
    "reporting.detail",
    "reporting.download",
    "reporting.cancel",
}


def state():
    if frappe.db.exists("DocType", "Daymark Service Account") and frappe.db.exists(
        "Daymark Service Account", "school"
    ):
        doc = frappe.get_doc("Daymark Service Account", "school")
        current = (
            "Expired"
            if doc.state == "Trial"
            and (not doc.trial_ends_on or getdate(today()) > getdate(doc.trial_ends_on))
            else doc.state
        )
        return {
            "state": current,
            "configured_state": doc.state,
            "plan_name": doc.plan_name,
            "trial_ends_on": str(doc.trial_ends_on) if doc.trial_ends_on else None,
            "export_policy": doc.export_policy,
            "enforce_modules": bool(doc.enforce_modules),
            "revision": doc.revision,
            "reason": doc.reason,
        }
    # Existing synthetic development sites predate service provisioning. They are
    # explicitly demo-only; a real site without a service record fails closed.
    return {
        "state": "Demo" if frappe.conf.daymark_demo else "Unconfigured",
        "plan_name": "Isolated demo" if frappe.conf.daymark_demo else "Not configured",
        "trial_ends_on": None,
        "export_policy": "Owner exports" if frappe.conf.daymark_demo else "No access",
        "enforce_modules": not bool(frappe.conf.daymark_demo),
        "revision": 0,
    }


def request_method():
    request = getattr(frappe.local, "request", None)
    path = getattr(request, "path", "")
    return path.removeprefix("/api/method/daymark.api.v1.")


def check_access(roles, *, operation=None):
    service = state()
    if service["state"] in {"Demo", "Active", "Trial"}:
        return
    export = request_method() in EXPORT_METHODS or bool(frappe.flags.get("daymark_export_job"))
    if operation and operation not in {"report.create", "report.cancel"}:
        export = False
    require(
        "Owner" in roles and service["export_policy"] == "Owner exports" and export,
        "School service access is "
        + service["state"].lower()
        + ". Open School service for the access and export policy.",
        "SERVICE_RESTRICTED",
        403,
    )


def check_setup(user):
    if user == "Administrator":
        return  # trusted local installer; never a school-facing operation
    require(
        state()["state"] in {"Demo", "Active", "Trial"},
        "School service must be active before setting up a campus.",
        "SERVICE_RESTRICTED",
        403,
    )
