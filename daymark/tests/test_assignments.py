import base64
import io
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import now_datetime
from PIL import Image

from daymark.assignments import authoring, files, queries, submissions
from daymark.assignments.schemas import (
    GradeCommand,
    HomeworkCommand,
    PublishCommand,
    SubmissionCommand,
)
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.courses import services as courses
from daymark.courses.schemas import (
    CourseCommand,
    OutlineCommand,
    ProgressCommand,
    SyncCommand,
)
from daymark.courses.schemas import (
    PublishCommand as CoursePublish,
)
from daymark.tests.fixtures import school_fixtures, user


class TestAssignments(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        cls.learner = user("homework-" + uuid4().hex[:8] + "@example.test")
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

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.school["teacher"])
        self.link = courses.create(
            CourseCommand(
                **self.base(),
                school_class=self.school["school_class"],
                title="Practical fractions",
                introduction="Understand parts of the whole.",
                description="A practical introductory fractions class.",
            )
        )["course_link"]
        chapter = courses.outline(
            OutlineCommand(
                **self.base(),
                course_link=self.link,
                expected_revision=1,
                kind="Chapter",
                title="Explore fractions",
            )
        )["name"]
        self.lesson = courses.outline(
            OutlineCommand(
                **self.base(),
                course_link=self.link,
                expected_revision=2,
                kind="Lesson",
                chapter=chapter,
                title="Equal parts",
                body="Explain why two quarters are one half.",
            )
        )["name"]
        self.due = now_datetime() + timedelta(days=2)
        self.hw = authoring.create(
            HomeworkCommand(
                **self.base(),
                course_link=self.link,
                lesson=self.lesson,
                title="Share your reasoning",
                instructions="Explain how equivalent fractions represent the same value.",
                due_at=self.due,
                late_policy="Allow",
                max_versions=2,
                pass_percent=50,
                rubric=[
                    {"label": "Reasoning", "max_points": 6},
                    {"label": "Clarity", "max_points": 4},
                ],
            )
        )["homework"]

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def open_class(self):
        authoring.publish(PublishCommand(**self.base(), homework=self.hw, expected_revision=1))
        courses.publish(
            CoursePublish(**self.base(), course_link=self.link, expected_revision=3, published=True)
        )
        courses.sync(SyncCommand(**self.base(), course_link=self.link))
        frappe.set_user(self.learner)

    def submit(self, revision=0, **kwargs):
        return SubmissionCommand(
            **self.base(),
            homework=self.hw,
            expected_revision=revision,
            answer="Two quarters cover exactly the same area as one half.",
            **kwargs,
        )

    def grade(self, submission, revision, marks=("6", "3")):
        frappe.set_user(self.school["teacher"])
        return submissions.grade(
            GradeCommand(
                **self.base(),
                homework=self.hw,
                submission=submission,
                expected_revision=revision,
                marks=marks,
                feedback="Clear reasoning. Label the diagram carefully.",
            )
        )

    def test_native_submission_retry_grading_and_learning_progress(self):
        self.open_class()
        data = self.submit()
        saved = submissions.submit(data)
        self.assertEqual(submissions.submit(data), saved)
        self.assertEqual(frappe.db.count("LMS Assignment Submission", {"member": self.learner}), 1)
        self.assertEqual(
            frappe.db.count("Daymark Submission Version", {"submission": saved["submission"]}), 1
        )
        result = self.grade(saved["submission"], 1)
        self.assertEqual(result["status"], "Pass")
        frappe.set_user(self.learner)
        self.assertEqual(
            courses.progress(
                ProgressCommand(**self.base(), course_link=self.link, lesson=self.lesson)
            )["progress"],
            100,
        )
        self.assertEqual(
            queries.detail(self.school["campus"], self.hw)["submissions"][0]["score"], 9
        )

    def test_feedback_history_survives_resubmission_and_stale_grading_is_rejected(self):
        self.open_class()
        first = submissions.submit(self.submit())
        self.grade(first["submission"], 1, ("1", "1"))
        frappe.set_user(self.learner)
        second = submissions.submit(self.submit(2))
        native = frappe.db.get_value("Daymark Submission", first["submission"], "native_submission")
        self.assertEqual(
            frappe.db.get_value("LMS Assignment Submission", native, "status"), "Not Graded"
        )
        with self.assertRaises(DomainError):
            self.grade(first["submission"], 2)
        self.grade(first["submission"], second["revision"])
        detail = queries.detail(self.school["campus"], self.hw)["submissions"][0]
        self.assertEqual([r.version for r in detail["versions"]], [2, 1])
        self.assertEqual([r.version for r in detail["feedback"]], [2, 1])
        frappe.set_user(self.learner)
        with self.assertRaises(DomainError):
            submissions.submit(self.submit(4))

    def test_late_policy_uses_server_time_and_rejects_after_cutoff(self):
        self.open_class()
        with patch(
            "daymark.assignments.submissions.now_datetime",
            return_value=self.due + timedelta(seconds=1),
        ):
            self.assertTrue(submissions.submit(self.submit())["late"])
        frappe.db.set_value("Daymark Homework", self.hw, "late_policy", "Reject")
        with (
            patch(
                "daymark.assignments.submissions.now_datetime",
                return_value=self.due + timedelta(seconds=1),
            ),
            self.assertRaises(DomainError),
        ):
            submissions.submit(self.submit(1))
        self.assertEqual(
            frappe.db.count("Daymark Submission Version", {"submitted_by": self.learner}), 1
        )

    def test_private_image_reencoded_and_download_permission_revoked_with_enrollment(self):
        self.open_class()
        raw = io.BytesIO()
        Image.new("RGB", (16, 16), "teal").save(raw, "PNG")
        saved = submissions.submit(
            self.submit(image_base64=base64.b64encode(raw.getvalue()).decode())
        )
        name = frappe.db.get_value(
            "Daymark Submission Version", {"submission": saved["submission"]}, "attachment"
        )
        file = frappe.get_doc("File", name)
        self.assertTrue(file.is_private)
        self.assertEqual(Image.open(io.BytesIO(file.get_content())).format, "JPEG")
        self.assertTrue(files.can_read(file, self.learner))
        frappe.set_user(self.school["teacher"])
        self.assertTrue(files.can_read(file, self.school["teacher"]))
        frappe.set_user(self.school["outsider"])
        self.assertFalse(files.can_read(file, self.school["outsider"]))
        frappe.set_user(self.learner)
        enrollment = frappe.db.get_value(
            "Daymark Enrollment", {"student": self.student, "campus": self.school["campus"]}, "name"
        )
        frappe.db.set_value(
            "Daymark Enrollment",
            enrollment,
            "end_date",
            frappe.utils.add_days(self.school["day"], -1),
        )
        self.assertFalse(files.can_read(file, self.learner))

    def test_unsafe_file_and_forged_grading_are_rejected_without_saved_submission(self):
        self.open_class()
        with self.assertRaises(DomainError):
            submissions.submit(
                self.submit(image_base64=base64.b64encode(b"<svg onload=alert(1)></svg>").decode())
            )
        self.assertEqual(frappe.db.count("LMS Assignment Submission", {"member": self.learner}), 0)
        saved = submissions.submit(self.submit())
        with self.assertRaises(DomainError):
            submissions.grade(
                GradeCommand(
                    **self.base(),
                    homework=self.hw,
                    submission=saved["submission"],
                    expected_revision=1,
                    marks=[6, 4],
                    feedback="Forged learner grading.",
                )
            )
        self.assertEqual(
            frappe.db.count("Daymark Feedback", {"submission": saved["submission"]}), 0
        )

    def test_unpublished_foreign_teacher_and_out_of_range_marks_are_denied(self):
        frappe.set_user(self.learner)
        with self.assertRaises(DomainError):
            queries.detail(self.school["campus"], self.hw)
        frappe.set_user(self.school["teacher"])
        self.open_class()
        saved = submissions.submit(self.submit())
        with self.assertRaises(DomainError):
            self.grade(saved["submission"], 1, (Decimal("6.01"), 4))
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            queries.detail(self.school["campus"], self.hw)
        self.assertEqual(
            frappe.db.count("Daymark Feedback", {"submission": saved["submission"]}), 0
        )

    def test_exact_campus_deadline_accepts_before_and_at_but_rejects_after(self):
        from datetime import UTC
        from zoneinfo import ZoneInfo

        # Browser timezone is irrelevant: the stored naive deadline is campus local.
        self.assertEqual(
            frappe.db.get_value("Daymark Campus", self.school["campus"], "timezone"), "Asia/Karachi"
        )
        cutoff = self.due.replace(tzinfo=ZoneInfo("Asia/Karachi")).astimezone(UTC)
        frappe.db.set_value("Daymark Homework", self.hw, "late_policy", "Reject")
        self.open_class()
        for index, delta in enumerate([-1, 0]):
            server = (
                (cutoff + timedelta(microseconds=delta))
                .astimezone(ZoneInfo("Asia/Karachi"))
                .replace(tzinfo=None)
            )
            with patch("daymark.assignments.submissions.now_datetime", return_value=server):
                saved = submissions.submit(self.submit(index))
                self.assertFalse(saved["late"])
        with (
            patch(
                "daymark.assignments.submissions.now_datetime",
                return_value=self.due + timedelta(microseconds=1),
            ),
            self.assertRaises(DomainError),
        ):
            submissions.submit(self.submit(2))
        self.assertEqual(
            frappe.db.count("Daymark Submission Version", {"submitted_by": self.learner}), 2
        )

    def test_oversized_valid_image_fails_before_creating_submission(self):
        from pydantic import ValidationError

        from daymark.core.private_images import MAX_BYTES

        self.open_class()
        raw = io.BytesIO()
        Image.new("RGB", (2, 2), "blue").save(raw, format="PNG")
        encoded = base64.b64encode(raw.getvalue() + b"\0" * MAX_BYTES).decode()
        with self.assertRaises((DomainError, ValidationError)):
            submissions.submit(self.submit(image_base64=encoded))
        self.assertEqual(frappe.db.count("Daymark Submission", {"homework": self.hw}), 0)
        self.assertEqual(frappe.db.count("LMS Assignment Submission", {"member": self.learner}), 0)
