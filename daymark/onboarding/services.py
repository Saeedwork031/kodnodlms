import hashlib
import json
from datetime import timedelta

import frappe
from frappe.utils import getdate

from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import authorize, require_roles, signed_in
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.onboarding.schemas import CampusSetup, ClassSetup, SampleClass

SAMPLES = [
    "Ayesha Ali",
    "Hamza Ahmed",
    "Fatima Noor",
    "Ibrahim Khan",
    "Maryam Hassan",
    "Zain Malik",
    "Hania Shah",
    "Bilal Raza",
]


def setup_campus(data: CampusSetup):
    user = signed_in()
    from daymark.onboarding.access import check_setup

    check_setup(user)
    require(
        user == "Administrator" or "Daymark Owner" in frappe.get_roles(user),
        "Only the school owner can set up a campus.",
        "FORBIDDEN",
        403,
    )
    name = stable_id(frappe.local.site, user, "campus", data.idempotency_key)
    fingerprint = hashlib.sha256(
        json.dumps(data.model_dump(mode="json"), sort_keys=True).encode()
    ).hexdigest()
    if frappe.db.exists("Daymark Campus", name):
        doc = frappe.get_doc("Daymark Campus", name)
        require(
            doc.setup_fingerprint == fingerprint,
            "This setup key was already used for different details.",
            "CONFLICT",
            409,
        )
        return {"campus": name}
    if not frappe.db.exists("Academic Year", data.academic_year):
        frappe.get_doc(
            {
                "doctype": "Academic Year",
                "academic_year_name": data.academic_year,
                "year_start_date": data.starts_on,
                "year_end_date": data.ends_on,
            }
        ).insert(ignore_permissions=True)
    else:
        year = frappe.get_doc("Academic Year", data.academic_year)
        require(
            getdate(year.year_start_date) == data.starts_on
            and getdate(year.year_end_date) == data.ends_on,
            "This academic session already has different dates.",
            "CONFLICT",
            409,
        )
    # Holiday List uses this label as its primary key. Keep the complete stable
    # campus identity: short prefixes collide as schools and test sites grow.
    calendar_name = f"{data.abbreviation[:12]} {data.academic_year[:70]} {name}"
    holidays = []
    day = data.starts_on
    while day <= data.ends_on:
        if day.weekday() not in data.working_days:
            holidays.append({"holiday_date": day, "description": "Weekly holiday", "weekly_off": 1})
        day += timedelta(days=1)
    calendar = frappe.get_doc(
        {
            "doctype": "Holiday List",
            "holiday_list_name": calendar_name,
            "from_date": data.starts_on,
            "to_date": data.ends_on,
            "holidays": holidays,
        }
    ).insert(ignore_permissions=True)
    campus = insert_owned(
        "Daymark Campus",
        {
            "campus_name": data.campus_name,
            "school_name": data.school_name,
            "abbreviation": data.abbreviation,
            "academic_year": data.academic_year,
            "currency": "PKR",
            "timezone": "Asia/Karachi",
            "active": 1,
            "holiday_list": calendar.name,
            "working_days": frappe.as_json(data.working_days),
            "is_demo": int(bool(frappe.conf.get("daymark_demo"))),
            "setup_step": 1,
            "setup_fingerprint": fingerprint,
        },
        name=name,
    )
    insert_owned(
        "Daymark Campus Membership",
        {"campus": name, "user": user, "school_role": "Owner", "active": 1},
    )
    access = authorize(name)
    from daymark.academics.calendar import retain_current

    retain_current(name)
    audit(access, "campus.created", campus.doctype, name, {"academic_year": data.academic_year})
    return {"campus": name}


def create_class(data: ClassSetup):
    access = authorize(data.campus, "school")
    require_roles(access, "Owner", "Principal", "Coordinator")
    return execute(
        access,
        "class.create",
        data.idempotency_key,
        data.model_dump(mode="json"),
        lambda: _create_class(
            access, data.class_name, data.program, data.capacity, data.academic_year
        ),
    )


def _create_class(access, label, program, capacity=40, academic_year=None):
    campus = frappe.get_doc("Daymark Campus", access.campus)
    from daymark.academics.calendar import session_for

    year = academic_year or campus.academic_year
    session_for(access.campus, year)
    exists = frappe.db.get_value(
        "Daymark Class",
        {"campus": campus.name, "class_name": label, "academic_year": year},
        "name",
    )
    require(
        not exists, "This class already exists in the selected campus/session.", "CONFLICT", 409
    )
    if not frappe.db.exists("Program", program):
        frappe.get_doc({"doctype": "Program", "program_name": program}).insert(
            ignore_permissions=True
        )
    group = frappe.get_doc(
        {
            "doctype": "Student Group",
            "student_group_name": f"{label[:40]} · {campus.abbreviation[:8]} · {stable_id(campus.name, label, year)}",
            "group_based_on": "Batch",
            "academic_year": year,
            "program": program,
            "max_strength": capacity,
            "custom_daymark_campus": campus.name,
        }
    ).insert(ignore_permissions=True)
    school_class = insert_owned(
        "Daymark Class",
        {
            "campus": campus.name,
            "class_name": label,
            "academic_year": year,
            "program": program,
            "student_group": group.name,
            "capacity": capacity,
            "active": 1,
        },
    )
    campus.setup_step = max(campus.setup_step, 2)
    save_owned(campus)
    audit(access, "class.created", school_class.doctype, school_class.name, {"class_name": label})
    return {"school_class": school_class.name}


def sample_class(data: SampleClass):
    access = authorize(data.campus, "school")
    campus = frappe.get_doc("Daymark Campus", data.campus)
    require(
        frappe.conf.get("daymark_demo") and campus.is_demo,
        "Sample students are available only in an isolated demo site.",
        "FORBIDDEN",
        403,
    )

    def action():
        from daymark.students.services import enroll_student

        result = _create_class(access, "Grade 7 A", "Grade 7")
        school_class = frappe.get_doc("Daymark Class", result["school_class"])
        year_start = frappe.db.get_value("Academic Year", campus.academic_year, "year_start_date")
        for index, name in enumerate(SAMPLES, 1):
            first, last = name.split(" ", 1)
            enroll_student(
                access,
                school_class,
                {
                    "first_name": first,
                    "last_name": last,
                    "student_email_id": f"sample-{campus.name[:8]}-{index}@example.test",
                    "date_of_birth": "2013-03-15",
                    "joining_date": year_start,
                },
                roll=index,
                starts_on=year_start,
            )
        return result | {"student_count": 8}

    return execute(access, "class.sample", data.idempotency_key, data.model_dump(), action)
