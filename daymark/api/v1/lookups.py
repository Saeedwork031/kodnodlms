import frappe

from daymark.api.response import endpoint
from daymark.core.lookups import Lookup, records


@frappe.whitelist(methods=["GET"])
@endpoint
def search(
    campus: str,
    purpose: str,
    kind: str,
    q: str = "",
    page: int = 1,
    page_size: int = 50,
    selected: str = "",
    student: str = "",
):
    return records(
        Lookup.model_validate(
            dict(
                campus=campus,
                purpose=purpose,
                kind=kind,
                q=q,
                page=page,
                page_size=page_size,
                selected=selected,
                student=student,
            )
        )
    )
