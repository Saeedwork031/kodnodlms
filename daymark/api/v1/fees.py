import frappe

from daymark.api.response import endpoint
from daymark.fees import services
from daymark.fees.schemas import (
    BillingCommand,
    FinanceSetup,
    InvoiceCommand,
    PaymentCommand,
    PlanCommand,
    PolicyCommand,
    ReverseCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str):
    return services.workspace(campus)


@frappe.whitelist(methods=["GET"])
@endpoint
def setup_options(campus: str, company: str | None = None):
    from daymark.fees.setup import options

    return options(campus, company)


@frappe.whitelist(methods=["POST"])
@endpoint
def create_company(payload: dict):
    from daymark.fees.setup import create_company as create
    from daymark.fees.setup_schemas import CompanyCommand

    return create(CompanyCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def create_cost_center(payload: dict):
    from daymark.fees.setup import create_cost_center as create
    from daymark.fees.setup_schemas import CostCenterCommand

    return create(CostCenterCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def configure(payload: dict):
    from daymark.fees.setup import configure as save
    from daymark.fees.setup_schemas import MappingCommand

    return save(MappingCommand.model_validate(payload))


@frappe.whitelist(methods=["GET"])
@endpoint
def policies(campus: str, student: str | None = None):
    from daymark.fees.queries import policies as list_policies

    return list_policies(campus, student)


@frappe.whitelist(methods=["POST"])
@endpoint
def demo_setup(payload: dict):
    return services.demo_setup(FinanceSetup.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def invoice(payload: dict):
    return services.create_invoice(InvoiceCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def payment(payload: dict):
    return services.collect_payment(PaymentCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def reverse(payload: dict):
    return services.reverse(ReverseCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def policy(payload: dict):
    return services.create_policy(PolicyCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def plan(payload: dict):
    return services.assign_plan(PlanCommand.model_validate(payload))


@frappe.whitelist(methods=["GET"])
@endpoint
def preview(campus: str, period: str):
    return services.billing_preview(campus, period)


@frappe.whitelist(methods=["POST"])
@endpoint
def post_batch(payload: dict):
    from daymark.fees.jobs import create

    return create(BillingCommand.model_validate(payload))


@frappe.whitelist(methods=["GET"])
@endpoint
def billing_job(campus: str, name: str):
    from daymark.fees.jobs import status

    return status(campus, name)
