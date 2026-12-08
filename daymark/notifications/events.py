import frappe

from daymark.core.commands import enqueue


def guardians(campus, student):
    return frappe.get_all(
        "Daymark Guardian Link",
        filters={"campus": campus, "student": student, "verified": 1},
        pluck="guardian_user",
    )


def absence(access, register, entries):
    if register.register_kind != "Daily":
        return
    absent = {
        row["student"]: row["attendance"]
        for row in entries
        if row["attendance"].startswith("Absent")
    }
    if not absent:
        return
    # One scoped lookup for the whole register, including during concurrent load.
    links = frappe.get_all(
        "Daymark Guardian Link",
        filters={"campus": access.campus, "student": ["in", list(absent)], "verified": 1},
        fields=["student", "guardian_user"],
    )
    recipients = {}
    for link in links:
        recipients.setdefault(link.student, []).append(link.guardian_user)
    for student, users in recipients.items():
        enqueue(
            access,
            "attendance.absence",
            f"absence:{register.name}:{register.revision}:{student}",
            {
                "recipients": users,
                "student": student,
                "title": "Attendance update",
                "body": f"{register.school_date} · {absent[student]}. Open your child's school record for details.",
                "route": "/portal",
            },
        )


def role_event(access, topic, key, roles, title, route, exclude=None):
    users = frappe.get_all(
        "Daymark Campus Membership",
        filters={"campus": access.campus, "active": 1, "school_role": ["in", list(roles)]},
        pluck="user",
    )
    enqueue(
        access,
        topic,
        key,
        {
            "recipients": sorted(set(users) - set(exclude or [])),
            "required_roles": list(roles),
            "title": title,
            "route": route,
        },
    )


def rider_event(access, assignment, key, title):
    from daymark.core.context import EMPLOYMENT_ROLES

    if assignment.rider_kind == "Student":
        users = guardians(access.campus, assignment.student)
        users += frappe.get_all(
            "Daymark Student User",
            filters={"campus": access.campus, "student": assignment.student, "active": 1},
            pluck="user",
        )
        payload = {
            "recipients": sorted(set(users)),
            "student": assignment.student,
            "required_roles": ["Guardian", "Student"],
            "route": "/portal",
            "body": "Open your school record for the assigned route, stop and pickup time.",
        }
    else:
        user = frappe.db.get_value(
            "Daymark Employee Profile",
            {"campus": access.campus, "employee": assignment.employee},
            "user",
        )
        payload = {
            "recipients": [user] if user else [],
            "required_roles": sorted(EMPLOYMENT_ROLES | {"Owner"}),
            "route": "/payslips",
            "body": "Your staff transport assignment changed. The transport office can confirm pickup details; posted deductions appear on your payslip.",
        }
    enqueue(access, "transport.changed", key, payload | {"title": title})


def route_event(access, route, starts_on, key, title, kind=None, stop=None):
    rows = frappe.get_all(
        "Daymark Rider Assignment",
        filters={
            "campus": access.campus,
            "route": route,
            "state": "Active",
            "to_date": [">=", starts_on],
            **({"rider_kind": kind} if kind else {}),
            **({"stop_code": stop} if stop else {}),
        },
        fields=["name", "rider_kind", "student", "employee"],
    )
    for row in rows:
        rider_event(access, row, key + ":" + row.name, title)
