from contextlib import contextmanager
from contextvars import ContextVar

import frappe

from daymark.core.errors import require
from daymark.core.permissions import is_daymark_user

_scope = ContextVar("daymark_hr_read", default=None)


@contextmanager
def employee_read(campus, employee):
    require(
        frappe.db.exists("Daymark Employee Profile", {"campus": campus, "employee": employee}),
        "Employee unavailable.",
        "NOT_FOUND",
        404,
    )
    token = _scope.set((campus, employee))
    try:
        yield
    finally:
        _scope.reset(token)


def permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = _scope.get()
    return bool(
        scope
        and ptype in {"read", "select"}
        and doc.name == scope[1]
        and doc.custom_daymark_campus == scope[0]
    )


def query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = _scope.get()
    return "`tabEmployee`.name = " + frappe.db.escape(scope[1]) if scope else "1=0"


def salary_permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = _scope.get()
    return bool(
        scope
        and ptype in {"read", "select"}
        and doc.employee == scope[1]
        and doc.custom_daymark_campus == scope[0]
    )


def structure_permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = _scope.get()
    return bool(
        scope
        and ptype in {"read", "select"}
        and doc.custom_daymark_campus == scope[0]
        and frappe.db.exists(
            "Daymark Payroll Settings", {"campus": scope[0], "salary_structure": doc.name}
        )
    )


def structure_query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = _scope.get()
    name = (
        frappe.db.get_value("Daymark Payroll Settings", {"campus": scope[0]}, "salary_structure")
        if scope
        else None
    )
    return "`tabSalary Structure`.name = " + frappe.db.escape(name) if name else "1=0"


def salary_query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = _scope.get()
    return (
        (
            "`tabSalary Slip`.employee = "
            + frappe.db.escape(scope[1])
            + " AND `tabSalary Slip`.custom_daymark_campus = "
            + frappe.db.escape(scope[0])
        )
        if scope
        else "1=0"
    )
