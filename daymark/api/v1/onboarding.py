import frappe

from daymark.api.response import endpoint
from daymark.onboarding import services
from daymark.onboarding.schemas import CampusSetup, ClassSetup, SampleClass


@frappe.whitelist(methods=["POST"])
@endpoint
def campus(payload: dict):
    return services.setup_campus(CampusSetup.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def school_class(payload: dict):
    return services.create_class(ClassSetup.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def samples(payload: dict):
    return services.sample_class(SampleClass.model_validate(payload))
