from datetime import date, timedelta
from uuid import uuid4

import frappe

from daymark.core.documents import insert_owned
from daymark.onboarding.schemas import CampusSetup, SampleClass
from daymark.onboarding.services import sample_class, setup_campus


def user(email, owner=False):
    if not frappe.db.exists("User", email):
        frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": email.split("@")[0],
                "send_welcome_email": 0,
                "roles": [{"role": "Daymark User"}]
                + ([{"role": "Daymark Owner"}] if owner else []),
            }
        ).insert(ignore_permissions=True)
    return email


def school_fixtures(year=None):
    if not frappe.local.site.startswith("daymark-test.") or not frappe.conf.allow_tests:
        raise RuntimeError(
            "Integration fixtures require the disposable daymark-test.localhost site."
        )
    # Bulk synthetic fixtures exceed the native hourly user-creation quota. Only this
    # disposable test process gets a larger quota; site configuration is not changed.
    frappe.local.conf.throttle_user_limit = 100000
    frappe.set_user("Administrator")
    if frappe.db.get_single_value("System Settings", "enable_telemetry"):
        frappe.db.set_single_value("System Settings", "enable_telemetry", 0)
    suffix = uuid4().hex[:6]
    owner = user(f"owner-{suffix}@example.test", owner=True)
    teacher = user(f"teacher-{suffix}@example.test")
    other = user(f"outsider-{suffix}@example.test")
    frappe.set_user(owner)
    day = date.today()
    while day.weekday() > 4:
        day -= timedelta(days=1)
    year = year or day.year
    campuses, classes = [], []
    for code, label in [("LHR", "Lahore"), ("MUX", "Multan")]:
        campus = setup_campus(
            CampusSetup(
                school_name=f"Test school {suffix}",
                campus_name=label,
                abbreviation=code,
                academic_year=f"DM Test {year}",
                starts_on=date(year, 1, 1),
                ends_on=date(year, 12, 31),
                working_days=list(range(5)),
                idempotency_key=str(uuid4()),
            )
        )["campus"]
        school_class = sample_class(SampleClass(campus=campus, idempotency_key=str(uuid4())))[
            "school_class"
        ]
        campuses.append(campus)
        classes.append(school_class)
    insert_owned(
        "Daymark Campus Membership",
        {"campus": campuses[0], "user": teacher, "school_role": "Teacher", "active": 1},
    )
    insert_owned(
        "Daymark Teaching Assignment",
        {
            "campus": campuses[0],
            "school_class": classes[0],
            "teacher": teacher,
            "start_date": date(year, 1, 1),
        },
    )
    insert_owned(
        "Daymark Campus Membership",
        {"campus": campuses[1], "user": other, "school_role": "Teacher", "active": 1},
    )
    return {
        "owner": owner,
        "teacher": teacher,
        "outsider": other,
        "campus": campuses[0],
        "other_campus": campuses[1],
        "school_class": classes[0],
        "other_class": classes[1],
        "day": day,
    }
