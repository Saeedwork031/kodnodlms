"""Provision only disposable localhost sites, from an existing development bench/sites.

Usage: ../env/bin/python /path/to/daymark/scripts/provision_local_site.py
       daymark-test.localhost /private/path/local-credentials.json
The private JSON supplies db_admin and Administrator passwords. No secrets are printed.
"""

import json
import os
import re
import sys
from pathlib import Path

import frappe
from frappe.installer import _new_site, install_app

site, secret_path = sys.argv[1:]
if not re.fullmatch(r"daymark-(test|other|restore)\.localhost", site):
    raise SystemExit("Only named disposable local Daymark sites are supported.")
creds = json.loads(Path(secret_path).read_text())
db_port = int(os.environ.get("DAYMARK_DB_PORT", "3317"))
if not 1024 <= db_port <= 65535:
    raise SystemExit("Choose a valid local database port.")
if not Path(site, "site_config.json").exists():
    frappe.init(site, new_site=True)
    _new_site(
        db_name=site.split(".")[0].replace("-", "_"),
        site=site,
        db_root_username=os.environ.get("DAYMARK_DB_ADMIN", "daymark_admin"),
        db_root_password=creds["db_admin"],
        admin_password=creds["Administrator"],
        db_type="mariadb",
        db_host="127.0.0.1",
        db_port=db_port,
        mariadb_user_host_login_scope="127.0.0.1",
    )
else:
    frappe.init(site)
    frappe.connect()
for app in ["erpnext", "education", "payments", "hrms", "lms", "daymark"]:
    install_app(app)
path = Path(site, "site_config.json")
config = json.loads(path.read_text())
config.update(daymark_demo=1, mute_emails=1, allow_tests=1, disable_website_cache=1)
path.write_text(json.dumps(config, indent=2))
path.chmod(0o600)
frappe.db.set_single_value(
    "System Settings",
    {
        "time_zone": "Asia/Karachi",
        "country": "Pakistan",
        "language": "en",
        "currency_precision": 2,
        "enable_telemetry": 0,
        "setup_complete": 1,
    },
)
frappe.db.commit()
frappe.destroy()
print(f"Disposable site {site} is ready.")
