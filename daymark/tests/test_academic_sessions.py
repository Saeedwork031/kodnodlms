from datetime import date, timedelta
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.academics.calendar import calendar_for, calendar_index, session_for
from daymark.academics.schemas import ActivateSession, HolidayCommand, SessionCommand, TermCommand
from daymark.academics.sessions import activate, create, holiday, term
from daymark.api.v1.school import overview
from daymark.attendance.reports import monthly
from daymark.core.context import authorize
from daymark.core.errors import DomainError
from daymark.onboarding.schemas import ClassSetup
from daymark.onboarding.services import create_class
from daymark.students.services import class_roster
from daymark.tests.fixtures import school_fixtures
from daymark.transport.policies import service_dates


class TestAcademicSessions(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.school["owner"])
        self.first = date(self.school["day"].year + 1, 1, 1)
        self.last = date(self.first.year, 12, 31)

    def base(self, campus=None):
        return {"campus": campus or self.school["campus"], "idempotency_key": str(uuid4())}

    def next_session(self, campus=None):
        command = SessionCommand(
            **self.base(campus),
            academic_year=f"DM Future {self.first.year}",
            starts_on=self.first,
            ends_on=self.last,
            working_days=list(range(5)),
            reason="Approved synthetic next academic session",
        )
        result = create(command)
        self.assertEqual(create(command), result)
        return command.academic_year

    def test_new_session_retains_original_calendar_roster_and_report(self):
        campus = self.school["campus"]
        old = frappe.db.get_value("Daymark Campus", campus, "academic_year")
        before = monthly(campus, self.school["school_class"], str(self.school["day"])[:7])
        calendar = calendar_for(campus, self.school["day"])
        new = self.next_session()
        command = ClassSetup(
            **self.base(), academic_year=new, class_name="Grade 7 A", program="Grade 7"
        )
        target = create_class(command)["school_class"]
        self.assertNotEqual(target, self.school["school_class"])
        self.assertEqual(frappe.db.get_value("Daymark Campus", campus, "academic_year"), old)
        self.assertEqual(calendar_for(campus, self.school["day"]), calendar)
        self.assertNotEqual(calendar_for(campus, self.first), calendar)
        self.assertEqual(
            before, monthly(campus, self.school["school_class"], str(self.school["day"])[:7])
        )
        self.assertEqual(
            class_roster(authorize(campus, "students"), self.school["school_class"], self.first), []
        )
        self.assertNotIn(
            self.school["school_class"],
            [c.name for c in overview(campus, str(self.first))["data"]["classes"]],
        )
        with self.assertRaises(DomainError):
            activate(
                ActivateSession(
                    **self.base(), academic_year=new, reason="Too early to make current"
                )
            )
        with self.assertRaises(DomainError):
            create_class(command.model_copy(update={"idempotency_key": str(uuid4())}))
        with (
            patch.dict(frappe.flags, {"in_test": False}),
            self.assertRaises(frappe.PermissionError),
        ):
            frappe.get_doc("Daymark Academic Session", session_for(campus, new).name).on_trash()

    def test_overlapping_session_and_foreign_class_session_rejected(self):
        with self.assertRaises(DomainError):
            create(
                SessionCommand(
                    **self.base(),
                    academic_year="Overlapping " + uuid4().hex[:6],
                    starts_on=self.school["day"],
                    ends_on=self.last,
                    working_days=[0, 1, 2, 3, 4],
                    reason="Overlapping calendar rejected",
                )
            )
        new = self.next_session()
        with self.assertRaises(DomainError):
            create_class(
                ClassSetup(
                    **self.base(self.school["other_campus"]),
                    academic_year=new,
                    class_name="Grade 7 A",
                    program="Grade 7",
                )
            )
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            self.next_session()

    def test_terms_are_campus_scoped_and_must_fit_without_overlap(self):
        year = self.next_session()
        self.next_session(self.school["other_campus"])
        command = TermCommand(
            **self.base(),
            academic_year=year,
            title="First term",
            starts_on=self.first,
            ends_on=date(self.first.year, 6, 30),
        )
        first = term(command)
        self.assertEqual(term(command), first)
        second = term(command.model_copy(update=self.base(self.school["other_campus"])))
        self.assertNotEqual(first, second)
        with self.assertRaises(DomainError):
            term(command.model_copy(update=self.base() | {"title": "Overlapping term"}))
        with self.assertRaises(DomainError):
            term(
                command.model_copy(
                    update=self.base() | {"starts_on": self.first - timedelta(days=1)}
                )
            )

    def test_future_holiday_amendments_are_audited_and_preserve_past(self):
        year = self.next_session()
        day = self.first
        while day.weekday() > 4:
            day += timedelta(days=1)
        campus = self.school["campus"]
        old_calendar = calendar_for(campus, self.school["day"])
        command = HolidayCommand(
            **self.base(),
            academic_year=year,
            school_date=day,
            is_holiday=True,
            reason="Approved future campus holiday",
        )
        event = holiday(command)
        self.assertEqual(holiday(command), event)
        self.assertFalse(calendar_index(campus, day, day)[day])
        self.assertEqual(service_dates(campus, day, day), [])
        self.assertEqual(calendar_for(campus, self.school["day"]), old_calendar)
        holiday(
            command.model_copy(
                update=self.base() | {"is_holiday": False, "reason": "Approved future teaching day"}
            )
        )
        self.assertEqual(service_dates(campus, day, day), [day])
        self.assertEqual(frappe.db.count("Daymark Calendar Event", {"campus": campus}), 2)
        with self.assertRaises(DomainError):
            holiday(command.model_copy(update=self.base() | {"school_date": self.school["day"]}))
