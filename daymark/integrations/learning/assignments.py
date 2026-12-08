"""Narrow adaptation of Learning's grading roles to verified Daymark course teachers."""

from contextlib import contextmanager
from contextvars import ContextVar

_submission_scope = ContextVar("daymark_submission_scope", default=None)


@contextmanager
def submission_scope(homework, member, mode):
    token = _submission_scope.set((homework.assignment, member, homework.campus, mode))
    try:
        yield
    finally:
        _submission_scope.reset(token)


class DaymarkSubmissionMixin:
    def _daymark_scope(self):
        scope = _submission_scope.get()
        return (
            scope
            if scope and (self.assignment, self.member, self.custom_daymark_campus) == scope[:3]
            else None
        )

    def enforce_member_ownership(self):
        if not self._daymark_scope():
            return super().enforce_member_ownership()

    def enforce_assignment_access(self):
        if not self._daymark_scope():
            return super().enforce_assignment_access()

    def enforce_grading_permission(self):
        scope = self._daymark_scope()
        if not scope:
            return super().enforce_grading_permission()
        if scope[3] == "submit":
            self.status = "Not Graded"
            self.comments = None
            self.evaluator = None

    def validate_schedule_window(self):
        # The Daymark command already enforces the immutable campus-time late policy.
        if not self._daymark_scope():
            return super().validate_schedule_window()

    def trigger_update_notification(self):
        if not self.custom_daymark_campus:
            return super().trigger_update_notification()
        # Daymark sends only its transactional, recipient-checked outbox event.
