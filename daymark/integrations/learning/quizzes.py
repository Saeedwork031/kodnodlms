from contextlib import contextmanager
from contextvars import ContextVar

import frappe

_scope = ContextVar("daymark_quiz_scope", default=None)


@contextmanager
def quiz_scope(quiz):
    token = _scope.set((quiz.quiz, quiz.campus, frappe.session.user))
    try:
        yield
    finally:
        _scope.reset(token)


class DaymarkQuizSubmissionMixin:
    def before_insert(self):
        scope = _scope.get()
        if scope and self.quiz == scope[0] and self.member == scope[2]:
            self.custom_daymark_campus = scope[1]
        return super().before_insert()

    def notify_member(self):
        if not self.custom_daymark_campus:
            return super().notify_member()


def submit(quiz, answers):
    from lms.lms.doctype.lms_quiz.lms_quiz import submit_quiz

    with quiz_scope(quiz):
        return submit_quiz(quiz.quiz, frappe.as_json(answers))
