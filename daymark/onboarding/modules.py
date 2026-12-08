import frappe

from daymark.core.errors import require
from daymark.onboarding.access import state

MODULES = {
    "fees": ("Fees and receipts", ["Daymark Finance Settings"], "/fees"),
    "accounting": (
        "Accounting requests",
        ["Daymark Finance Settings", "Daymark Accounting Policy"],
        "/accounting",
    ),
    "inventory": (
        "Stock and study packs",
        ["Daymark Finance Settings", "Daymark Inventory Settings"],
        "/inventory",
    ),
    "purchasing": (
        "Purchasing",
        ["Daymark Finance Settings", "Daymark Inventory Settings"],
        "/purchasing",
    ),
    "sales": ("School shop", ["Daymark Finance Settings", "Daymark Inventory Settings"], "/sales"),
    "people": (
        "Employees and leave",
        ["Daymark Finance Settings", "Daymark Staff Policy"],
        "/employees",
    ),
    "payroll": (
        "Payroll",
        ["Daymark Finance Settings", "Daymark Staff Policy", "Daymark Payroll Settings"],
        "/payroll",
    ),
    "fleet": ("Fleet", ["Daymark Finance Settings"], "/fleet"),
    "transport": (
        "Transport",
        ["Daymark Finance Settings", "Daymark Transport Settings"],
        "/transport",
    ),
    "learning": ("Learning and homework", ["Daymark Class"], "/learning"),
}
OPERATIONS = {
    **dict.fromkeys(["fee", "payment", "finance", "credit"], "fees"),
    **dict.fromkeys(["inventory", "stock", "item", "pack"], "inventory"),
    **dict.fromkeys(["purchase", "supplier"], "purchasing"),
    "sale": "sales",
    "accounting": "accounting",
    "payroll": "payroll",
    **dict.fromkeys(
        ["employee", "contract", "staff", "staff_attendance", "staff_period", "leave"], "people"
    ),
    **dict.fromkeys(["fleet", "vehicle", "driver", "odometer"], "fleet"),
    "transport": "transport",
    **dict.fromkeys(["course", "homework", "quiz", "exam", "learning"], "learning"),
}
CONFIGURATION = {
    "finance.company",
    "finance.cost_center",
    "finance.demo_setup",
    "finance.configure",
    "purchase.policy",
    "fee.policy",
    "fee.plan",
    "accounting.policy",
    "inventory.configure",
    "staff.policy",
    "payroll.configure",
    "payroll.demo_setup",
    "transport.configure",
    "exam.policy",
}


def requirements(campus, module):
    missing = [
        doctype.removeprefix("Daymark ")
        for doctype in MODULES[module][1]
        if not frappe.db.exists(doctype, {"campus": campus})
    ]
    config = frappe.db.get_value(
        "Daymark Finance Settings",
        {"campus": campus},
        ["enabled", "company", "cost_center"],
        as_dict=True,
    )
    if "Daymark Finance Settings" in MODULES[module][1] and config:
        if not config.enabled or not frappe.db.exists(
            "Cost Center", {"name": config.cost_center, "company": config.company, "is_group": 0}
        ):
            missing.append("Active finance company/cost-center mapping")
    return missing


def status(campus):
    strict = state()["enforce_modules"]
    rows = {
        r.module_key: r
        for r in frappe.get_all(
            "Daymark Module Activation",
            filters={"campus": campus},
            fields=["module_key", "enabled", "revision"],
        )
    }
    return [
        {
            "key": key,
            "label": values[0],
            "route": values[2],
            "enabled": bool(rows[key].enabled) if key in rows else not strict,
            "revision": rows[key].revision if key in rows else 0,
            "missing": requirements(campus, key),
            "legacy_demo": key not in rows and not strict,
        }
        for key, values in MODULES.items()
    ]


def check_mutation(access, operation):
    module = OPERATIONS.get(operation.split(".")[0])
    if not module or operation in CONFIGURATION:
        return
    if not frappe.db.exists("DocType", "Daymark Module Activation"):
        require(
            bool(frappe.conf.daymark_demo),
            "Apply the school module migration first.",
            "NOT_CONFIGURED",
            409,
        )
        return
    row = frappe.db.get_value(
        "Daymark Module Activation", {"campus": access.campus, "module_key": module}, "enabled"
    )
    enabled = bool(row) if row is not None else not state()["enforce_modules"]
    require(
        enabled,
        "Activate "
        + MODULES[module][0].lower()
        + " from School service after reviewing its prerequisites.",
        "MODULE_DISABLED",
        409,
    )
