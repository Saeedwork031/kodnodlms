"""Real parallel HTTP writes on a fresh, muted disposable synthetic school.

Run from bench/sites using bench Python. Credentials never leave this process.
"""

import json
import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import frappe
import requests
from frappe.utils.password import update_password

from daymark.academics.schemas import MasterCommand
from daymark.academics.services import master
from daymark.core.documents import insert_owned
from daymark.courses import services as courses
from daymark.courses.schemas import CourseCommand, OutlineCommand, PublishCommand
from daymark.employees import services as employees
from daymark.employees.schemas import EmployeeCommand, PolicyCommand
from daymark.fees.schemas import InvoiceCommand
from daymark.fees.transactions import create_invoice
from daymark.inventory.movements import move
from daymark.inventory.schemas import MoveCommand
from daymark.sales import returns
from daymark.sales import services as sales
from daymark.sales.schemas import ReturnCommand, SaleCommand
from daymark.tests.fixtures import user
from daymark.tests.test_inventory import inventory_fixture

BASE = "http://127.0.0.1:8017"
SITE = "daymark-test.localhost"


def main():
    output = Path(sys.argv[1]).resolve()
    frappe.init(site=SITE)
    frappe.connect()
    assert frappe.conf.allow_tests and frappe.conf.daymark_demo and frappe.conf.mute_emails
    f = SimpleNamespace()
    inventory_fixture(f)
    campus = f.school["campus"]
    day = f.school["day"]

    def command(**kw):
        return {"campus": campus, "idempotency_key": str(uuid4()), **kw}

    owner, teacher = f.school["owner"], f.school["teacher"]
    password = "Dmk-" + secrets.token_urlsafe(24)
    for account in [owner, teacher]:
        update_password(account, password, logout_all_sessions=True)
    student = frappe.db.get_value(
        "Daymark Enrollment", {"school_class": f.school["school_class"]}, "student"
    )
    learner = user("concurrent-learner-" + uuid4().hex[:10] + "@example.test")
    insert_owned(
        "Daymark Campus Membership",
        {"campus": campus, "user": learner, "school_role": "Student", "active": 1},
    )
    insert_owned(
        "Daymark Student User",
        {"campus": campus, "user": learner, "student": student, "active": 1, "verified_by": owner},
    )
    subject = master(MasterCommand(**command(), kind="Course", title="Concurrent mathematics"))[
        "name"
    ]
    room = master(MasterCommand(**command(), kind="Room", title="Concurrent room"))["name"]
    course = courses.create(
        CourseCommand(
            **command(),
            school_class=f.school["school_class"],
            title="Concurrent class learning",
            introduction="Verified enrollment synchronization.",
            description="A real synthetic native learning course.",
        )
    )["course_link"]
    chapter = courses.outline(
        OutlineCommand(
            **command(),
            course_link=course,
            expected_revision=1,
            kind="Chapter",
            title="Introduction",
        )
    )["name"]
    courses.outline(
        OutlineCommand(
            **command(),
            course_link=course,
            expected_revision=2,
            kind="Lesson",
            chapter=chapter,
            title="First lesson",
            body="Read and practice this synthetic lesson.",
        )
    )
    courses.publish(
        PublishCommand(**command(), course_link=course, expected_revision=3, published=True)
    )
    item = f.items[0]["item"]
    move(
        MoveCommand(
            **command(),
            kind="Material Receipt",
            reason="Approved synthetic concurrency stock",
            lines=[{"item": item, "quantity": 2, "unit_cost": "2000"}],
        )
    )
    sale = sales.create(
        SaleCommand(
            **command(),
            student=student,
            lines=[{"item": item, "quantity": 1}],
            reason="Synthetic sale for credit race",
        )
    )
    delivery = frappe.get_doc("Delivery Note", sale["delivery"])
    credit = returns.return_goods(
        ReturnCommand(
            **command(),
            sale=sale["sale"],
            lines=[{"source_line": delivery.items[0].name, "quantity": 1}],
            reason="Approved synthetic component return",
        )
    )["credit_note"]
    invoice = create_invoice(
        InvoiceCommand(
            **command(),
            student=student,
            label="Tuition",
            amount="4600",
            posting_date=day,
            due_date=day + timedelta(days=7),
            charge_reference=str(uuid4()),
        )
    ).name
    start = date(day.year, 1, 1)
    employees.configure(
        PolicyCommand(
            **command(),
            title="Explicit concurrency staff policy",
            effective_from=start,
            daily_hours=8,
            leave_year_start_month=1,
            annual_paid_days=2,
            proration="Working Days",
            deposit_percent=10,
            deposit_cap=30000,
        )
    )
    employee = employees.create(
        EmployeeCommand(
            **command(),
            first_name="Concurrent",
            last_name="Teacher",
            date_of_birth=date(1990, 1, 1),
            gender="Female",
            date_of_joining=start,
            user=teacher,
            manager=owner,
            employee_number="CONCURRENT",
        )
    )["employee"]
    # Two separate Mon/Tue blocks in the same configured leave year, 1.5 days each.
    monday = start
    while monday.weekday() != 0:
        monday += timedelta(days=1)
    frappe.db.commit()

    sessions = []

    def login(account):
        s = requests.Session()
        s.headers["X-Frappe-Site-Name"] = SITE
        r = s.post(BASE + "/api/method/login", data={"usr": account, "pwd": password}, timeout=30)
        assert r.status_code == 200, "Synthetic sign-in failed"
        b = s.get(BASE + "/api/method/daymark.api.v1.session.bootstrap", timeout=30).json()[
            "message"
        ]["data"]
        s.headers["X-Frappe-CSRF-Token"] = b["csrf_token"]
        sessions.append(s)
        return s

    def race(account, method, payloads):
        clients = [login(account), login(account)]
        gate = Barrier(2)

        def send(index):
            gate.wait(timeout=15)
            r = clients[index].post(
                BASE + "/api/method/daymark.api.v1." + method,
                json={"payload": payloads[index]},
                timeout=90,
            )
            body = r.json().get("message", {})
            return {
                "status": r.status_code,
                "ok": body.get("ok", False),
                "code": body.get("error", {}).get("code"),
            }

        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(send, range(2)))
        frappe.db.rollback()
        return result

    schedule = {
        "school_class": f.school["school_class"],
        "teacher": teacher,
        "course": subject,
        "room": room,
        "school_date": str(day),
        "starts_at": "14:00:00",
        "ends_at": "15:00:00",
    }
    scheduled = race(owner, "scheduling.create", [command(**schedule), command(**schedule)])
    assert sorted(r["status"] for r in scheduled) == [200, 409], (
        "Conflicting schedule did not serialize"
    )
    synced = race(owner, "courses.sync", [command(course_link=course), command(course_link=course)])
    assert all(r["ok"] for r in synced), "Concurrent enrollment sync failed"
    allocated = race(
        owner,
        "sales.allocate",
        [
            command(
                student=student,
                credit_note=credit,
                invoice=invoice,
                amount="3000",
                reason="Concurrent credit allocation check",
            )
            for _ in range(2)
        ],
    )
    assert sorted(r["status"] for r in allocated) == [200, 409], (
        "Credit balance was overspent or failed unexpectedly"
    )
    leave_payloads = [
        command(
            employee=employee,
            leave_kind="Paid",
            from_date=str(monday + timedelta(days=offset)),
            to_date=str(monday + timedelta(days=offset + 1)),
            half_day=True,
            half_day_date=str(monday + timedelta(days=offset)),
            reason="Concurrent leave balance reservation",
        )
        for offset in (0, 7)
    ]
    leaves = race(teacher, "leave.request", leave_payloads)
    assert sum(r["ok"] for r in leaves) == 1 and all(
        r["status"] in (200, 409, 422) for r in leaves
    ), "Leave balance was overspent or failed unexpectedly"
    native_course = frappe.db.get_value("Daymark Course Link", course, "course")
    reconciliation = {
        "native_schedules": frappe.db.count("Course Schedule", {"custom_daymark_campus": campus}),
        "lesson_records": frappe.db.count("Daymark Lesson", {"campus": campus}),
        "native_learning_enrollments": frappe.db.count(
            "LMS Enrollment", {"course": native_course, "member": learner}
        ),
        "course_mappings": frappe.db.count(
            "Daymark Course Enrollment", {"course_link": course, "student": student}
        ),
        "credit_allocations": frappe.db.count("Daymark Credit Allocation", {"campus": campus}),
        "fee_outstanding": str(frappe.db.get_value("Sales Invoice", invoice, "outstanding_amount")),
        "credit_outstanding": str(
            frappe.db.get_value("Sales Invoice", credit, "outstanding_amount")
        ),
        "leave_requests": frappe.db.count("Daymark Leave Request", {"employee": employee}),
        "reserved_leave_days": float(
            frappe.db.sql(
                "SELECT COALESCE(SUM(requested_days),0) FROM `tabDaymark Leave Request` WHERE employee=%s AND state=%s",
                (employee, "Pending"),
            )[0][0]
        ),
    }
    assert all(
        reconciliation[k] == 1
        for k in [
            "native_schedules",
            "lesson_records",
            "native_learning_enrollments",
            "course_mappings",
            "credit_allocations",
            "leave_requests",
        ]
    )
    assert (
        float(reconciliation["fee_outstanding"]) == 1600
        and float(reconciliation["credit_outstanding"]) == -500
        and reconciliation["reserved_leave_days"] == 1.5
    )
    for client in sessions:
        client.post(BASE + "/api/method/logout", timeout=30)
        client.close()
    output.write_text(
        json.dumps(
            {
                "status": "PASS",
                "measured_at": datetime.now(UTC).isoformat(),
                "site": SITE,
                "schedule_responses": scheduled,
                "sync_responses": synced,
                "credit_responses": allocated,
                "leave_responses": leaves,
                "reconciliation": reconciliation,
                "limitations": [
                    "Two simultaneous real HTTP requests per case; this is consistency verification, not a capacity benchmark."
                ],
            },
            indent=2,
        )
        + "\n"
    )
    frappe.destroy()
    print("PASS: schedule, enrollment, credit and leave concurrency; exact native reconciliation.")


if __name__ == "__main__":
    main()
