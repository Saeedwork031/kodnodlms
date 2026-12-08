import frappe

from daymark.api.response import endpoint
from daymark.sales import queries, returns, services
from daymark.sales.schemas import AllocateCommand, InvoiceCommand, ReturnCommand, SaleCommand


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, sale: str):
    return queries.detail(campus, sale)


@frappe.whitelist(methods=["POST"])
@endpoint
def create(payload: dict):
    return services.create(SaleCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def invoice(payload: dict):
    return services.invoice(InvoiceCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def return_goods(payload: dict):
    return returns.return_goods(ReturnCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def allocate(payload: dict):
    return returns.allocate(AllocateCommand.model_validate(payload))
