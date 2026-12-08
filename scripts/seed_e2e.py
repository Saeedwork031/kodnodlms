"""Create a fresh synthetic school for real browser tests. Run from bench/sites.

../env/bin/python /path/to/daymark/scripts/seed_e2e.py /private/path/e2e.json
Only the dedicated disposable site is accepted. The output contains passwords.
"""

import json
import secrets
import sys
from pathlib import Path
from uuid import uuid4

import frappe
from frappe.utils.password import update_password

from daymark.core.documents import insert_owned
from daymark.fees.configuration import settings_for
from daymark.fees.schemas import FinanceSetup
from daymark.fees.services import demo_setup
from daymark.tests.fixtures import school_fixtures, user


def main():
    output = Path(sys.argv[1]).resolve()
    repo = Path(__file__).resolve().parents[1]
    if output.is_relative_to(repo):
        raise SystemExit("Keep the credentials file outside the delivered repository.")
    frappe.init(site="daymark-test.localhost")
    frappe.connect()
    if not frappe.conf.allow_tests or not frappe.conf.daymark_demo:
        raise SystemExit("A disposable test/demo site is required.")
    fixture = school_fixtures()
    demo_setup(
        FinanceSetup(
            campus=fixture["campus"],
            idempotency_key=str(uuid4()),
            company_name="Daymark Browser " + uuid4().hex[:8],
            abbreviation=uuid4().hex[:7].upper(),
        )
    )
    accounts = {}
    fixture["invitee"] = user("browser-invitee-" + uuid4().hex[:8] + "@example.test")
    fixture["reviewer"] = user("browser-reviewer-" + uuid4().hex[:8] + "@example.test")
    insert_owned(
        "Daymark Campus Membership",
        {
            "campus": fixture["campus"],
            "user": fixture["reviewer"],
            "school_role": "Principal",
            "active": 1,
        },
    )
    config = settings_for(fixture["campus"])
    expense = next(
        row
        for row in frappe.get_all(
            "Account",
            filters={"company": config.company, "is_group": 0, "root_type": "Expense"},
            fields=["name", "account_name", "account_type"],
        )
        if row.account_type not in {"Stock", "Cost of Goods Sold"}
    )
    fixture["expense_account"], fixture["expense_label"] = expense.name, expense.account_name
    frappe.set_user("Administrator")
    fixture["operator"] = "browser-operator-" + uuid4().hex[:8] + "@example.test"
    frappe.get_doc(
        {
            "doctype": "User",
            "email": fixture["operator"],
            "first_name": "Browser Support",
            "enabled": 1,
            "send_welcome_email": 0,
            "roles": [{"role": "Daymark Operator"}],
        }
    ).insert(ignore_permissions=True)
    for role in ["owner", "teacher", "outsider", "reviewer", "operator"]:
        password = secrets.token_urlsafe(24)
        update_password(fixture[role], password)
        accounts[role] = {"user": fixture[role], "password": password}
    student = frappe.db.get_value(
        "Student", {"custom_daymark_campus": fixture["campus"], "first_name": "Ayesha"}, "name"
    )
    fixture.update(accounts=accounts, student=student, site="daymark-test.localhost")
    frappe.db.commit()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.touch(mode=0o600, exist_ok=True)
    output.chmod(0o600)
    output.write_text(json.dumps(fixture, default=str, indent=2))
    frappe.destroy()
    print("Fresh disposable E2E school created; private fixture file saved.")


if __name__ == "__main__":
    main()
