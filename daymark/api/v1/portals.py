import frappe

from daymark.api.response import endpoint
from daymark.portals import services


@frappe.whitelist(methods=["GET"])
@endpoint
def children(campus: str):
    return services.children(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def dashboard(campus: str, student: str):
    return services.dashboard(campus, student)
