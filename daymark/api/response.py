from functools import wraps
from time import sleep
from uuid import uuid4

import frappe
from pydantic import ValidationError

from daymark.core.errors import DomainError


def invoke_transaction(fn, args, kwargs):
    # Replay the whole authorized command only after a complete DB rollback.
    # Durable idempotency keys prevent a second business effect after a lost reply.
    for attempt in range(3):
        try:
            return fn(*args, **kwargs)
        except frappe.QueryDeadlockError:
            frappe.db.rollback()
            if attempt == 2:
                raise DomainError(
                    "School records are busy. Your change is not confirmed; retry the same request.",
                    "TEMPORARILY_UNAVAILABLE",
                    503,
                ) from None
            sleep(0.03 * (attempt + 1))


def endpoint(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        request_id = str(uuid4())
        frappe.local.request_id = request_id
        try:
            return {"ok": True, "data": invoke_transaction(fn, args, kwargs)}
        except (
            DomainError,
            ValidationError,
            frappe.ValidationError,
            frappe.PermissionError,
        ) as exc:
            frappe.db.rollback()
            if isinstance(exc, ValidationError):
                fields = {".".join(map(str, e["loc"])): e["msg"] for e in exc.errors()}
                exc = DomainError("Please check the highlighted fields.", fields=fields)
            elif isinstance(exc, frappe.PermissionError):
                exc = DomainError("Your role cannot perform this action.", "FORBIDDEN", 403)
            elif isinstance(exc, frappe.ValidationError):
                from frappe.utils import strip_html

                exc = DomainError(strip_html(str(exc))[:500])
            frappe.local.response.http_status_code = exc.status
            return {
                "ok": False,
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "fields": exc.fields or {},
                    "request_id": request_id,
                },
            }

        except Exception as exc:
            frappe.db.rollback()
            # Do not persist payloads, traceback locals or credentials in the error log.
            frappe.log_error(
                title=f"Daymark request {request_id}",
                message=f"{type(exc).__name__} in {fn.__module__}.{fn.__name__}",
            )
            frappe.local.response.http_status_code = 500
            return {
                "ok": False,
                "error": {
                    "code": "TEMPORARILY_UNAVAILABLE",
                    "message": "This request could not be completed. Retry or share the request ID with your school administrator.",
                    "fields": {},
                    "request_id": request_id,
                },
            }

    return wrapper
