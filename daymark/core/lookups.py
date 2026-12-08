"""Bounded selectors with explicit business-purpose authorization and stable ordering."""

from typing import Literal

import frappe
from pydantic import Field

from daymark.core.context import authorize
from daymark.core.errors import require
from daymark.core.schemas import Input


class Lookup(Input):
    campus: str = Field(min_length=1, max_length=140)
    purpose: Literal["fees", "accounting", "sales", "inventory", "purchasing", "transport"]
    kind: Literal["Student", "Item", "Supplier", "Invoice"]
    student: str = Field(default="", max_length=140)
    q: str = Field(default="", max_length=100)
    page: int = Field(default=1, ge=1, le=10000)
    page_size: int = Field(default=50, ge=1, le=100)
    selected: str = Field(default="", max_length=140)


def records(query):
    authorize(query.campus, query.purpose)
    allowed = {
        "Student": {"fees", "accounting", "sales", "transport"},
        "Item": {"inventory", "purchasing", "sales"},
        "Supplier": {"purchasing"},
        "Invoice": {"fees", "accounting"},
    }
    require(
        query.purpose in allowed[query.kind],
        "This selector is unavailable for this workspace.",
        "FORBIDDEN",
        403,
    )
    params = {
        "campus": query.campus,
        "search": "%" + query.q + "%",
        "selected": query.selected,
        "limit": query.page_size,
        "offset": (query.page - 1) * query.page_size,
    }
    if query.kind == "Student":
        table = "`tabStudent` s"
        scope = "EXISTS (SELECT 1 FROM `tabDaymark Enrollment` e WHERE e.student=s.name AND e.campus=%(campus)s)"
        value, label = "s.name", "s.student_name"
    elif query.kind == "Invoice":
        from daymark.fees.configuration import scoped_student

        scoped_student(authorize(query.campus, query.purpose), query.student)
        params["student"] = query.student
        table, value, label = (
            "`tabSales Invoice` s",
            "s.name",
            "CONCAT(s.name, ' · PKR ', s.outstanding_amount, ' due')",
        )
        scope = "s.custom_daymark_campus=%(campus)s AND s.custom_daymark_student=%(student)s AND s.docstatus=1 AND s.is_return=0 AND s.outstanding_amount>0"
    else:
        from daymark.fees.configuration import settings_for

        params["company"] = settings_for(query.campus).company
        if query.kind == "Item":
            table, value, label = (
                "`tabDaymark Catalog Item` s",
                "s.item",
                "CONCAT(s.title, ' · ', s.sku)",
            )
            scope = "s.company=%(company)s AND s.active=1 AND EXISTS (SELECT 1 FROM `tabItem` i WHERE i.name=s.item AND i.disabled=0)"
        else:
            table, value, label = "`tabSupplier` s", "s.name", "s.supplier_name"
            scope = "s.custom_daymark_campus=%(campus)s AND s.disabled=0"
    # Identifiers above are fixed server literals; all caller values are bound parameters.
    where = f"{scope} AND ({label} LIKE %(search)s OR {value} LIKE %(search)s)"
    options = frappe.db.sql(
        f"SELECT {value} AS value, {label} AS label FROM {table} WHERE {where} ORDER BY {label}, {value} LIMIT %(limit)s OFFSET %(offset)s",
        params,
        as_dict=True,
    )
    total = frappe.db.sql(f"SELECT COUNT(*) FROM {table} WHERE {where}", params)[0][0]
    selected = (
        frappe.db.sql(
            f"SELECT {value} AS value, {label} AS label FROM {table} WHERE {scope} AND {value}=%(selected)s LIMIT 1",
            params,
            as_dict=True,
        )
        if query.selected
        else []
    )
    return {
        "options": options,
        "selected": selected[0] if selected else None,
        "page": query.page,
        "page_size": query.page_size,
        "total": total,
        "has_more": query.page * query.page_size < total,
    }
