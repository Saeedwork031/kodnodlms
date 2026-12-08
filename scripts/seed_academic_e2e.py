"""Private synthetic academic, student and multi-child guardian browser fixture."""

import json
import secrets
import sys
from pathlib import Path
from uuid import uuid4

import frappe
from frappe.utils.password import update_password

from daymark.core.documents import insert_owned
from daymark.fees.schemas import FinanceSetup, InvoiceCommand, PaymentCommand
from daymark.fees.services import collect_payment, create_invoice, demo_setup
from daymark.identity.schemas import LinkCommand
from daymark.identity.services import link_student
from daymark.tests.fixtures import school_fixtures, user


def main():
    output = Path(sys.argv[1]).resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[1]):
        raise SystemExit("Keep private credentials outside the repository.")
    frappe.init(site="daymark-test.localhost")
    frappe.connect()
    assert frappe.conf.allow_tests and frappe.conf.daymark_demo and frappe.conf.mute_emails
    school = school_fixtures()
    suffix = uuid4().hex[:8]
    accounts = {"owner": school["owner"], "teacher": school["teacher"]}
    for name, role in [("substitute", "Teacher"), ("student", "Student"), ("guardian", "Guardian")]:
        accounts[name] = user(f"{name}-{suffix}@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {"campus": school["campus"], "user": accounts[name], "school_role": role, "active": 1},
        )
    insert_owned(
        "Daymark Teaching Assignment",
        {
            "campus": school["campus"],
            "school_class": school["school_class"],
            "teacher": accounts["substitute"],
            "start_date": school["day"].replace(month=1, day=1),
        },
    )
    students = [
        frappe.db.get_value(
            "Student", {"custom_daymark_campus": school["campus"], "first_name": first}, "name"
        )
        for first in ["Ayesha", "Hamza"]
    ]
    guardian = frappe.get_doc(
        {
            "doctype": "Guardian",
            "guardian_name": "Synthetic Family Guardian",
            "email_address": accounts["guardian"],
            "custom_daymark_campus": school["campus"],
        }
    ).insert(ignore_permissions=True)
    for student in students:
        doc = frappe.get_doc("Student", student)
        doc.append("guardians", {"guardian": guardian.name, "relation": "Mother"})
        if student == students[0]:
            doc.student_email_id = accounts["student"]
        doc.save(ignore_permissions=True)
        link_student(
            LinkCommand(
                campus=school["campus"],
                idempotency_key=str(uuid4()),
                kind="Guardian",
                user=accounts["guardian"],
                student=student,
                guardian=guardian.name,
                verified=True,
                reason="Verified synthetic family fixture",
            )
        )
    link_student(
        LinkCommand(
            campus=school["campus"],
            idempotency_key=str(uuid4()),
            kind="Student",
            user=accounts["student"],
            student=students[0],
            verified=True,
            reason="Verified synthetic learner fixture",
        )
    )
    demo_setup(
        FinanceSetup(
            campus=school["campus"],
            idempotency_key=str(uuid4()),
            company_name="Academic Browser " + suffix,
            abbreviation=suffix.upper(),
        )
    )
    for student, amount in zip(students, [5000, 7000], strict=True):
        invoice = create_invoice(
            InvoiceCommand(
                campus=school["campus"],
                idempotency_key=str(uuid4()),
                student=student,
                amount=amount,
                label="Tuition fee",
                posting_date=school["day"],
                due_date=school["day"],
                charge_reference="academic-browser-" + student,
            )
        )
        if student == students[0]:
            collect_payment(
                PaymentCommand(
                    campus=school["campus"],
                    idempotency_key=str(uuid4()),
                    student=student,
                    invoice=invoice.name,
                    amount=3000,
                    posting_date=school["day"],
                )
            )
    credentials = {}
    for role, account in accounts.items():
        password = secrets.token_urlsafe(28)
        update_password(account, password)
        credentials[role] = {"user": account, "password": password}
    school.update(
        site="daymark-test.localhost",
        accounts=credentials,
        students=students,
        guardian_record=guardian.name,
    )
    frappe.db.commit()
    output.touch(mode=0o600, exist_ok=True)
    output.chmod(0o600)
    output.write_text(json.dumps(school, indent=2, default=str))
    frappe.destroy()
    print("Synthetic academic browser fixture saved privately.")


if __name__ == "__main__":
    main()
