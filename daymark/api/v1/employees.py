import frappe

from daymark.api.response import endpoint
from daymark.employees import contracts, queries, services
from daymark.employees.schemas import (
    ContractCommand,
    EmployeeCommand,
    ExitCommand,
    PolicyCommand,
    ReviewCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, employee: str):
    return queries.detail(campus, employee)


@frappe.whitelist(methods=["POST"])
@endpoint
def configure(payload: dict):
    return services.configure(PolicyCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def create(payload: dict):
    return services.create(EmployeeCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def contract(payload: dict):
    return contracts.propose(ContractCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review(payload: dict):
    return contracts.review(ReviewCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def exit_employee(payload: dict):
    return services.exit_employee(ExitCommand.model_validate(payload))
