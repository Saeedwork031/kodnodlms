import frappe

from daymark.core.errors import require


def request_doc(access, name, *, lock=False):
    require(
        frappe.db.exists("Daymark Purchase Request", {"name": name, "campus": access.campus}),
        "This purchase request is unavailable.",
        "NOT_FOUND",
        404,
    )
    if lock:
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Purchase Request` WHERE name=%s FOR UPDATE", name
        )
    return frappe.get_doc("Daymark Purchase Request", name)


def receipt_doc(access, request, name):
    require(
        frappe.db.exists(
            "Daymark Purchase Event",
            {
                "campus": access.campus,
                "request": request.name,
                "document_type": "Purchase Receipt",
                "document_name": name,
                "kind": "Receipt",
            },
        ),
        "This receipt is unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Purchase Receipt", name)
    require(doc.docstatus == 1 and not doc.is_return, "Choose a posted receipt.")
    return doc


def native_quantities(doctype, child, link_field, source):
    # Values are internal fixed DocType/field names, never client identifiers.
    rows = (
        frappe.db.sql(
            f"""SELECT d.`{link_field}` AS source_line, SUM(d.qty) AS quantity
        FROM `tab{child}` d JOIN `tab{doctype}` p ON p.name=d.parent
        WHERE p.docstatus=1 AND d.`{link_field}` IN ({",".join(["%s"] * len(source))})
        GROUP BY d.`{link_field}`""",
            tuple(source),
            as_dict=True,
        )
        if source
        else []
    )
    return {r.source_line: r.quantity for r in rows}


def selected_rows(lines, source):
    require(len({r.source_line for r in lines}) == len(lines), "Select each source row once.")
    lookup = {r.name: r for r in source}
    require(
        all(r.source_line in lookup for r in lines),
        "A selected row is not in this source document.",
    )
    return [(lookup[r.source_line], r.quantity) for r in lines]
