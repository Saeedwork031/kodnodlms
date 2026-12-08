from dataclasses import dataclass


@dataclass
class DomainError(Exception):
    message: str
    code: str = "VALIDATION"
    status: int = 422
    fields: dict | None = None


def require(condition, message, code="VALIDATION", status=422):
    if not condition:
        raise DomainError(message, code, status)
