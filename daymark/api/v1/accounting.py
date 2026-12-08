import frappe

from daymark.accounting import policies, queries, services
from daymark.accounting.schemas import (
    AllocationCommand,
    DecisionCommand,
    PolicyCommand,
    RequestCommand,
)
from daymark.api.response import endpoint


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, request: str):
    return queries.detail(campus, request)


@frappe.whitelist(methods=["GET"])
@endpoint
def balances(campus: str, student: str):
    return queries.student_balances(campus, student)


@frappe.whitelist(methods=["POST"])
@endpoint
def configure(payload: dict):
    return policies.configure(PolicyCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def create(payload: dict):
    return services.create(RequestCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def decide(payload: dict):
    return services.decide(DecisionCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def allocate(payload: dict):
    return services.allocate(AllocationCommand.model_validate(payload))
