"""Upgrade only the existing isolated recovery copy; verify its retained history."""

import json
import sys
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import frappe
from frappe.migrate import SiteMigration
from restore_drill import BASE, login, snapshot

SITE = "daymark-recovery.localhost"


def main():
    credentials = json.loads(Path(sys.argv[1]).read_text())
    evidence = Path(sys.argv[2])
    frappe.init(site=SITE)
    frappe.connect()
    assert frappe.conf.daymark_demo and frappe.conf.mute_emails and frappe.conf.pause_scheduler
    before = snapshot()
    schema_before = frappe.db.count("DocType", {"module": "Daymark School"})
    encryption_key = frappe.conf.encryption_key
    frappe.destroy()
    started = time.perf_counter()
    SiteMigration(skip_search_index=True).run(site=SITE)
    frappe.init(site=SITE)
    frappe.connect()
    after = snapshot()
    schema_after = frappe.db.count("DocType", {"module": "Daymark School"})
    assert before == after, "Migration changed retained records, ledger totals or private files"
    assert frappe.conf.encryption_key == encryption_key
    for doctype in [
        "Daymark Finance Request",
        "Daymark Accounting Policy",
        "Daymark Notification Preference",
        "Daymark Service Account",
        "Daymark Billing Job",
        "Daymark Purchasing Policy",
        "Daymark Deposit Return",
        "Daymark Account Recovery",
        "Daymark Academic Session",
        "Daymark Calendar Event",
        "Daymark Attendance Policy",
        "Daymark Private Document",
        "Daymark Admission Policy",
        "Daymark Reorder Policy",
        "Daymark Student Exit Request",
    ]:
        assert frappe.db.exists("DocType", doctype)
    assert frappe.get_meta("Daymark Notification").has_field("required_roles")
    assert frappe.get_meta("Daymark Finance Settings").has_field("revision")
    assert frappe.get_meta("Daymark Fee Policy").has_field("billing_calendar")
    frappe.destroy()
    owner, data = login(SITE, credentials, "owner@daymark.test")
    campus = data["campuses"][0]["name"]
    for method in [
        "fees.workspace",
        "accounting.workspace",
        "notifications.workspace",
        "reporting.workspace",
        "fees.policies",
        "identity.workspace",
        "lifecycle.workspace",
        "academics.workspace",
        "inventory.workspace",
    ]:
        response = owner.get(
            BASE + "/api/method/daymark.api.v1." + method, params={"campus": campus}, timeout=30
        )
        assert response.status_code == 200 and response.json()["message"]["ok"], (
            "Migrated workspace failed"
        )
        if method == "fees.workspace":
            assert Decimal(response.json()["message"]["data"]["outstanding"]) == Decimal(
                after["outstanding"]
            )
    owner.post(BASE + "/api/method/logout", timeout=30)
    owner.close()
    result = {
        "status": "PASS",
        "measured_at": datetime.now(UTC).isoformat(),
        "site": SITE,
        "owned_doctypes_before": schema_before,
        "owned_doctypes_after": schema_after,
        "seconds": round(time.perf_counter() - started, 3),
        "snapshot": after,
        "checks": [
            "existing restored database upgraded additively",
            "stable source IDs and history",
            "native financial and stock counts",
            "unchanged debit/credit and receivables",
            "private-file hashes and encryption key",
            "restored sign-in",
            "fees, accounting, inbox and reporting HTTP startup",
        ],
        "limitations": [
            "Representative prior local Daymark schema, not an unavailable original school database export.",
            "No production deployment or data rollback was performed.",
        ],
    }
    evidence.write_text(json.dumps(result, indent=2) + "\n")
    print(
        f"PASS: prior schema {schema_before} → {schema_after}; history, private files, balances and HTTP startup preserved."
    )


if __name__ == "__main__":
    main()
