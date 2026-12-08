from datetime import timedelta
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.attendance.policies import configure, policy_on, versions
from daymark.attendance.reports import monthly
from daymark.attendance.schemas import AttendancePolicyCommand, RegisterCommand
from daymark.attendance.services import get_register, submit
from daymark.core.errors import DomainError
from daymark.tests.fixtures import school_fixtures


class TestAttendancePolicy(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.school = school_fixtures()
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.school["owner"])

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def data(self):
        return AttendancePolicyCommand(
            **self.base(),
            effective_from=self.school["day"].replace(month=1, day=1),
            late_credit="None",
            excused_denominator="Exclude",
            reason="Explicit synthetic reporting policy",
        )

    def report(self):
        return monthly(
            self.school["campus"], self.school["school_class"], str(self.school["day"])[:7]
        )

    def test_unconfigured_percentage_then_exact_approved_credit(self):
        self.assertTrue(all(r["attendance_percent"] is None for r in self.report()["students"]))
        command = self.data()
        result = configure(command)
        self.assertEqual(configure(command), result)
        rows = get_register(self.school["campus"], self.school["school_class"], self.school["day"])[
            "entries"
        ]
        for index, row in enumerate(rows):
            row["attendance"] = (
                "Late" if index == 0 else "Absent-excused" if index == 1 else "Present"
            )
        register = submit(
            RegisterCommand(
                **self.base(),
                school_class=self.school["school_class"],
                school_date=self.school["day"],
                entries=[{"student": r["student"], "attendance": r["attendance"]} for r in rows],
            )
        )
        self.assertEqual(register["totals"]["present"], 7)  # Physical counts remain distinct.
        report = {r["student"]: r for r in self.report()["students"]}
        late, excused, present = [report[row["student"]] for row in rows[:3]]
        self.assertEqual(late["credited_days"], 0)
        self.assertEqual(late["attendance_percent"], 0)
        self.assertEqual(excused["reporting_days"], excused["eligible_days"] - 1)
        self.assertEqual(present["credited_days"], 1)
        self.assertTrue(all(not r["policy_unconfigured_days"] for r in report.values()))

    def test_future_version_preserves_report_and_forbids_retroactive_rewrite(self):
        first = self.data()
        configure(first)
        before = self.report()["students"]
        future = self.school["day"] + timedelta(days=1)
        configure(
            first.model_copy(update=self.base() | {"effective_from": future, "late_credit": "Full"})
        )
        self.assertEqual(before, self.report()["students"])
        self.assertEqual(policy_on(versions(first.campus), self.school["day"]).late_credit, "None")
        self.assertEqual(policy_on(versions(first.campus), future).late_credit, "Full")
        with self.assertRaises(DomainError):
            configure(first.model_copy(update=self.base()))
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            configure(first.model_copy(update=self.base()))
