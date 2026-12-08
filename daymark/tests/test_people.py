import calendar
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.context import authorize
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import DomainError
from daymark.employees import contracts, queries, services
from daymark.employees.policies import approved_contract, policy_on, working_dates
from daymark.employees.schemas import ContractCommand, EmployeeCommand, ExitCommand, PolicyCommand
from daymark.employees.schemas import ReviewCommand as ContractReview
from daymark.fees.configuration import demo_setup
from daymark.fees.schemas import FinanceSetup
from daymark.leave import queries as leave_queries
from daymark.leave import services as leave
from daymark.leave.schemas import RequestCommand, ReviewCommand
from daymark.staff_attendance import queries as staff_queries
from daymark.staff_attendance import services as staff
from daymark.staff_attendance.policies import period_record
from daymark.staff_attendance.schemas import MarkCommand, PeriodCommand
from daymark.tests.fixtures import school_fixtures, user


def people_fixture(cls):
    from frappe.desk.page.setup_wizard.install_fixtures import update_genders

    update_genders()
    cls.school = school_fixtures()
    suffix = uuid4().hex[:6].upper()
    demo_setup(
        FinanceSetup(
            campus=cls.school["campus"],
            idempotency_key=str(uuid4()),
            company_name="Daymark People " + suffix,
            abbreviation=suffix,
        )
    )
    cls.hr = user("hr-" + suffix.lower() + "@example.test")
    insert_owned(
        "Daymark Campus Membership",
        {"campus": cls.school["campus"], "user": cls.hr, "school_role": "HR", "active": 1},
    )
    year = date.today().year
    cls.year_start = date(year, 1, 1)
    cls.period_start = date.today().replace(day=1) - timedelta(days=1)
    cls.period_start = cls.period_start.replace(day=1)
    cls.period_end = cls.period_start.replace(
        day=calendar.monthrange(cls.period_start.year, cls.period_start.month)[1]
    )
    services.configure(
        PolicyCommand(
            campus=cls.school["campus"],
            idempotency_key=str(uuid4()),
            title="Explicit synthetic staff policy",
            effective_from=cls.year_start,
            daily_hours=8,
            leave_year_start_month=1,
            annual_paid_days=2,
            proration="Working Days",
            deposit_percent=10,
            deposit_cap=30000,
        )
    )
    frappe.db.commit()


class TestPeople(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        people_fixture(cls)

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def test_leave_reassignment_revokes_previous_approval_and_preserves_audit(self):
        from daymark.notifications.schemas import ReassignCommand
        from daymark.notifications.services import reassign_leave, workspace

        request = self.apply()
        unrelated = self.apply(day=self.days[1])
        name = request["request"] if isinstance(request, dict) else request
        manager = user("reviewer-" + uuid4().hex[:8] + "@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {
                "campus": self.school["campus"],
                "user": manager,
                "school_role": "Teacher",
                "active": 1,
            },
        )
        frappe.set_user(self.hr)
        change = ReassignCommand(
            **self.base(),
            request=name,
            expected_revision=1,
            manager=manager,
            reason="Assigned manager is unavailable this week",
        )
        result = reassign_leave(change)
        self.assertEqual(result, reassign_leave(change))
        frappe.set_user(self.school["owner"])
        with self.assertRaises(DomainError):
            leave.review(
                ReviewCommand(
                    **self.base(),
                    request=name,
                    expected_revision=2,
                    action="Manager Approve",
                    reason="Previous manager can no longer approve",
                )
            )
        frappe.set_user(manager)
        self.assertIn(
            name, [task["record"] for task in workspace(self.school["campus"])["approvals"]]
        )
        self.assertIn(
            name, [row.name for row in leave_queries.workspace(self.school["campus"])["requests"]]
        )
        self.assertNotIn(
            unrelated["request"],
            [row.name for row in leave_queries.workspace(self.school["campus"])["requests"]],
        )
        self.assertFalse(
            leave_queries.workspace(self.school["campus"])["employees"][0]["balance"]["configured"]
        )
        result = leave.review(
            ReviewCommand(
                **self.base(),
                request=name,
                expected_revision=2,
                action="Manager Approve",
                reason="Reviewed this employee's request",
            )
        )
        self.assertEqual(result["state"], "Manager Approved")
        self.assertEqual(
            frappe.db.count(
                "Daymark Audit Event",
                {
                    "campus": self.school["campus"],
                    "action": "leave.reassigned",
                    "reference_name": name,
                },
            ),
            1,
        )

    def setUp(self):
        super().setUp()
        frappe.set_user(self.hr)
        self.addCleanup(frappe.db.rollback)
        command = EmployeeCommand(
            **self.base(),
            first_name="Synthetic",
            last_name="Teacher",
            date_of_birth=date(1990, 1, 1),
            gender="Female",
            date_of_joining=self.year_start,
            user=self.school["teacher"],
            manager=self.school["owner"],
            employee_number="EMP-001",
        )
        self.employee = services.create(command)["employee"]
        self.assertEqual(services.create(command)["employee"], self.employee)
        self.contract = self.propose(
            "Initial", self.year_start, 30000, self.year_start + timedelta(days=30)
        )
        self.approve_contract(self.contract)
        self.policy = policy_on(self.school["campus"], self.year_start)
        self.days = working_dates(self.policy, self.period_start, self.period_end)

    def propose(self, kind, start, salary, probation=None):
        frappe.set_user(self.hr)
        return contracts.propose(
            ContractCommand(
                **self.base(),
                employee=self.employee,
                kind=kind,
                effective_from=start,
                basic_salary=salary,
                probation_until=probation,
                terms="Synthetic approved employment terms",
            )
        )["contract"]

    def approve_contract(self, name):
        frappe.set_user(self.school["owner"])
        cmd = ContractReview(
            **self.base(),
            contract=name,
            expected_revision=1,
            action="Approve",
            reason="Independent terms and budget review",
        )
        value = contracts.review(cmd)
        self.assertEqual(contracts.review(cmd), value)
        return value

    def apply(self, day=None, **kwargs):
        frappe.set_user(self.school["teacher"])
        values = {
            "employee": self.employee,
            "leave_kind": "Paid",
            "from_date": day or self.days[0],
            "to_date": day or self.days[0],
            "reason": "Synthetic family appointment",
        } | kwargs
        command = RequestCommand(**self.base(), **values)
        value = leave.request(command)
        self.assertEqual(leave.request(command), value)
        return value

    def review_leave(self, result, action, user=None):
        frappe.set_user(user or (self.school["owner"] if action == "Manager Approve" else self.hr))
        command = ReviewCommand(
            **self.base(),
            request=result["request"],
            expected_revision=result["revision"],
            action=action,
            reason="Independently reviewed supporting details",
        )
        value = leave.review(command)
        self.assertEqual(leave.review(command), value)
        return value

    def test_contract_history_approvals_and_private_fields(self):
        confirm_date = self.year_start + timedelta(days=31)
        confirmation = self.propose("Confirmation", confirm_date, 30000)
        frappe.set_user(self.hr)
        with self.assertRaises(DomainError):
            contracts.review(
                ContractReview(
                    **self.base(),
                    contract=confirmation,
                    expected_revision=1,
                    action="Approve",
                    reason="Invalid approval by proposer",
                )
            )
        self.approve_contract(confirmation)
        revised = self.propose("Revision", self.period_start, 36000)
        self.approve_contract(revised)
        self.assertEqual(
            Decimal(str(approved_contract(self.employee, confirm_date).basic_salary)), 30000
        )
        self.assertEqual(
            Decimal(str(approved_contract(self.employee, self.period_start).basic_salary)), 36000
        )
        with self.assertRaises(DomainError):
            self.propose("Initial", self.period_end, 40000)
        with self.assertRaises(DomainError):
            self.propose("Revision", self.period_start, 40000)
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            queries.detail(self.school["campus"], self.employee)
        self.assertFalse(frappe.has_permission("Employee", "read", self.employee))
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            leave_queries.workspace(self.school["campus"])

    def test_two_stage_leave_posts_only_after_hr_validation_and_cancels_once(self):
        requested = self.apply()
        self.assertFalse(frappe.db.exists("Leave Application", {"employee": self.employee}))
        with self.assertRaises(DomainError):
            self.review_leave(requested, "Manager Approve", self.school["teacher"])
        approved = self.review_leave(requested, "Manager Approve")
        with self.assertRaises(DomainError):
            self.review_leave(approved, "Validate", self.school["owner"])
        validated = self.review_leave(approved, "Validate")
        native = frappe.get_doc("Leave Application", validated["leave_application"])
        self.assertEqual((native.docstatus, native.total_leave_days), (1, 1))
        attendance = frappe.get_doc(
            "Attendance",
            {"employee": self.employee, "attendance_date": self.days[0], "docstatus": 1},
        )
        self.assertEqual(attendance.status, "On Leave")
        self.assertEqual(attendance.custom_daymark_campus, self.school["campus"])
        cancelled = self.review_leave(validated, "Cancel")
        self.assertEqual(cancelled["state"], "Cancelled")
        self.assertEqual(frappe.db.get_value("Attendance", attendance.name, "docstatus"), 2)
        self.assertFalse(frappe.db.exists("Leave Ledger Entry", {"transaction_name": native.name}))
        self.assertEqual(self.apply(self.days[1], to_date=self.days[2])["requested_days"], 2)
        self.assertFalse(frappe.has_permission("Employee", "read", self.employee))

    def test_pending_balance_overlap_holidays_and_withdrawal(self):
        request = self.apply(self.days[0], to_date=self.days[1])
        with self.assertRaises(DomainError):
            self.apply(self.days[2])
        with self.assertRaises(DomainError):
            self.apply(self.days[0], leave_kind="Unpaid")
        self.review_leave(request, "Withdraw", self.school["teacher"])
        half = self.apply(self.days[0], half_day=True, half_day_date=self.days[0])
        self.assertEqual(half["requested_days"], 0.5)
        validated = self.review_leave(self.review_leave(half, "Manager Approve"), "Validate")
        self.assertEqual(
            frappe.db.get_value(
                "Leave Application", validated["leave_application"], "total_leave_days"
            ),
            0.5,
        )
        holiday = next(
            self.period_start + timedelta(days=n)
            for n in range(7)
            if (self.period_start + timedelta(days=n)).weekday() == 6
        )
        with self.assertRaises(DomainError):
            self.apply(holiday)
        with self.assertRaises(DomainError):
            self.apply(
                date(self.year_start.year, 12, 31), to_date=date(self.year_start.year + 1, 1, 2)
            )

    def test_hourly_leave_native_fraction_and_remaining_attendance(self):
        requested = self.apply(hours=2)
        self.assertEqual(requested["requested_days"], 0.25)
        validated = self.review_leave(self.review_leave(requested, "Manager Approve"), "Validate")
        native = frappe.get_doc("Leave Application", validated["leave_application"])
        self.assertEqual(native.total_leave_days, 0.25)
        frappe.set_user(self.school["teacher"])
        visible = leave_queries.workspace(self.school["campus"])
        self.assertEqual(Decimal(visible["employees"][0]["balance"]["available"]), Decimal("1.75"))
        frappe.set_user(self.hr)
        ledger = frappe.get_all(
            "Leave Ledger Entry", filters={"transaction_name": native.name}, pluck="leaves"
        )
        self.assertEqual(sum(ledger), -0.25)
        self.assertFalse(
            frappe.db.exists(
                "Attendance",
                {"employee": self.employee, "attendance_date": self.days[0], "docstatus": 1},
            )
        )
        period = period_record(self.school["campus"], str(self.days[0])[:7])
        staff.mark(
            MarkCommand(
                **self.base(),
                attendance_date=self.days[0],
                expected_revision=period.revision,
                entries=[{"employee": self.employee, "status": "Present"}],
                reason="Verified six remaining working hours",
            )
        )
        row = frappe.db.get_value(
            "Attendance",
            {"employee": self.employee, "attendance_date": self.days[0], "docstatus": 1},
            ["status", "working_hours"],
            as_dict=True,
        )
        self.assertEqual((row.status, row.working_hours), ("Present", 6))
        self.review_leave(validated, "Cancel")
        self.assertFalse(
            frappe.db.exists(
                "Attendance",
                {"employee": self.employee, "attendance_date": self.days[0], "docstatus": 1},
            )
        )

    def test_staff_month_revisions_finalization_reopening_and_student_separation(self):
        frappe.set_user(self.hr)
        revision = 0
        student_count = frappe.db.count("Student Attendance")
        for day in self.days:
            result = staff.mark(
                MarkCommand(
                    **self.base(),
                    attendance_date=day,
                    expected_revision=revision,
                    entries=[{"employee": self.employee, "status": "Present"}],
                    reason="Checked synthetic staff register",
                )
            )
            revision = result["revision"]
        with self.assertRaises(DomainError):
            staff.mark(
                MarkCommand(
                    **self.base(),
                    attendance_date=self.days[0],
                    expected_revision=0,
                    entries=[{"employee": self.employee, "status": "Absent"}],
                    reason="Stale register must be rejected",
                )
            )
        period = str(self.period_start)[:7]
        report = staff_queries.month(self.school["campus"], period)
        self.assertEqual(report["exceptions"], [])
        frappe.set_user(self.school["owner"])
        cmd = PeriodCommand(
            **self.base(),
            period=period,
            expected_revision=revision,
            action="Finalize",
            reason="Month checked for payroll preparation",
        )
        finalized = staff.transition(cmd)
        self.assertEqual(staff.transition(cmd), finalized)
        with self.assertRaises(DomainError):
            self.apply()
        with self.assertRaises(DomainError):
            self.propose("Revision", self.period_start, 45000)
        frappe.set_user(self.school["owner"])
        reopened = staff.transition(
            PeriodCommand(
                **self.base(),
                period=period,
                expected_revision=finalized["revision"],
                action="Reopen",
                reason="Approved correction before payroll posting",
            )
        )
        corrected = staff.mark(
            MarkCommand(
                **self.base(),
                attendance_date=self.days[0],
                expected_revision=reopened["revision"],
                entries=[{"employee": self.employee, "status": "Half Day"}],
                reason="Corrected recorded half-day attendance",
            )
        )
        self.assertEqual(corrected["revision"], reopened["revision"] + 1)
        self.assertEqual(frappe.db.count("Student Attendance"), student_count)
        self.assertEqual(
            frappe.db.count(
                "Attendance", {"employee": self.employee, "attendance_date": self.days[0]}
            ),
            2,
        )
        self.assertEqual(
            frappe.db.count(
                "Attendance",
                {"employee": self.employee, "attendance_date": self.days[0], "docstatus": 1},
            ),
            1,
        )

    def test_missing_days_employment_exit_and_synchronous_revocation(self):
        frappe.set_user(self.school["owner"])
        with self.assertRaises(DomainError):
            staff.transition(
                PeriodCommand(
                    **self.base(),
                    period=str(self.period_start)[:7],
                    expected_revision=0,
                    action="Finalize",
                    reason="Missing staff attendance cannot finalize",
                )
            )
        exit_day = self.days[-1]
        result = services.exit_employee(
            ExitCommand(
                **self.base(),
                employee=self.employee,
                expected_revision=1,
                exit_date=exit_day,
                reason="Synthetic approved employment completion",
            )
        )
        self.assertEqual(result["revision"], 2)
        frappe.set_user(self.school["teacher"])
        with self.assertRaises(DomainError):
            authorize(self.school["campus"], "attendance")
        self.assertTrue(frappe.db.exists("Daymark Contract", self.contract))
        frappe.set_user(self.hr)
        with self.assertRaises(DomainError):
            staff.mark(
                MarkCommand(
                    **self.base(),
                    attendance_date=date.today(),
                    expected_revision=0,
                    entries=[{"employee": self.employee, "status": "Present"}],
                    reason="Attendance after employment must fail",
                )
            )

    def test_unpaid_leave_closed_payroll_and_atomic_native_failure(self):
        request = self.apply(leave_kind="Unpaid")
        approved = self.review_leave(request, "Manager Approve")
        with patch(
            "daymark.leave.services.audit", side_effect=RuntimeError("Synthetic audit failure")
        ):
            with self.assertRaises(RuntimeError):
                self.review_leave(approved, "Validate")
        self.assertFalse(frappe.db.exists("Leave Application", {"employee": self.employee}))
        self.assertFalse(frappe.db.exists("Attendance", {"employee": self.employee}))
        self.assertEqual(
            frappe.db.get_value("Daymark Leave Request", approved["request"], "state"),
            "Manager Approved",
        )
        validated = self.review_leave(approved, "Validate")
        ledger = frappe.get_all(
            "Leave Ledger Entry",
            filters={"transaction_name": validated["leave_application"]},
            fields=["is_lwp", "leaves"],
        )
        self.assertEqual([(row.is_lwp, row.leaves) for row in ledger], [(1, -1)])
        period = period_record(self.school["campus"], str(self.days[0])[:7])
        period.state = "Payroll Closed"
        save_owned(period)
        with self.assertRaises(DomainError):
            self.review_leave(validated, "Cancel")
        self.assertEqual(
            frappe.db.get_value("Leave Application", validated["leave_application"], "docstatus"), 1
        )
        frappe.set_user(self.school["owner"])
        with self.assertRaises(DomainError):
            staff.transition(
                PeriodCommand(
                    **self.base(),
                    period=period.period,
                    expected_revision=period.revision,
                    action="Reopen",
                    reason="Closed payroll cannot silently reopen",
                )
            )

    def test_future_exit_enforced_without_scheduler(self):
        frappe.set_user(self.school["owner"])
        services.exit_employee(
            ExitCommand(
                **self.base(),
                employee=self.employee,
                expected_revision=1,
                exit_date=date.today(),
                reason="Scheduled exit after the last working day",
            )
        )
        self.assertTrue(
            frappe.db.exists(
                "Daymark Campus Membership",
                {
                    "campus": self.school["campus"],
                    "user": self.school["teacher"],
                    "school_role": "Teacher",
                    "active": 1,
                },
            )
        )
        frappe.set_user(self.school["teacher"])
        authorize(self.school["campus"], "attendance")
        with patch("frappe.utils.today", return_value=str(date.today() + timedelta(days=1))):
            with self.assertRaises(DomainError):
                authorize(self.school["campus"], "attendance")

    def test_new_session_assigns_future_hrms_calendar_without_rewriting_old_calendar(self):
        from hrms.utils.holiday_list import get_holiday_list_for_employee

        from daymark.academics.schemas import SessionCommand
        from daymark.academics.sessions import create as create_session

        frappe.set_user(self.school["owner"])
        old = get_holiday_list_for_employee(self.employee, as_on=self.year_start)
        next_start = date(self.year_start.year + 1, 1, 1)
        create_session(
            SessionCommand(
                **self.base(),
                academic_year="HR " + str(next_start.year) + " " + uuid4().hex[:8],
                starts_on=next_start,
                ends_on=date(next_start.year, 12, 31),
                working_days=[0, 1, 2, 3, 4],
                reason="Reviewed next academic and staff calendar",
            )
        )
        result = services.configure(
            PolicyCommand(
                **self.base(),
                title="Reviewed next staff policy",
                effective_from=next_start,
                daily_hours=8,
                leave_year_start_month=1,
                annual_paid_days=2,
                proration="Working Days",
                deposit_percent=10,
                deposit_cap=30000,
            )
        )
        new_calendar = frappe.db.get_value("Daymark Staff Policy", result["policy"], "holiday_list")
        self.assertNotEqual(new_calendar, old)
        self.assertEqual(
            get_holiday_list_for_employee(self.employee, as_on=next_start), new_calendar
        )
        self.assertEqual(
            get_holiday_list_for_employee(self.employee, as_on=next_start - timedelta(days=1)), old
        )
        self.assertEqual(
            frappe.db.count(
                "Holiday List Assignment", {"assigned_to": self.employee, "docstatus": 1}
            ),
            2,
        )
