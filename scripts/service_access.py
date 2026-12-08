"""Run from bench/sites with bench Python: service_access.py SITE private-change.json.

The change file is ServiceChange JSON; includes no password. Operator reference is a
ticket/person identifier. This changes service access only; it never posts SaaS fees.
"""

import json
import re
import sys
from pathlib import Path

import frappe

from daymark.onboarding.operator import ServiceChange, change_service


def main():
    site, filename = sys.argv[1:3]
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{2,120}", site) or ".." in site:
        raise SystemExit("Use a valid site name in this bench.")
    if not Path(site, "site_config.json").is_file():
        raise SystemExit("This site does not exist in the current bench/sites directory.")
    data = ServiceChange.model_validate(json.loads(Path(filename).read_text()))
    frappe.init(site=site)
    frappe.connect()
    try:
        frappe.set_user("Administrator")
        result = change_service(data)
        frappe.db.commit()
        print(json.dumps({key: result[key] for key in ("state", "revision", "export_policy")}))
    finally:
        frappe.destroy()


if __name__ == "__main__":
    main()
