"""Trusted console: recover_owner.py SITE /private/verified-recovery.json.

Input is OwnerRecovery JSON, mode 0600, outside the repository. No password is
accepted as a command-line argument or printed, and no account is enabled here.
"""

import json
import re
import sys
from pathlib import Path

import frappe

from daymark.identity.operator_recovery import OwnerRecovery, recover


def main():
    site, filename = sys.argv[1:3]
    if (
        not re.fullmatch(r"[a-z0-9][a-z0-9.-]{2,120}", site)
        or ".." in site
        or not Path(site, "site_config.json").is_file()
    ):
        raise SystemExit("Use an existing site and run from bench/sites.")
    path = Path(filename).resolve()
    if path.is_relative_to(Path(__file__).resolve().parents[1]) or path.stat().st_mode & 0o077:
        raise SystemExit("Keep the input outside the repository with mode 0600.")
    try:
        data = OwnerRecovery.model_validate(json.loads(path.read_text()))
    except Exception:
        raise SystemExit(
            "Recovery input is invalid. Check the documented fields privately."
        ) from None
    frappe.init(site=site)
    frappe.connect()
    try:
        frappe.set_user("Administrator")
        result = recover(data)
        frappe.db.commit()
        print(json.dumps(result))
    except Exception:
        frappe.db.rollback()
        raise SystemExit(
            "Recovery was not completed. Privately verify the account, permissions and recovery reference; no diagnostic payload was printed."
        ) from None
    finally:
        frappe.destroy()


if __name__ == "__main__":
    main()
