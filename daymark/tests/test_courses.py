from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.courses.schemas import (
    CourseCommand,
    OutlineCommand,
    ProgressCommand,
    PublishCommand,
    SyncCommand,
)
from daymark.courses.services import create, detail, outline, progress, publish, sync, workspace
from daymark.tests.fixtures import school_fixtures, user


class TestCourses(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        cls.learner = user("learner-" + uuid4().hex[:8] + "@example.test")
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
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        self.link = create(
            CourseCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                school_class=self.school["school_class"],
                title="Fractions in everyday life",
                introduction="Learn equivalent fractions with everyday examples.",
                description="Read two short lessons and apply fractions to daily decisions.",
            )
        )["course_link"]
        chapter = outline(
            OutlineCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                course_link=self.link,
                expected_revision=1,
                kind="Chapter",
                title="Getting started",
            )
        )["name"]
        self.lessons = []
        for revision, title in [(2, "Parts of a whole"), (3, "Equivalent fractions")]:
            self.lessons.append(
                outline(
                    OutlineCommand(
                        campus=self.school["campus"],
                        idempotency_key=str(uuid4()),
                        course_link=self.link,
                        expected_revision=revision,
                        kind="Lesson",
                        chapter=chapter,
                        title=title,
                        body="A fraction names equal parts of one whole. Try one half and two quarters.",
                    )
                )["name"]
            )

    def publish_and_enroll(self):
        publish(
            PublishCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                course_link=self.link,
                expected_revision=4,
                published=True,
            )
        )
        return sync(
            SyncCommand(
                campus=self.school["campus"], idempotency_key=str(uuid4()), course_link=self.link
            )
        )

    def mark(self, lesson):
        return ProgressCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            course_link=self.link,
            lesson=lesson,
        )

    def test_sync_uses_native_enrollment_and_retries_preserve_progress(self):
        result = self.publish_and_enroll()
        self.assertEqual(result["enrolled"], 1)
        self.assertEqual(len(result["missing_student_accounts"]), 7)
        frappe.set_user(self.learner)
        data = self.mark(self.lessons[0])
        first = progress(data)
        self.assertEqual(first["progress"], 50)
        self.assertEqual(progress(data), first)
        self.assertEqual(progress(self.mark(self.lessons[1]))["progress"], 100)
        frappe.set_user(self.school["owner"])
        sync(
            SyncCommand(
                campus=self.school["campus"], idempotency_key=str(uuid4()), course_link=self.link
            )
        )
        course = frappe.db.get_value("Daymark Course Link", self.link, "course")
        self.assertEqual(frappe.db.count("LMS Enrollment", {"course": course}), 1)
        self.assertEqual(
            frappe.db.get_value(
                "LMS Enrollment", {"course": course, "member": self.learner}, "progress"
            ),
            100,
        )
        self.assertEqual(
            frappe.db.count("LMS Course Progress", {"course": course, "member": self.learner}), 2
        )

    def test_unpublished_locked_and_foreign_lessons_are_denied(self):
        frappe.set_user(self.learner)
        with self.assertRaises(DomainError):
            detail(self.school["campus"], self.link)
        frappe.set_user(self.school["owner"])
        self.publish_and_enroll()
        frappe.set_user(self.learner)
        data = detail(self.school["campus"], self.link)
        self.assertTrue(data["chapters"][0]["lessons"][1]["locked"])
        self.assertIsNone(data["chapters"][0]["lessons"][1]["body"])
        with self.assertRaises(frappe.PermissionError):
            progress(self.mark(self.lessons[1]))
        with self.assertRaises(DomainError):
            progress(self.mark("guessed-lesson"))
        with self.assertRaises(DomainError):
            detail(self.school["other_campus"], self.link)

    def test_withdrawal_removes_access_without_deleting_progress(self):
        self.publish_and_enroll()
        frappe.set_user(self.learner)
        progress(self.mark(self.lessons[0]))
        row = frappe.db.get_value(
            "Daymark Enrollment", {"campus": self.school["campus"], "student": self.student}, "name"
        )
        frappe.db.set_value(
            "Daymark Enrollment", row, "end_date", frappe.utils.add_days(self.school["day"], -1)
        )
        with self.assertRaises(DomainError):
            detail(self.school["campus"], self.link)
        self.assertEqual(workspace(self.school["campus"])["courses"], [])
        self.assertEqual(frappe.db.count("LMS Course Progress", {"member": self.learner}), 1)

    def test_published_course_outline_is_frozen_and_teacher_is_scoped(self):
        self.publish_and_enroll()
        with self.assertRaises(DomainError):
            outline(
                OutlineCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    course_link=self.link,
                    expected_revision=5,
                    kind="Chapter",
                    title="Late modification",
                )
            )
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            publish(
                PublishCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    course_link=self.link,
                    expected_revision=5,
                    published=False,
                )
            )
