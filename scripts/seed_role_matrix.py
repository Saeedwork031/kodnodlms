"""Seed isolated identities for every product role; write credentials outside the repo."""

import json
import secrets
import sys
from pathlib import Path
from uuid import uuid4

import frappe
from frappe.utils.password import update_password

from daymark.core.documents import insert_owned
from daymark.fees.configuration import demo_setup
from daymark.fees.schemas import FinanceSetup
from daymark.inventory.configuration import configure
from daymark.inventory.schemas import ConfigureCommand
from daymark.tests.fixtures import school_fixtures, user


def main():
    output = Path(sys.argv[1]).resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[1]):
        raise SystemExit("Keep private credentials outside the delivered repository.")
    frappe.init(site="daymark-test.localhost")
    frappe.connect()
    assert frappe.conf.allow_tests and frappe.conf.daymark_demo and frappe.conf.mute_emails
    school = school_fixtures()
    code = uuid4().hex[:6].upper()
    demo_setup(
        FinanceSetup(
            campus=school["campus"],
            idempotency_key=str(uuid4()),
            company_name="Role matrix " + code,
            abbreviation=code,
        )
    )
    company = frappe.db.get_value("Daymark Campus", school["campus"], "company")
    configure(
        ConfigureCommand(
            campus=school["campus"],
            idempotency_key=str(uuid4()),
            warehouse_name="Role matrix store",
            adjustment_account=frappe.db.get_value("Company", company, "stock_adjustment_account"),
        )
    )
    student = frappe.db.get_value("Daymark Enrollment", {"campus": school["campus"]}, "student")
    accounts = {}
    for role in [
        "Owner",
        "Principal",
        "Coordinator",
        "Admissions",
        "Teacher",
        "Cashier",
        "Accountant",
        "Inventory",
        "Procurement",
        "HR",
        "Transport",
        "Student",
        "Guardian",
        "Operator",
    ]:
        frappe.set_user("Administrator")
        name = "matrix-" + role.lower() + "-" + uuid4().hex[:8] + "@example.test"
        if role == "Operator":
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": name,
                    "first_name": "Matrix operator",
                    "send_welcome_email": 0,
                    "enabled": 1,
                    "roles": [{"role": "Daymark Operator"}],
                }
            ).insert(ignore_permissions=True)
        else:
            user(name, owner=role == "Owner")
            insert_owned(
                "Daymark Campus Membership",
                {"campus": school["campus"], "user": name, "school_role": role, "active": 1},
            )
        if role == "Teacher":
            insert_owned(
                "Daymark Teaching Assignment",
                {
                    "campus": school["campus"],
                    "school_class": school["school_class"],
                    "teacher": name,
                    "start_date": str(school["day"].replace(month=1, day=1)),
                },
            )
        if role == "Student":
            insert_owned(
                "Daymark Student User",
                {
                    "campus": school["campus"],
                    "student": student,
                    "user": name,
                    "active": 1,
                    "verified_by": school["owner"],
                },
            )
        if role == "Guardian":
            insert_owned(
                "Daymark Guardian Link",
                {
                    "campus": school["campus"],
                    "student": student,
                    "guardian_user": name,
                    "verified": 1,
                    "verified_by": school["owner"],
                },
            )
        password = secrets.token_urlsafe(24)
        update_password(name, password)
        accounts[role] = {"user": name, "password": password}
    school.update(
        accounts=accounts,
        student=student,
        site="daymark-test.localhost",
        other_site="daymark-other.localhost",
    )
    frappe.db.commit()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.touch(mode=0o600, exist_ok=True)
    output.chmod(0o600)
    output.write_text(json.dumps(school, default=str, indent=2))
    frappe.destroy()
    print("Created fourteen isolated role accounts; credentials saved privately.")


if __name__ == "__main__":
    main()
