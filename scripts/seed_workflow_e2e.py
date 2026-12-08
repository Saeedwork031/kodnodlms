"""Seed private synthetic HR/accounting/admission browser identities, no real records."""

import base64
import io
import json
import secrets
import sys
from datetime import date
from pathlib import Path
from uuid import uuid4

import frappe
from frappe.utils.password import update_password
from PIL import Image

from daymark.accounting.policies import configure
from daymark.accounting.schemas import PolicyCommand
from daymark.core.documents import insert_owned
from daymark.employees.schemas import EmployeeCommand
from daymark.employees.services import create
from daymark.fees.configuration import settings_for
from daymark.tests.fixtures import user
from daymark.tests.test_people import people_fixture


def main():
    output = Path(sys.argv[1]).resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[1]):
        raise SystemExit("Keep private credentials outside the repository.")
    frappe.init(site="daymark-test.localhost")
    frappe.connect()
    assert frappe.conf.allow_tests and frappe.conf.daymark_demo and frappe.conf.mute_emails

    class Fixture:
        pass

    fixture = Fixture()
    people_fixture(fixture)
    school = fixture.school
    accountant = user("browser-import-" + uuid4().hex[:12] + "@example.test")
    principal = user("browser-exit-" + uuid4().hex[:12] + "@example.test")
    insert_owned(
        "Daymark Campus Membership",
        {"campus": school["campus"], "user": principal, "school_role": "Principal", "active": 1},
    )
    insert_owned(
        "Daymark Campus Membership",
        {"campus": school["campus"], "user": accountant, "school_role": "Accountant", "active": 1},
    )
    config = settings_for(school["campus"])
    opening = frappe.db.get_value(
        "Account", {"company": config.company, "account_type": "Temporary", "is_group": 0}, "name"
    )
    configure(
        PolicyCommand(
            campus=school["campus"],
            idempotency_key=str(uuid4()),
            principal_limit=10000,
            approval_days=7,
            journal_accounts=[config.cash_account],
            opening_account=opening,
            reason="Approved synthetic browser opening policy",
        )
    )
    frappe.set_user(fixture.hr)
    employee = create(
        EmployeeCommand(
            campus=school["campus"],
            idempotency_key=str(uuid4()),
            first_name="Browser",
            last_name="Teacher",
            date_of_birth=date(1990, 1, 1),
            gender="Female",
            date_of_joining=fixture.year_start,
            user=school["teacher"],
            manager=school["owner"],
            employee_number="WEB-001",
        )
    )["employee"]
    accounts = {}
    frappe.set_user(school["owner"])
    from daymark.inventory.configuration import configure as configure_store
    from daymark.inventory.configuration import create_item
    from daymark.inventory.schemas import CatalogCommand, ConfigureCommand

    configure_store(
        ConfigureCommand(
            campus=school["campus"],
            idempotency_key=str(uuid4()),
            warehouse_name="Browser campus store",
            adjustment_account=frappe.db.get_value(
                "Company", config.company, "stock_adjustment_account"
            ),
        )
    )
    create_item(
        CatalogCommand(
            campus=school["campus"],
            idempotency_key=str(uuid4()),
            sku="WEB-BOOK",
            title="Browser Mathematics Book",
            selling_price="3500",
        )
    )
    for role, identity in {
        "owner": school["owner"],
        "hr": fixture.hr,
        "accountant": accountant,
        "teacher": school["teacher"],
        "principal": principal,
    }.items():
        password = secrets.token_urlsafe(28)
        update_password(identity, password)
        accounts[role] = {"user": identity, "password": password}
    picture = io.BytesIO()
    Image.new("RGB", (20, 20), "lightblue").save(picture, format="PNG")
    school.update(
        site="daymark-test.localhost",
        accounts=accounts,
        employee=employee,
        student=frappe.db.get_value(
            "Student", {"custom_daymark_campus": school["campus"], "first_name": "Ayesha"}, "name"
        ),
        image=base64.b64encode(picture.getvalue()).decode(),
    )
    frappe.db.commit()
    output.touch(mode=0o600, exist_ok=True)
    output.chmod(0o600)
    output.write_text(json.dumps(school, default=str, indent=2))
    frappe.destroy()
    print("Created synthetic workflow browser fixture; credentials saved privately.")


if __name__ == "__main__":
    main()
