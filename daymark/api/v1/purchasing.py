import frappe

from daymark.api.response import endpoint
from daymark.purchasing import posting, queries, requests
from daymark.purchasing.schemas import (
    ApprovalCommand,
    BillCommand,
    PayCommand,
    ReceiptCommand,
    RequestCommand,
    ReturnCommand,
    SupplierCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, request: str):
    return queries.detail(campus, request)


@frappe.whitelist(methods=["POST"])
@endpoint
def supplier(payload: dict):
    return requests.supplier(SupplierCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def request(payload: dict):
    return requests.create(RequestCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review(payload: dict):
    return requests.approve(ApprovalCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def receive(payload: dict):
    return posting.receive(ReceiptCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def return_goods(payload: dict):
    return posting.return_goods(ReturnCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def bill(payload: dict):
    return posting.bill(BillCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def pay(payload: dict):
    return posting.pay(PayCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def urgent_policy(payload: dict):
    from daymark.purchasing.schemas import UrgentPolicyCommand
    from daymark.purchasing.urgent import approve_policy

    return approve_policy(UrgentPolicyCommand.model_validate(payload))
