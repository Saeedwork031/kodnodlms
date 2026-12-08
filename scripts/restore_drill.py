"""Back up a synthetic site and restore it to a NEW isolated localhost database.

Run with bench Python from bench/sites. Arguments: private-credentials.json private-backup-dir evidence.json.
Refuses an existing restore target. Database secrets and backup files stay outside the repository.
"""

import hashlib
import json
import os
import sys
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import frappe
import requests
from frappe.installer import _new_site, extract_files
from frappe.migrate import SiteMigration
from frappe.utils.backups import BackupGenerator

SOURCE = "daymark.localhost"
TARGET = "daymark-restore.localhost"
BASE = "http://127.0.0.1:8017"


def snapshot():
    tables = [
        "Student",
        "Daymark Enrollment",
        "Daymark Student Event",
        "Daymark Register",
        "Sales Invoice",
        "Payment Entry",
        "GL Entry",
        "Stock Ledger Entry",
        "Salary Slip",
        "Daymark Report Card",
        "Daymark Import Row",
    ]
    counts = {dt: frappe.db.count(dt) for dt in tables if frappe.db.exists("DocType", dt)}
    identity = {}
    for dt in counts:
        names = sorted(frappe.get_all(dt, pluck="name"))
        identity[dt] = hashlib.sha256("\n".join(names).encode()).hexdigest()
    finance = frappe.db.sql("""SELECT COALESCE(SUM(debit),0),COALESCE(SUM(credit),0)
        FROM `tabGL Entry` WHERE is_cancelled=0""")[0]
    due = frappe.db.sql(
        "SELECT COALESCE(SUM(outstanding_amount),0) FROM `tabSales Invoice` WHERE docstatus=1"
    )[0][0]
    private_files = {}
    for row in frappe.get_all("File", filters={"is_private": 1}, fields=["name", "file_url"]):
        if row.file_url and row.file_url.startswith("/private/files/"):
            content = frappe.get_doc("File", row.name).get_content()
            private_files[row.name] = hashlib.sha256(
                content.encode() if isinstance(content, str) else content
            ).hexdigest()
    return {
        "counts": counts,
        "identity_hashes": identity,
        "debit": str(finance[0]),
        "credit": str(finance[1]),
        "outstanding": str(due),
        "private_file_hashes": private_files,
    }


def login(site, credentials, user):
    session = requests.Session()
    session.headers["X-Frappe-Site-Name"] = site
    response = session.post(
        BASE + "/api/method/login", json={"usr": user, "pwd": credentials[user]}, timeout=30
    )
    assert response.status_code == 200, "Restored login failed"
    data = session.get(BASE + "/api/method/daymark.api.v1.session.bootstrap", timeout=30).json()[
        "message"
    ]["data"]
    assert (
        data["authenticated"] and data["campuses"] and all(c["is_demo"] for c in data["campuses"])
    )
    session.headers["X-Frappe-CSRF-Token"] = data["csrf_token"]
    return session, data


def main():
    global TARGET
    secret, private_dir, evidence = map(lambda p: Path(p).resolve(), sys.argv[1:4])
    if len(sys.argv) > 4:
        TARGET = sys.argv[4]
    if TARGET not in {"daymark-restore.localhost", "daymark-recovery.localhost"}:
        raise SystemExit("Only named isolated recovery sites are permitted.")
    repo = Path(__file__).resolve().parents[1]
    if private_dir.is_relative_to(repo) or secret.is_relative_to(repo):
        raise SystemExit("Backups and credentials must remain outside the repository.")
    if Path(TARGET).exists():
        raise SystemExit("Restore target already exists; this drill never overwrites a site.")
    os.umask(0o077)
    credentials = json.loads(secret.read_text())
    private_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    started, start_utc = time.monotonic(), datetime.now(UTC).isoformat()
    frappe.init(site=SOURCE)
    frappe.connect()
    assert frappe.conf.daymark_demo and frappe.conf.mute_emails, (
        "Only a synthetic muted source is permitted"
    )
    before = snapshot()
    source_key = frappe.conf.encryption_key
    dump = BackupGenerator(
        frappe.conf.db_name,
        frappe.conf.db_user or frappe.conf.db_name,
        frappe.conf.db_password,
        backup_path=str(private_dir),
        db_type=frappe.conf.db_type,
        db_host=frappe.conf.db_host,
        db_port=frappe.conf.db_port,
        compress_files=True,
    )
    dump.get_backup(ignore_files=False, force=True)
    backed_up = time.monotonic()
    frappe.destroy()
    # Explicit new database, supported native import; never direct ledger-table writes.
    frappe.init(site=TARGET, new_site=True)
    _new_site(
        db_name=TARGET.split(".")[0].replace("-", "_"),
        site=TARGET,
        db_root_username="daymark_admin",
        db_root_password=credentials["db_admin"],
        source_sql=dump.backup_path_db,
        db_type="mariadb",
        db_host="127.0.0.1",
        db_port=3317,
        mariadb_user_host_login_scope="127.0.0.1",
    )
    for archive in [dump.backup_path_files, dump.backup_path_private_files]:
        temporary = extract_files(TARGET, archive)
        Path(temporary).unlink(missing_ok=True)
    config_path = Path(TARGET, "site_config.json")
    config = json.loads(config_path.read_text())
    config.update(
        encryption_key=source_key,
        daymark_demo=1,
        mute_emails=1,
        allow_tests=1,
        pause_scheduler=1,
        disable_website_cache=1,
    )
    config_path.write_text(json.dumps(config, indent=2))
    config_path.chmod(0o600)
    # Never restore live session grants into the recovery site.
    frappe.init(site=TARGET)
    frappe.connect()
    frappe.db.delete("Sessions")
    frappe.db.commit()
    frappe.destroy()
    SiteMigration(skip_search_index=True).run(site=TARGET)
    frappe.init(site=TARGET)
    frappe.connect()
    after = snapshot()
    assert before == after, "Restored records, financial totals or private files differ"
    assert frappe.conf.encryption_key == source_key
    frappe.destroy()
    owner, data = login(TARGET, credentials, "owner@daymark.test")
    campus = data["campuses"][0]["name"]
    fees = owner.get(
        BASE + "/api/method/daymark.api.v1.fees.workspace", params={"campus": campus}, timeout=30
    )
    assert fees.status_code == 200 and Decimal(
        fees.json()["message"]["data"]["outstanding"]
    ) == Decimal(after["outstanding"])
    # A copied restored cookie is not valid on the independent empty second site.
    isolated = requests.Session()
    isolated.cookies.update(owner.cookies)
    isolated.headers["X-Frappe-Site-Name"] = "daymark-other.localhost"
    data = isolated.get(BASE + "/api/method/daymark.api.v1.session.bootstrap", timeout=30).json()
    assert not data["message"]["data"]["authenticated"]
    owner.post(BASE + "/api/method/logout", timeout=30)
    owner.close()
    isolated.close()
    result = {
        "status": "PASS",
        "source": SOURCE,
        "target": TARGET,
        "started_at": start_utc,
        "backup_seconds": round(backed_up - started, 3),
        "total_recovery_seconds": round(time.monotonic() - started, 3),
        "snapshot": after,
        "checks": [
            "native database restore",
            "latest migration",
            "stable record IDs",
            "ledger debit/credit and receivables",
            "all private file SHA-256 values",
            "encryption key preserved",
            "restored owner sign-in",
            "captured outstanding balance through HTTP",
            "cross-site cookie isolation",
        ],
        "data_loss_window": "Zero observed differences from the captured synthetic snapshot; writes during backup were quiescent. No recovery target was agreed.",
        "limitations": [
            "Localhost rehearsal; production off-site storage and disaster timing are not measured."
        ],
    }
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps(result, indent=2))
    print("PASS: isolated database/private-file restore, migration, sign-in and balances verified.")


if __name__ == "__main__":
    main()
