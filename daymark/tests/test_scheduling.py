from datetime import time, timedelta
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.academics.schemas import MasterCommand
from daymark.academics.services import master
from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.scheduling.availability import substitutes
from daymark.scheduling.reschedule import reschedule
from daymark.scheduling.schemas import LessonCommand, RescheduleCommand, ScheduleCommand
from daymark.scheduling.services import create, update, workspace
from daymark.tests.fixtures import school_fixtures, user


class TestScheduling(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user(self.school["owner"])
        self.addCleanup(frappe.db.rollback)
        self.course = master(
            MasterCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                kind="Course",
                title="Mathematics",
            )
        )["name"]
        self.room = master(
            MasterCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                kind="Room",
                title="Room One",
            )
        )["name"]

    def data(self, **updates):
        return ScheduleCommand(
            **(
                dict(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    school_class=self.school["school_class"],
                    teacher=self.school["teacher"],
                    course=self.course,
                    room=self.room,
                    school_date=self.school["day"],
                    starts_at=time(9),
                    ends_at=time(10),
                )
                | updates
            )
        )

    def test_native_schedule_conflict_and_idempotency(self):
        data = self.data()
        result = create(data)
        self.assertEqual(create(data), result)
        self.assertEqual(
            frappe.db.count("Course Schedule", {"custom_daymark_campus": data.campus}), 1
        )
        with self.assertRaises(DomainError):
            create(self.data(starts_at=time(9, 30), ends_at=time(10, 30)))
        self.assertEqual(
            len(workspace(data.campus, data.school_date, data.school_date)["lessons"]), 1
        )

    def test_holiday_foreign_subject_and_room_capacity_rejected(self):
        saturday = self.school["day"] + timedelta(days=(5 - self.school["day"].weekday()) % 7)
        with self.assertRaises(DomainError):
            create(self.data(school_date=saturday))
        with self.assertRaises(DomainError):
            create(self.data(course="foreign-subject"))
        frappe.db.set_value("Room", self.room, "seating_capacity", "7")
        with self.assertRaises(DomainError):
            create(self.data())
        self.assertEqual(frappe.db.count("Daymark Lesson", {"campus": self.school["campus"]}), 0)

    def test_teacher_delivery_and_optimistic_revision(self):
        lesson = create(self.data())["lessons"][0]
        frappe.set_user(self.school["teacher"])
        payload = LessonCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            lesson=lesson,
            expected_revision=1,
            state="Delivered",
            notes="Fractions and equivalent values covered",
        )
        result = update(payload)
        self.assertEqual(result["revision"], 2)
        with self.assertRaises(DomainError):
            update(payload.model_copy(update={"idempotency_key": str(uuid4())}))
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            update(payload)

    def test_failed_recurrence_rolls_back_all_lessons(self):
        # Last teaching day of the session: first item is valid, repeated item is out of session.
        end = frappe.utils.getdate(
            frappe.db.get_value(
                "Academic Year",
                frappe.db.get_value("Daymark Class", self.school["school_class"], "academic_year"),
                "year_end_date",
            )
        )
        while end.weekday() > 4:
            end -= timedelta(days=1)
        with self.assertRaises((DomainError, frappe.ValidationError)):
            create(self.data(school_date=end, repeat_weeks=2))
        self.assertEqual(frappe.db.count("Daymark Lesson", {"campus": self.school["campus"]}), 0)
        self.assertEqual(
            frappe.db.count("Course Schedule", {"custom_daymark_campus": self.school["campus"]}), 0
        )

    def candidate(self):
        teacher = user("substitute-" + uuid4().hex[:10] + "@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": self.school["campus"],
                "user": teacher,
                "school_role": "Teacher",
                "active": 1,
            },
        )
        insert_owned(
            "Daymark Teaching Assignment",
            {
                "campus": self.school["campus"],
                "school_class": self.school["school_class"],
                "teacher": teacher,
                "start_date": self.school["day"].replace(month=1, day=1),
            },
        )
        return teacher

    def test_substitute_suggestions_and_locked_save_exclude_conflicts_and_disabled_users(self):
        from daymark.onboarding.schemas import ClassSetup
        from daymark.onboarding.services import create_class

        day = frappe.utils.getdate(frappe.utils.today())
        while day.weekday() > 4:
            day += timedelta(days=1)
        original = create(self.data(school_date=day))["lessons"][0]
        free, busy, disabled = self.candidate(), self.candidate(), self.candidate()
        frappe.db.set_value("User", disabled, "enabled", 0)
        other = create_class(
            ClassSetup(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                class_name="Other class",
                program="Grade 7",
            )
        )["school_class"]
        insert_owned(
            "Daymark Teaching Assignment",
            {
                "campus": self.school["campus"],
                "school_class": other,
                "teacher": busy,
                "start_date": day,
            },
        )
        room = master(
            MasterCommand(
                campus=self.school["campus"],
                idempotency_key=str(uuid4()),
                kind="Room",
                title="Other room",
            )
        )["name"]
        create(self.data(school_class=other, teacher=busy, room=room, school_date=day))
        available = substitutes(self.school["campus"], original)
        self.assertEqual([r["name"] for r in available["teachers"]], [free])
        command = LessonCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            lesson=original,
            expected_revision=1,
            state="Substituted",
            substitute=busy,
            notes="Review substitute availability",
        )
        with self.assertRaises(DomainError):
            update(command)
        command = command.model_copy(update={"idempotency_key": str(uuid4()), "substitute": free})
        result = update(command)
        self.assertEqual(update(command), result)
        self.assertEqual(frappe.db.get_value("Daymark Lesson", original, "substitute"), free)
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            substitutes(self.school["campus"], original)

    def test_reschedule_collision_rolls_back_then_valid_edit_preserves_identity(self):
        day = frappe.utils.getdate(frappe.utils.today())
        while day.weekday() > 4:
            day += timedelta(days=1)
        original = create(self.data(school_date=day))["lessons"][0]
        create(self.data(school_date=day, starts_at=time(11), ends_at=time(12)))
        native = frappe.db.get_value("Daymark Lesson", original, "schedule")
        command = RescheduleCommand(
            campus=self.school["campus"],
            idempotency_key=str(uuid4()),
            lesson=original,
            expected_revision=1,
            teacher=self.school["teacher"],
            room=self.room,
            school_date=day,
            starts_at=time(11, 30),
            ends_at=time(12, 30),
            reason="Review new lesson time",
        )
        with self.assertRaises(DomainError):
            reschedule(command)
        self.assertEqual(frappe.db.get_value("Daymark Lesson", original, "revision"), 1)
        command = command.model_copy(
            update={"idempotency_key": str(uuid4()), "starts_at": time(13), "ends_at": time(14)}
        )
        result = reschedule(command)
        self.assertEqual(reschedule(command), result)
        self.assertEqual(frappe.db.get_value("Daymark Lesson", original, "schedule"), native)
        self.assertEqual(
            frappe.db.count("Course Schedule", {"custom_daymark_campus": self.school["campus"]}), 2
        )
        with self.assertRaises(DomainError):
            reschedule(command.model_copy(update={"idempotency_key": str(uuid4())}))

    def test_lecture_report_reconciles_each_outcome_and_empty_teaching_day(self):
        from daymark.reporting.datasets import build
        from daymark.reporting.schemas import ReportQuery

        substitute = self.candidate()
        ids = []
        for index, state in enumerate(["Delivered", "Missed", "Substituted"]):
            lesson = create(self.data(starts_at=time(9 + index), ends_at=time(10 + index)))[
                "lessons"
            ][0]
            ids.append(lesson)
            update(
                LessonCommand(
                    campus=self.school["campus"],
                    idempotency_key=str(uuid4()),
                    lesson=lesson,
                    expected_revision=1,
                    state=state,
                    substitute=substitute if state == "Substituted" else None,
                    notes="Explicit synthetic lecture outcome",
                )
            )
        query = ReportQuery(
            report="Lectures",
            campuses=[self.school["campus"]],
            starts_on=self.school["day"],
            ends_on=self.school["day"],
        )
        report = build(query)
        self.assertEqual(report["state_counts"], {"Delivered": 1, "Missed": 1, "Substituted": 1})
        self.assertEqual({r["name"] for r in report["rows"]}, set(ids))
        empty_day = self.school["day"] + timedelta(days=1)
        empty = build(query.model_copy(update={"starts_on": empty_day, "ends_on": empty_day}))
        self.assertEqual((empty["row_count"], empty["state_counts"]), (0, {}))
        self.assertIn("not a missed lecture", empty["note"])
