import frappe

from daymark.api.response import endpoint
from daymark.payroll import auxiliary, configuration, queries, services
from daymark.payroll.schemas import (
    AdjustmentCommand,
    AdvanceCommand,
    AuxiliaryReview,
    DemoSetup,
    PrepareCommand,
    ReviewCommand,
    SettingsCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return queries.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def preparation(campus: str, period: str):
    return queries.preparation(campus, period)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, run: str):
    return queries.detail(campus, run)


@frappe.whitelist(methods=["GET"])
@endpoint
def payslips(campus: str):
    return queries.payslips(campus)


@frappe.whitelist(methods=["POST"])
@endpoint
def configure(payload: dict):
    return configuration.configure(SettingsCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def demo_setup(payload: dict):
    return configuration.demo_setup(DemoSetup.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def prepare(payload: dict):
    return services.prepare(PrepareCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review(payload: dict):
    return services.review(ReviewCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def advance(payload: dict):
    return auxiliary.request(AdvanceCommand.model_validate(payload), "Advance")


@frappe.whitelist(methods=["POST"])
@endpoint
def adjustment(payload: dict):
    return auxiliary.request(AdjustmentCommand.model_validate(payload), "Adjustment")


@frappe.whitelist(methods=["POST"])
@endpoint
def review_request(payload: dict):
    return auxiliary.review(AuxiliaryReview.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def deposit_return(payload: dict):
    from daymark.payroll.deposits import request
    from daymark.payroll.schemas import DepositReturnCommand

    return request(DepositReturnCommand.model_validate(payload))
