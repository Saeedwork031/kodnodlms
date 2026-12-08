import frappe

from daymark.admissions import policies, services
from daymark.admissions.schemas import (
    ApplicationCommand,
    DecisionCommand,
    FollowupCommand,
    GuardianCommand,
    PolicyCommand,
)
from daymark.api.response import endpoint


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return services.workspace(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def guardian(payload: dict):
    return services.create_guardian(GuardianCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def apply(payload: dict):
    return services.apply(ApplicationCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def enroll(payload: dict):
    return services.enroll(ApplicationCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def decide(payload: dict):
    return services.decide(DecisionCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def complete_followup(payload: dict):
    return services.complete_followup(FollowupCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def configure(payload: dict):
    return policies.configure(PolicyCommand.model_validate(payload))
