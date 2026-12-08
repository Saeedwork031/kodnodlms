from dataclasses import dataclass

import frappe

from daymark.core.errors import require

MANAGERS = {"Owner", "Principal", "Coordinator"}
MODULE_ROLES = {
    "school": MANAGERS | {"Admissions"},
    "attendance": MANAGERS | {"Teacher"},
    "students": MANAGERS | {"Admissions", "Teacher"},
    "fees": {"Owner", "Principal", "Cashier", "Accountant"},
    "accounting": {"Owner", "Principal", "Accountant"},
    "inventory": MANAGERS | {"Inventory", "Procurement", "Accountant"},
    "purchasing": {"Owner", "Principal", "Procurement", "Inventory", "Accountant"},
    "sales": {"Owner", "Principal", "Cashier", "Accountant", "Inventory"},
    "people": {"Owner", "Principal", "HR"},
    "payroll": {"Owner", "Principal", "HR", "Accountant"},
    "transport": MANAGERS | {"Transport", "Accountant"},
    "fleet": MANAGERS | {"Transport", "Accountant"},
    "learning": MANAGERS | {"Teacher", "Student"},
    "reports": MANAGERS | {"Accountant", "Teacher", "HR", "Inventory", "Transport"},
}
EMPLOYMENT_ROLES = {
    "Principal",
    "Teacher",
    "Coordinator",
    "Admissions",
    "Cashier",
    "Accountant",
    "Inventory",
    "Procurement",
    "HR",
    "Transport",
}


def active_roles(user, campus):
    roles = set(
        frappe.get_all(
            "Daymark Campus Membership",
            filters={"user": user, "campus": campus, "active": 1},
            pluck="school_role",
        )
    )
    # Enforce effective exit synchronously even when the daily worker is unavailable.
    if frappe.db.exists("DocType", "Daymark Employee Profile"):
        from frappe.utils import today

        if frappe.db.exists(
            "Daymark Employee Profile",
            {"campus": campus, "user": user, "exit_date": ["<", today()]},
        ):
            roles -= EMPLOYMENT_ROLES
    return roles


@dataclass(frozen=True)
class Access:
    user: str
    campus: str
    roles: frozenset[str]
    support_read_only: bool = False

    @property
    def manager(self):
        return bool(self.roles & MANAGERS)


def signed_in():
    user = frappe.session.user
    require(user and user != "Guest", "Please sign in to continue.", "UNAUTHENTICATED", 401)
    return user


def accessible_campuses(user=None):
    user = user or signed_in()
    from daymark.identity.support import grants, is_operator

    if is_operator(user):
        return sorted({row.campus for row in grants(user)})
    if user == "Administrator":
        return frappe.get_all("Daymark Campus", filters={"active": 1}, pluck="name")
    campuses = frappe.get_all(
        "Daymark Campus Membership", filters={"user": user, "active": 1}, pluck="campus"
    )
    return sorted({campus for campus in campuses if active_roles(user, campus)})


def authorize(campus, module=None):
    user = signed_in()
    from daymark.identity.support import grants, is_operator
    from daymark.onboarding.access import check_access

    support = is_operator(user)
    if support:
        require(
            grants(user, campus) and module in {None, "school", "students", "attendance"},
            "No current support grant permits this classroom access.",
            "FORBIDDEN",
            403,
        )
        roles = {"Coordinator"}
    elif user == "Administrator":
        roles = {"Owner"}
    else:
        roles = active_roles(user, campus)
    require(bool(roles), "You do not have access to this campus.", "FORBIDDEN", 403)
    check_access(roles)
    require(
        frappe.db.exists("Daymark Campus", {"name": campus, "active": 1}),
        "This campus is unavailable.",
        "NOT_FOUND",
        404,
    )
    if module:
        require(
            bool(roles & MODULE_ROLES[module]),
            "Your role cannot perform this action.",
            "FORBIDDEN",
            403,
        )
    access = Access(user, campus, frozenset(roles), support)
    if support:
        from daymark.core.commands import audit

        audit(
            access,
            "support.read",
            "Daymark Campus",
            campus,
            {"module": module or "classroom", "readonly": True},
        )
        if getattr(frappe.local, "request", None):
            frappe.local.flags.commit = True
    return access


def authorize_class(access, school_class, school_date):
    row = frappe.db.get_value(
        "Daymark Class", school_class, ["name", "campus", "academic_year", "active"], as_dict=True
    )
    require(
        row and row.campus == access.campus and row.active,
        "This class is unavailable.",
        "NOT_FOUND",
        404,
    )
    if not access.manager and "Admissions" not in access.roles:
        assignments = frappe.get_all(
            "Daymark Teaching Assignment",
            filters={
                "campus": access.campus,
                "school_class": school_class,
                "teacher": access.user,
                "start_date": ["<=", school_date],
            },
            fields=["end_date"],
        )
        substitute = (
            frappe.db.exists(
                "Daymark Lesson",
                {
                    "campus": access.campus,
                    "school_class": school_class,
                    "substitute": access.user,
                    "school_date": school_date,
                },
            )
            if frappe.db.exists("DocType", "Daymark Lesson")
            else False
        )
        require(
            substitute
            or any(not a.end_date or str(a.end_date) >= str(school_date) for a in assignments),
            "You are not assigned to this class.",
            "FORBIDDEN",
            403,
        )
    return row


def require_roles(access, *roles):
    require(
        bool(access.roles.intersection(roles)),
        "Your role cannot perform this action.",
        "FORBIDDEN",
        403,
    )
