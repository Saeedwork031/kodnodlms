from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.assessments import quiz_authoring, quizzes
from daymark.assessments.quiz_schemas import (
    AttemptCommand,
    QuestionCommand,
    QuizCommand,
    QuizPublishCommand,
    StartCommand,
)
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.courses import services as courses
from daymark.courses.schemas import (
    CourseCommand,
    OutlineCommand,
    ProgressCommand,
    PublishCommand,
    SyncCommand,
)
from daymark.tests.fixtures import school_fixtures, user


class TestQuizzes(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        cls.learner = user("quiz-" + uuid4().hex[:8] + "@example.test")
        cls.student = frappe.db.get_value(
            "Daymark Enrollment", {"school_class": cls.school["school_class"]}, "student"
        )
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": cls.school["campus"],
                "user": cls.learner,
                "school_role": "Student",
                "active": 1,
            },
        )
        insert_owned(
            "Daymark Student User",
            {
                "campus": cls.school["campus"],
                "student": cls.student,
                "user": cls.learner,
                "active": 1,
                "verified_by": cls.school["owner"],
            },
        )
        frappe.db.commit()

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.school["teacher"])
        self.course = courses.create(
            CourseCommand(
                **self.base(),
                school_class=self.school["school_class"],
                title="Check your fractions",
                introduction="A short practice course.",
                description="Discover equivalent fractions through guided practice.",
            )
        )["course_link"]
        chapter = courses.outline(
            OutlineCommand(
                **self.base(),
                course_link=self.course,
                expected_revision=1,
                kind="Chapter",
                title="Equivalent fractions",
            )
        )["name"]
        self.lesson = courses.outline(
            OutlineCommand(
                **self.base(),
                course_link=self.course,
                expected_revision=2,
                kind="Lesson",
                title="Compare equal shares",
                chapter=chapter,
                body="One half is the same amount as two quarters.",
            )
        )["name"]
        self.question = quiz_authoring.question(
            QuestionCommand(
                **self.base(),
                course_link=self.course,
                prompt="Which fraction equals one half?",
                options=["One quarter", "Two quarters", "Three quarters"],
                correct_options=[2],
                marks=5,
            )
        )["question"]
        self.quiz = quiz_authoring.create(
            QuizCommand(
                **self.base(),
                course_link=self.course,
                lesson=self.lesson,
                title="A quick check of understanding",
                questions=[self.question],
                duration_seconds=120,
                max_attempts=1,
                passing_percent=60,
            )
        )["quiz_link"]

    def open_quiz(self):
        quiz_authoring.publish(
            QuizPublishCommand(**self.base(), quiz_link=self.quiz, expected_revision=1)
        )
        courses.publish(
            PublishCommand(
                **self.base(), course_link=self.course, expected_revision=3, published=True
            )
        )
        courses.sync(SyncCommand(**self.base(), course_link=self.course))
        frappe.set_user(self.learner)
        return quizzes.start(StartCommand(**self.base(), quiz_link=self.quiz))

    def answer(self, attempt, selected, revision=1):
        question = quizzes.detail(self.school["campus"], self.quiz)["questions"][0]["name"]
        return AttemptCommand(
            **self.base(),
            attempt=attempt["name"],
            expected_revision=revision,
            answers=[{"question": question, "selected": selected}],
        )

    def test_native_scoring_retry_and_learning_completion(self):
        attempt = self.open_quiz()
        command = self.answer(attempt, [2])
        saved = quizzes.save(command, finish=True)
        self.assertEqual(saved["score"], 5)
        self.assertEqual(saved["maximum_score"], 5)
        self.assertTrue(saved["passed"])
        self.assertEqual(quizzes.save(command, finish=True), saved)
        native = frappe.db.get_value("Daymark Quiz Attempt", attempt["name"], "native_submission")
        self.assertEqual(
            frappe.db.get_value("LMS Quiz Submission", native, "custom_daymark_campus"),
            self.school["campus"],
        )
        self.assertEqual(frappe.db.count("LMS Quiz Submission", {"member": self.learner}), 1)
        self.assertEqual(
            courses.progress(
                ProgressCommand(**self.base(), course_link=self.course, lesson=self.lesson)
            )["progress"],
            100,
        )
        with self.assertRaises(DomainError):
            quizzes.start(StartCommand(**self.base(), quiz_link=self.quiz))

    def test_answer_keys_are_absent_and_bank_is_denied_to_students(self):
        attempt = self.open_quiz()
        detail = quizzes.detail(self.school["campus"], self.quiz)
        encoded = frappe.as_json(detail)
        self.assertNotIn("correct_options", encoded)
        self.assertNotIn("is_correct", encoded)
        self.assertNotIn("explanation_", encoded)
        self.assertEqual(detail["questions"][0]["options"][1]["text"], "Two quarters")
        with self.assertRaises(DomainError):
            quiz_authoring.bank(self.school["campus"], self.course)
        # An unfinished required quiz cannot produce a fake lesson-completed success.
        with self.assertRaises(DomainError):
            courses.progress(
                ProgressCommand(**self.base(), course_link=self.course, lesson=self.lesson)
            )
        self.assertEqual(
            quizzes.start(StartCommand(**self.base(), quiz_link=self.quiz))["name"], attempt["name"]
        )

    def test_server_deadline_expires_attempt_without_accepting_late_answers(self):
        attempt = self.open_quiz()
        quizzes.save(self.answer(attempt, [1]))
        late_command = self.answer(attempt, [2], revision=2)
        deadline = frappe.utils.get_datetime(attempt["deadline"])
        with patch(
            "daymark.assessments.quizzes.now_datetime", return_value=deadline + timedelta(seconds=1)
        ):
            result = quizzes.save(late_command, finish=True)
        self.assertEqual(result["state"], "Expired")
        self.assertIsNone(result["score"])
        stored = frappe.parse_json(
            frappe.db.get_value("Daymark Quiz Attempt", attempt["name"], "answers")
        )
        self.assertEqual(stored[0]["selected"], [1])
        self.assertEqual(frappe.db.count("LMS Quiz Submission", {"member": self.learner}), 0)
        with self.assertRaises(DomainError):
            quizzes.start(StartCommand(**self.base(), quiz_link=self.quiz))

    def test_changed_revision_foreign_questions_and_forged_choices_are_rejected(self):
        attempt = self.open_quiz()
        old = self.answer(attempt, [2])
        quizzes.save(old)
        with self.assertRaises(DomainError):
            quizzes.save(old.model_copy(update={"idempotency_key": str(uuid4())}), finish=True)
        with self.assertRaises(DomainError):
            quizzes.save(
                AttemptCommand(
                    **self.base(),
                    attempt=attempt["name"],
                    expected_revision=2,
                    answers=[{"question": "foreign-question", "selected": [1]}],
                ),
                finish=True,
            )
        with self.assertRaises(DomainError):
            quizzes.save(self.answer(attempt, [1, 2], revision=2), finish=True)
        self.assertEqual(frappe.db.count("LMS Quiz Submission", {"member": self.learner}), 0)

    def test_wrong_answer_is_scored_zero_and_does_not_complete_lesson(self):
        attempt = self.open_quiz()
        result = quizzes.save(self.answer(attempt, [1]), finish=True)
        self.assertEqual(result["score"], 0)
        self.assertFalse(result["passed"])
        self.assertEqual(
            frappe.db.count(
                "LMS Course Progress",
                {"lesson": self.lesson, "member": self.learner, "status": "Complete"},
            ),
            0,
        )
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            quizzes.detail(self.school["campus"], self.quiz)
