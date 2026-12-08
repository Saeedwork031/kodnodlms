import frappe

from daymark.api.response import endpoint
from daymark.inventory import configuration, counts, movements, queries, reorder
from daymark.inventory.schemas import (
    CatalogCommand,
    ConfigureCommand,
    CountCommand,
    CountReview,
    MoveCommand,
    PriceCommand,
    ReorderCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def workspace(campus: str, q: str = "", page: int = 1):
    return queries.workspace(campus, q, page)


@frappe.whitelist(methods=["POST"])
@endpoint
def configure(payload: dict):
    return configuration.configure(ConfigureCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def item(payload: dict):
    return configuration.create_item(CatalogCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def price(payload: dict):
    return configuration.price(PriceCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def approve_reorder(payload: dict):
    return reorder.approve(ReorderCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def move(payload: dict):
    return movements.move(MoveCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def count(payload: dict):
    return counts.submit(CountCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def review_count(payload: dict):
    return counts.review(CountReview.model_validate(payload))
