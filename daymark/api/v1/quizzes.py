import frappe

from daymark.api.response import endpoint
from daymark.assessments import quiz_authoring, quizzes
from daymark.assessments.quiz_schemas import (
    AttemptCommand,
    QuestionCommand,
    QuizCommand,
    QuizPublishCommand,
    StartCommand,
)


@frappe.whitelist(methods=["GET"])
@endpoint
def bank(campus: str, course_link: str):
    return quiz_authoring.bank(campus, course_link)


@frappe.whitelist(methods=["GET"])
@endpoint
def detail(campus: str, quiz_link: str):
    return quizzes.detail(campus, quiz_link)


@frappe.whitelist(methods=["POST"])
@endpoint
def question(payload: dict):
    return quiz_authoring.question(QuestionCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def create(payload: dict):
    return quiz_authoring.create(QuizCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def publish(payload: dict):
    return quiz_authoring.publish(QuizPublishCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def start(payload: dict):
    return quizzes.start(StartCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def save(payload: dict):
    return quizzes.save(AttemptCommand.model_validate(payload))


@frappe.whitelist(methods=["POST"])
@endpoint
def finish(payload: dict):
    return quizzes.save(AttemptCommand.model_validate(payload), finish=True)
