from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command, Input

SchoolRole = Literal[
    "Principal",
    "Coordinator",
    "Admissions",
    "Teacher",
    "Cashier",
    "Accountant",
    "Inventory",
    "Procurement",
    "HR",
    "Transport",
    "Student",
    "Guardian",
]


class InviteCommand(Command):
    email: str = Field(min_length=5, max_length=140)
    full_name: str = Field(min_length=2, max_length=100)
    school_role: SchoolRole


class AcceptInvitation(Input):
    token: str = Field(min_length=30, max_length=200)
    password: str | None = Field(default=None, min_length=12, max_length=72)


class MembershipCommand(Command):
    membership: str
    active: bool
    reason: str = Field(min_length=5, max_length=500)


class LinkCommand(Command):
    student: str
    user: str
    kind: Literal["Student", "Guardian"]
    guardian: str | None = None
    verified: bool
    reason: str = Field(min_length=5, max_length=500)


class RevokeInvitation(Command):
    invitation: str
    reason: str = Field(min_length=5, max_length=500)


class RecoveryCommand(Command):
    user: str = Field(min_length=5, max_length=140)
    verification_reason: str = Field(min_length=20, max_length=500)


class RecoverPassword(Input):
    token: str = Field(min_length=30, max_length=200)
    password: str = Field(min_length=12, max_length=72)
