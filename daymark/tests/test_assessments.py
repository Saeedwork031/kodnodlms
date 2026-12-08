from datetime import time, timedelta
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.academics.schemas import MasterCommand
from daymark.academics.services import master
from daymark.assessments import authoring, marking, queries
from daymark.assessments.schemas import ExamCommand, GradePolicyCommand, MarkCommand, ReviewCommand
from daymark.attendance.schemas import RegisterCommand
from daymark.attendance.services import submit as attendance
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.tests.fixtures import school_fixtures, user


class TestAssessments(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        cls.subject = master(
            MasterCommand(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                kind="Course",
                title="Mathematics",
            )
        )["name"]
        cls.room = master(
            MasterCommand(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                kind="Room",
                title="Exam room",
                capacity=40,
            )
        )["name"]
        cls.learner = user("exam-" + uuid4().hex[:8] + "@example.test")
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
                "user": cls.learner,
                "student": cls.student,
                "verified_by": cls.school["owner"],
                "active": 1,
            },
        )
        frappe.db.commit()

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.school["owner"])
        policy = authoring.create_policy(
            GradePolicyCommand(
                **self.base(),
                title="Approved test scale",
                effective_from=self.school["day"].replace(month=1, day=1),
                effective_to=self.school["day"].replace(month=12, day=31),
                absent_handling="Zero",
                promotion_grades=["A", "B"],
                bands=[
                    {"grade": "A", "threshold": 80},
                    {"grade": "B", "threshold": 60},
                    {"grade": "F", "threshold": 0},
                ],
            )
        )["policy"]
        self.exam = authoring.create(
            ExamCommand(
                **self.base(),
                school_class=self.school["school_class"],
                course=self.subject,
                room=self.room,
                teacher=self.school["teacher"],
                policy=policy,
                title="Mathematics term exam",
                exam_date=self.school["day"],
                starts_at=time(14),
                ends_at=time(15),
                criteria=[
                    {"label": "Written work", "maximum": 80},
                    {"label": "Reasoning", "maximum": 20},
                ],
            )
        )["exam"]
        self.roster = queries.detail(self.school["campus"], self.exam)["roster"]

    def mark_all(self):
        frappe.set_user(self.school["teacher"])
        attendance(
            RegisterCommand(
                **self.base(),
                school_class=self.school["school_class"],
                school_date=self.school["day"],
                register_kind="Exam",
                slot=self.exam,
                entries=[{"student": r["student"], "attendance": "Present"} for r in self.roster],
            )
        )
        marking.save_marks(
            MarkCommand(
                **self.base(),
                exam=self.exam,
                expected_revision=1,
                rows=[
                    {
                        "student": r["student"],
                        "marks": [60, 12],
                        "comment": "A sound understanding.",
                    }
                    for r in self.roster
                ],
            )
        )
        marking.review(
            ReviewCommand(
                **self.base(), exam=self.exam, expected_revision=2, action="Request review"
            )
        )

    def release(self, revision=3):
        frappe.set_user(self.school["owner"])
        data = ReviewCommand(
            **self.base(), exam=self.exam, expected_revision=revision, action="Release"
        )
        result = marking.review(data)
        self.assertEqual(marking.review(data), result)
        return result

    def test_profile_and_promotion_require_current_released_approved_grade(self):
        from datetime import date

        from daymark.academics.schemas import SessionCommand
        from daymark.academics.sessions import create as create_session
        from daymark.onboarding.schemas import ClassSetup
        from daymark.onboarding.services import create_class
        from daymark.students.lifecycle import profile, transition
        from daymark.students.schemas import Transition

        next_year = self.school["day"].year + 1
        year = f"DM Future {next_year}"
        create_session(
            SessionCommand(
                **self.base(),
                academic_year=year,
                starts_on=date(next_year, 1, 1),
                ends_on=date(next_year, 12, 31),
                working_days=list(range(5)),
                reason="Approved next session for promotion",
            )
        )
        target = create_class(
            ClassSetup(**self.base(), academic_year=year, class_name="Grade 8 A", program="Grade 8")
        )["school_class"]
        enrollment = frappe.db.get_value(
            "Daymark Enrollment", {"campus": self.school["campus"], "student": self.student}, "name"
        )
        command = Transition(
            **self.base(),
            student=self.student,
            action="Promote",
            effective_date=date(next_year, 1, 1),
            current_enrollment=enrollment,
            target_class=target,
            promotion_exam=self.exam,
            reason="Verified final promotion assessment",
        )
        self.assertEqual(profile(self.school["campus"], self.student)["results"], [])
        with self.assertRaises(DomainError):
            transition(command)
        self.mark_all()
        self.release()
        summary = profile(self.school["campus"], self.student)
        self.assertEqual(summary["results"][0]["grade"], "B")
        self.assertTrue(summary["results"][0]["promotion_eligible"])
        self.assertEqual(summary["attendance"], [])  # Exam attendance is not daily attendance.
        frappe.set_user(self.school["teacher"])
        teacher_profile = profile(self.school["campus"], self.student)
        self.assertIsNone(teacher_profile["receipts"])
        self.assertEqual(teacher_profile["admissions"], [])
        frappe.set_user(self.school["owner"])
        policy = frappe.db.get_value("Daymark Exam", self.exam, "policy")
        frappe.db.set_value("Daymark Grade Policy", policy, "promotion_grades", "[]")
        with self.assertRaises(DomainError):
            transition(command)
        frappe.db.set_value("Daymark Grade Policy", policy, "promotion_grades", '["A"]')
        with self.assertRaises(DomainError):
            transition(command)
        frappe.db.set_value("Daymark Grade Policy", policy, "promotion_grades", '["A", "B"]')
        result = transition(command)
        self.assertEqual(result, transition(command))
        event = frappe.get_doc(
            "Daymark Student Event", {"student": self.student, "event_type": "Promoted"}
        )
        self.assertTrue(event.promotion_report_card)
        self.assertEqual(
            frappe.db.get_value("Daymark Enrollment", result["enrollment"], "school_class"), target
        )
        self.assertEqual(
            frappe.db.get_value("Daymark Enrollment", enrollment, "school_class"),
            self.school["school_class"],
        )
        self.assertEqual(
            frappe.db.get_value("Daymark Enrollment", enrollment, "end_date"),
            date(next_year - 1, 12, 31),
        )
        self.assertEqual(frappe.db.get_value("Daymark Class", target, "academic_year"), year)
        self.assertEqual(
            frappe.db.count("Daymark Report Card", {"exam": self.exam, "student": self.student}), 1
        )

    def test_results_are_private_until_independent_release_and_native_records_reconcile(self):
        self.mark_all()
        frappe.set_user(self.learner)
        self.assertEqual(queries.released(self.school["campus"], self.student), [])
        self.release()
        frappe.set_user(self.learner)
        cards = queries.released(self.school["campus"], self.student)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["grade"], "B")
        self.assertEqual(cards[0]["total_score"], "72.00")
        plan = frappe.db.get_value("Daymark Exam", self.exam, "assessment_plan")
        self.assertEqual(
            frappe.db.count("Assessment Result", {"assessment_plan": plan, "docstatus": 1}), 8
        )
        with self.assertRaises(DomainError):
            queries.detail(self.school["campus"], self.exam)

    def test_correction_amends_native_result_and_preserves_released_snapshot(self):
        self.mark_all()
        self.release()
        original = frappe.db.get_value(
            "Daymark Report Card",
            {"exam": self.exam, "student": self.student},
            ["name", "snapshot", "assessment_result"],
            as_dict=True,
        )
        marking.review(
            ReviewCommand(
                **self.base(),
                exam=self.exam,
                expected_revision=4,
                action="Reopen",
                reason="Approved correction to written-work marks",
            )
        )
        frappe.set_user(self.school["teacher"])
        marking.save_marks(
            MarkCommand(
                **self.base(),
                exam=self.exam,
                expected_revision=5,
                rows=[
                    {
                        "student": self.student,
                        "marks": [75, 18],
                        "comment": "Corrected after moderation.",
                    }
                ],
            )
        )
        marking.review(
            ReviewCommand(
                **self.base(), exam=self.exam, expected_revision=6, action="Request review"
            )
        )
        self.release(7)
        self.assertEqual(
            frappe.db.get_value("Daymark Report Card", original.name, "snapshot"), original.snapshot
        )
        self.assertEqual(
            frappe.db.get_value("Assessment Result", original.assessment_result, "docstatus"), 2
        )
        frappe.set_user(self.learner)
        cards = queries.released(self.school["campus"], self.student)
        self.assertEqual(cards[0]["version"], 2)
        self.assertEqual(cards[0]["grade"], "A")
        self.assertEqual(cards[0]["total_score"], "93.00")
        self.assertEqual(
            frappe.db.count("Daymark Report Card", {"exam": self.exam, "student": self.student}), 2
        )

    def test_missing_attendance_out_of_range_marks_and_self_release_are_rejected(self):
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            marking.review(
                ReviewCommand(
                    **self.base(), exam=self.exam, expected_revision=1, action="Request review"
                )
            )
        with self.assertRaises(DomainError):
            marking.save_marks(
                MarkCommand(
                    **self.base(),
                    exam=self.exam,
                    expected_revision=1,
                    rows=[{"student": self.student, "marks": [81, 20]}],
                )
            )
        self.mark_all()
        with self.assertRaises(DomainError):
            marking.review(
                ReviewCommand(**self.base(), exam=self.exam, expected_revision=3, action="Release")
            )
        self.assertEqual(frappe.db.count("Daymark Report Card", {"exam": self.exam}), 0)

    def test_changed_exam_attendance_requires_another_review(self):
        self.mark_all()
        frappe.set_user(self.school["owner"])
        attendance(
            RegisterCommand(
                **self.base(),
                school_class=self.school["school_class"],
                school_date=self.school["day"],
                register_kind="Exam",
                slot=self.exam,
                expected_revision=1,
                correction_reason="Corrected late arrival after roll call",
                entries=[
                    {
                        "student": r["student"],
                        "attendance": "Late" if r["student"] == self.student else "Present",
                    }
                    for r in self.roster
                ],
            )
        )
        with self.assertRaises(DomainError):
            self.release()
        self.assertEqual(frappe.db.count("Daymark Report Card", {"exam": self.exam}), 0)

    def test_foreign_teacher_and_cross_student_portal_read_are_denied(self):
        self.mark_all()
        self.release()
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            queries.detail(self.school["campus"], self.exam)
        frappe.set_user(self.learner)
        other = next(r["student"] for r in self.roster if r["student"] != self.student)
        with self.assertRaises(DomainError):
            queries.released(self.school["campus"], other)

    def prepare_learning_score(self):
        from daymark.assignments import authoring as homework
        from daymark.assignments import submissions
        from daymark.assignments.schemas import (
            GradeCommand,
            HomeworkCommand,
            SubmissionCommand,
        )
        from daymark.assignments.schemas import (
            PublishCommand as HomeworkPublish,
        )
        from daymark.courses import services as courses
        from daymark.courses.schemas import (
            CourseCommand,
            OutlineCommand,
            PublishCommand,
            SyncCommand,
        )

        frappe.set_user(self.school["teacher"])
        course = courses.create(
            CourseCommand(
                **self.base(),
                school_class=self.school["school_class"],
                title="Mapped reasoning",
                introduction="Practice your reasoning.",
                description="A course for assessed reasoning practice.",
            )
        )["course_link"]
        chapter = courses.outline(
            OutlineCommand(
                **self.base(),
                course_link=course,
                expected_revision=1,
                kind="Chapter",
                title="Reasoning skills",
            )
        )["name"]
        lesson = courses.outline(
            OutlineCommand(
                **self.base(),
                course_link=course,
                expected_revision=2,
                kind="Lesson",
                chapter=chapter,
                title="Equivalent fractions",
                body="Explain equal parts of one whole.",
            )
        )["name"]
        self.homework = homework.create(
            HomeworkCommand(
                **self.base(),
                course_link=course,
                lesson=lesson,
                title="Explain the whole",
                instructions="Explain why one half is two quarters.",
                due_at=frappe.utils.now_datetime() + timedelta(days=2),
                late_policy="Allow",
                max_versions=2,
                pass_percent=50,
                rubric=[{"label": "Reasoning", "max_points": 10}],
            )
        )["homework"]
        homework.publish(
            HomeworkPublish(**self.base(), homework=self.homework, expected_revision=1)
        )
        courses.publish(
            PublishCommand(**self.base(), course_link=course, expected_revision=3, published=True)
        )
        courses.sync(SyncCommand(**self.base(), course_link=course))
        frappe.set_user(self.learner)
        self.submission = submissions.submit(
            SubmissionCommand(
                **self.base(),
                homework=self.homework,
                expected_revision=0,
                answer="Two quarters occupy half of the whole.",
            )
        )["submission"]
        frappe.set_user(self.school["teacher"])
        submissions.grade(
            GradeCommand(
                **self.base(),
                homework=self.homework,
                submission=self.submission,
                expected_revision=1,
                marks=[9],
                feedback="Clear reasoning with one minor omission.",
            )
        )

    def revision(self):
        return frappe.db.get_value("Daymark Exam", self.exam, "revision")

    def approve_learning_mapping(self):
        from daymark.assessments import mapping
        from daymark.assessments.schemas import MappingCommand

        frappe.set_user(self.school["owner"])
        command = MappingCommand(
            **self.base(),
            exam=self.exam,
            expected_revision=self.revision(),
            criterion_index=1,
            source_type="Homework",
            source_name=self.homework,
        )
        result = mapping.approve(command)
        self.assertEqual(mapping.approve(command), result)
        return result["mapping"]

    def import_learning_score(self, name):
        from daymark.assessments import mapping
        from daymark.assessments.schemas import ImportMarksCommand

        frappe.set_user(self.school["teacher"])
        command = ImportMarksCommand(
            **self.base(),
            exam=self.exam,
            expected_revision=self.revision(),
            mapping=name,
            students=[r["student"] for r in self.roster],
        )
        result = mapping.transfer(command)
        self.assertEqual(mapping.transfer(command), result)
        return result

    def test_mapped_learning_score_retains_provenance_and_requires_independent_release(self):
        self.prepare_learning_score()
        mapping = self.approve_learning_mapping()
        result = self.import_learning_score(mapping)
        self.assertEqual(sum(r["status"] == "Missing completed score" for r in result["rows"]), 7)
        row = frappe.get_doc("Daymark Exam Mark", {"exam": self.exam, "student": self.student})
        self.assertEqual(frappe.parse_json(row.marks), [None, "18.00"])
        self.import_learning_score(mapping)
        self.assertEqual(frappe.db.count("Daymark Mark Import", {"mapping": mapping}), 1)
        attendance(
            RegisterCommand(
                **self.base(),
                school_class=self.school["school_class"],
                school_date=self.school["day"],
                register_kind="Exam",
                slot=self.exam,
                entries=[{"student": r["student"], "attendance": "Present"} for r in self.roster],
            )
        )
        with self.assertRaises(DomainError):
            marking.review(
                ReviewCommand(
                    **self.base(),
                    exam=self.exam,
                    expected_revision=self.revision(),
                    action="Request review",
                )
            )
        marking.save_marks(
            MarkCommand(
                **self.base(),
                exam=self.exam,
                expected_revision=self.revision(),
                rows=[
                    {
                        "student": r["student"],
                        "marks": [60, 18 if r["student"] == self.student else 12],
                    }
                    for r in self.roster
                ],
            )
        )
        marking.review(
            ReviewCommand(
                **self.base(),
                exam=self.exam,
                expected_revision=self.revision(),
                action="Request review",
            )
        )
        self.release(self.revision())
        frappe.set_user(self.learner)
        card = queries.released(self.school["campus"], self.student)[0]
        self.assertEqual(card["total_score"], "78.00")
        self.assertIn("import", card["mark_sources"]["1"])

    def test_changed_formative_score_blocks_review_and_manual_override_needs_reason(self):
        from daymark.assessments.mapping import validate_provenance
        from daymark.assignments import submissions
        from daymark.assignments.schemas import GradeCommand

        self.prepare_learning_score()
        mapping = self.approve_learning_mapping()
        self.import_learning_score(mapping)
        row = frappe.get_doc("Daymark Exam Mark", {"exam": self.exam, "student": self.student})
        validate_provenance(row)
        submissions.grade(
            GradeCommand(
                **self.base(),
                homework=self.homework,
                submission=self.submission,
                expected_revision=2,
                marks=[10],
                feedback="Corrected to full marks after checking the explanation.",
            )
        )
        with self.assertRaises(DomainError):
            validate_provenance(row)
        command = MarkCommand(
            **self.base(),
            exam=self.exam,
            expected_revision=self.revision(),
            rows=[{"student": self.student, "marks": [60, 19]}],
        )
        with self.assertRaises(DomainError):
            marking.save_marks(command)
        marking.save_marks(
            command.model_copy(
                update={
                    "idempotency_key": str(uuid4()),
                    "override_reason": "Moderated score after reviewing the original response",
                }
            )
        )
        row.reload()
        validate_provenance(row)
        self.assertIn("manual_override", frappe.parse_json(row.provenance)["1"])
        self.assertEqual(frappe.db.count("Daymark Mark Import", {"mapping": mapping}), 1)

    def test_mapping_requires_principal_approval_and_does_not_allow_another_class(self):
        from daymark.assessments import mapping
        from daymark.assessments.schemas import MappingCommand

        self.prepare_learning_score()
        command = MappingCommand(
            **self.base(),
            exam=self.exam,
            expected_revision=self.revision(),
            criterion_index=1,
            source_type="Homework",
            source_name=self.homework,
        )
        with self.assertRaises(DomainError):
            mapping.approve(command)
        frappe.set_user(self.school["owner"])
        with self.assertRaises(DomainError):
            mapping.approve(command.model_copy(update={"source_name": "unavailable-homework"}))
        self.assertEqual(frappe.db.count("Daymark Mark Mapping", {"exam": self.exam}), 0)
