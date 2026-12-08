"""Resumable native-record load fixture; dedicated disposable test site only.

Run from bench/sites with bench Python: script.py small|group /private/load.json.
School records use supported document/service operations. No accounting fixtures.
"""

import json
import secrets
import sys
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

import frappe
from frappe.utils.password import update_password

from daymark.core.context import authorize
from daymark.core.documents import insert_owned
from daymark.onboarding.schemas import CampusSetup, ClassSetup
from daymark.onboarding.services import create_class, setup_campus
from daymark.students.services import enroll_student
from daymark.tests.fixtures import user


def main():
    profile, filename = sys.argv[1:]
    if profile not in {"small", "group"}:
        raise SystemExit("Choose small or group.")
    output = Path(filename).resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[1]):
        raise SystemExit("Store fixture credentials outside the repository.")
    frappe.init(site="daymark-test.localhost")
    frappe.connect()
    assert frappe.conf.allow_tests and frappe.conf.daymark_demo and frappe.conf.mute_emails
    frappe.local.conf.throttle_user_limit = 100000
    day = date.today()
    while day.weekday() > 4:
        day -= timedelta(days=1)
    data = (
        json.loads(output.read_text())
        if output.exists()
        else {
            "run": uuid4().hex[:8],
            "profile": profile,
            "site": "daymark-test.localhost",
            "day": str(day),
            "campuses": [],
            "actors": [],
            "classes": [],
            "complete": False,
        }
    )
    assert data["profile"] == profile and data["site"] == "daymark-test.localhost"
    run = data["run"]
    output.parent.mkdir(parents=True, exist_ok=True)

    def checkpoint():
        frappe.db.commit()
        output.touch(mode=0o600, exist_ok=True)
        output.chmod(0o600)
        output.write_text(json.dumps(data, indent=2))

    frappe.set_user("Administrator")
    owner = user(f"load-owner-{run}@example.test", owner=True)
    count, classes, pupils, teachers = (1, 4, 25, 4) if profile == "small" else (20, 25, 40, 5)
    for index in range(count):
        frappe.set_user(owner)
        campus = setup_campus(
            CampusSetup(
                school_name=f"Load {run}",
                campus_name=f"Load campus {index + 1:02}",
                abbreviation=f"P{index + 1:02}",
                academic_year=f"Load {day.year} {run}",
                starts_on=date(day.year, 1, 1),
                ends_on=date(day.year, 12, 31),
                working_days=list(range(5)),
                idempotency_key=f"load-{run}-{index}",
            )
        )["campus"]
        if campus not in data["campuses"]:
            data["campuses"].append(campus)
        for n in range(teachers):
            email = f"load-{run}-{index}-{n}@example.test"
            if not any(actor["user"] == email for actor in data["actors"]):
                frappe.set_user("Administrator")
                user(email)
                password = secrets.token_urlsafe(24)
                update_password(email, password)
                insert_owned(
                    "Daymark Campus Membership",
                    {"campus": campus, "user": email, "school_role": "Teacher", "active": 1},
                )
                data["actors"].append({"user": email, "password": password, "campus": campus})
                checkpoint()
        frappe.set_user(owner)
        access = authorize(campus)
        for n in range(classes):
            school_class = create_class(
                ClassSetup(
                    campus=campus,
                    idempotency_key=f"load-{run}-{index}-{n}",
                    class_name=f"Grade {n + 1:02} A",
                    program="Load study " + run,
                    capacity=pupils,
                )
            )["school_class"]
            school = frappe.get_doc("Daymark Class", school_class)
            teacher = f"load-{run}-{index}-{n % teachers}@example.test"
            if not frappe.db.exists(
                "Daymark Teaching Assignment", {"school_class": school_class, "teacher": teacher}
            ):
                insert_owned(
                    "Daymark Teaching Assignment",
                    {
                        "campus": campus,
                        "school_class": school_class,
                        "teacher": teacher,
                        "start_date": date(day.year, 1, 1),
                    },
                )
            for roll in range(1, pupils + 1):
                if frappe.db.exists(
                    "Daymark Enrollment", {"school_class": school_class, "roll_number": roll}
                ):
                    continue
                enroll_student(
                    access,
                    school,
                    {
                        "first_name": f"Pupil {roll:02}",
                        "last_name": f"Load {index + 1:02}-{n + 1:02}",
                        "date_of_birth": date(day.year - 12, 1, 1),
                        "joining_date": date(day.year, 1, 1),
                    },
                    roll=roll,
                    starts_on=date(day.year, 1, 1),
                )
            if not any(row["name"] == school_class for row in data["classes"]):
                data["classes"].append(
                    {"name": school_class, "campus": campus, "teacher": teacher, "students": pupils}
                )
            checkpoint()
        print(
            f"{profile}: {index + 1}/{count} campuses, {len(data['classes']) * pupils} students committed",
            flush=True,
        )
    data["complete"] = True
    checkpoint()
    frappe.destroy()


if __name__ == "__main__":
    main()
