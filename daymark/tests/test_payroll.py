from datetime import date
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import frappe
from frappe.tests import IntegrationTestCase

from daymark.core.documents import insert_owned
from daymark.core.errors import DomainError
from daymark.core.money import money
from daymark.employees import contracts
from daymark.employees import services as employees
from daymark.employees.policies import policy_on, working_dates
from daymark.employees.schemas import ContractCommand, EmployeeCommand, ExitCommand, PolicyCommand
from daymark.employees.schemas import ReviewCommand as ContractReview
from daymark.fees.configuration import demo_setup as finance_setup
from daymark.fees.schemas import FinanceSetup
from daymark.leave import services as leave
from daymark.leave.schemas import RequestCommand as LeaveCommand
from daymark.leave.schemas import ReviewCommand as LeaveReview
from daymark.payroll import auxiliary, configuration, queries, services
from daymark.payroll.preview import balance
from daymark.payroll.schemas import (
    AdjustmentCommand,
    AdvanceCommand,
    AuxiliaryReview,
    DemoSetup,
    PrepareCommand,
    ReviewCommand,
)
from daymark.staff_attendance import services as staff
from daymark.staff_attendance.policies import month_bounds, period_record
from daymark.staff_attendance.schemas import MarkCommand, PeriodCommand
from daymark.tests.fixtures import school_fixtures, user


class TestPayroll(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.year = date.today().year - 1
        cls.school = school_fixtures(year=cls.year)
        suffix = uuid4().hex[:6].upper()
        finance_setup(
            FinanceSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                company_name="Daymark Payroll " + suffix,
                abbreviation=suffix,
            )
        )
        cls.hr = user("payroll-hr-" + suffix.lower() + "@example.test")
        insert_owned(
            "Daymark Campus Membership",
            {"campus": cls.school["campus"], "user": cls.hr, "school_role": "HR", "active": 1},
        )
        employees.configure(
            PolicyCommand(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                title="Synthetic deposit and working-day payroll policy",
                effective_from=date(cls.year, 1, 1),
                daily_hours=8,
                leave_year_start_month=1,
                annual_paid_days=12,
                proration="Working Days",
                deposit_percent=10,
                deposit_cap=30000,
            )
        )
        configuration.demo_setup(
            DemoSetup(
                campus=cls.school["campus"],
                idempotency_key=str(uuid4()),
                deposit_timing="Confirmation month",
                policy_reference="Synthetic approved policy: deposit starts in confirmation month, no tax.",
            )
        )
        frappe.db.commit()

    def base(self):
        return {"campus": self.school["campus"], "idempotency_key": str(uuid4())}

    def setUp(self):
        super().setUp()
        self.addCleanup(frappe.db.rollback)
        frappe.set_user(self.hr)
        self.employee = employees.create(
            EmployeeCommand(
                **self.base(),
                first_name="Payroll",
                last_name="Fixture",
                date_of_birth=date(1990, 1, 1),
                gender="Female",
                date_of_joining=date(self.year, 1, 1),
                user=self.school["teacher"],
                manager=self.school["owner"],
                employee_number="PAY-001",
            )
        )["employee"]
        self.contract("Initial", date(self.year, 1, 1), 30000, date(self.year, 1, 1))
        self.contract("Confirmation", date(self.year, 1, 2), 30000)
        self.settings = configuration.settings_for(self.school["campus"])

    def contract(self, kind, start, salary, probation=None):
        frappe.set_user(self.hr)
        result = contracts.propose(
            ContractCommand(
                **self.base(),
                employee=self.employee,
                kind=kind,
                effective_from=start,
                basic_salary=salary,
                probation_until=probation,
                terms="Synthetic payroll test terms",
            )
        )
        frappe.set_user(self.school["owner"])
        contracts.review(
            ContractReview(
                **self.base(),
                contract=result["contract"],
                expected_revision=1,
                action="Approve",
                reason="Independent synthetic review",
            )
        )

    def finalize(self, month, overrides=None):
        period = f"{self.year}-{month:02d}"
        start, end = month_bounds(period)
        policy = policy_on(self.school["campus"], start)
        frappe.set_user(self.hr)
        days = working_dates(policy, start, end)
        employee = frappe.get_doc("Employee", self.employee)
        days = [
            d
            for d in days
            if d >= employee.date_of_joining
            and (not employee.relieving_date or d <= employee.relieving_date)
        ]
        for day in days:
            if frappe.db.exists(
                "Attendance", {"employee": self.employee, "attendance_date": day, "docstatus": 1}
            ):
                continue
            doc = period_record(self.school["campus"], period)
            staff.mark(
                MarkCommand(
                    **self.base(),
                    attendance_date=day,
                    expected_revision=doc.revision if doc else 0,
                    entries=[
                        {"employee": self.employee, "status": (overrides or {}).get(day, "Present")}
                    ],
                    reason="Verified synthetic attendance",
                )
            )
        frappe.set_user(self.school["owner"])
        doc = period_record(self.school["campus"], period)
        staff.transition(
            PeriodCommand(
                **self.base(),
                period=period,
                expected_revision=doc.revision,
                action="Finalize",
                reason="Staff inputs checked independently",
            )
        )
        return period, days

    def prepare(self, period):
        frappe.set_user(self.hr)
        command = PrepareCommand(
            **self.base(), period=period, reason="Reviewed staff input preview"
        )
        result = services.prepare(command)
        self.assertEqual(services.prepare(command), result)
        return result

    def review(self, result, action, day=None):
        frappe.set_user(self.school["owner"])
        command = ReviewCommand(
            **self.base(),
            run=result["run"],
            expected_revision=result["revision"],
            action=action,
            reason="Independent payroll budget and source review",
            posting_date=day,
            payment_reference="PAY-" + uuid4().hex[:12],
        )
        value = services.review(command)
        self.assertEqual(services.review(command), value)
        return value

    def assert_balanced(self, journal):
        entries = frappe.get_all(
            "GL Entry",
            filters={"voucher_type": "Journal Entry", "voucher_no": journal, "is_cancelled": 0},
            fields=["debit", "credit"],
        )
        self.assertTrue(entries)
        self.assertEqual(
            sum(money(r.debit) for r in entries), sum(money(r.credit) for r in entries)
        )

    def test_deposit_ten_native_payrolls_then_zero_and_liability(self):
        for month in range(1, 12):
            period, _ = self.finalize(month)
            result = self.prepare(period)
            row = frappe.parse_json(
                frappe.db.get_value("Daymark Payroll Run", result["run"], "preview")
            )["rows"][0]
            self.assertEqual(money(row["amounts"]["deposit"]), Decimal(3000 if month <= 10 else 0))
            posted = self.review(result, "Approve")
            self.assert_balanced(posted["accrual_entry"])
            native = frappe.parse_json(
                frappe.db.get_value("Daymark Payroll Run", result["run"], "native_documents")
            )[0]
            slip = frappe.get_doc("Salary Slip", native["salary_slip"])
            self.assertEqual(slip.docstatus, 1)
            self.assertEqual(money(slip.net_pay), Decimal(27000 if month <= 10 else 30000))
        self.assertEqual(
            balance(self.settings, self.employee, self.settings.deposit_account, credit=True),
            Decimal(30000),
        )
        self.assertEqual(
            frappe.db.count("Salary Slip", {"employee": self.employee, "docstatus": 1}), 11
        )

    def test_approval_payment_retry_reversal_and_scoped_payslip(self):
        period, _ = self.finalize(2)
        prepared = self.prepare(period)
        from daymark.core.commands import stable_id
        from daymark.jobs.outbox import deliver

        event = stable_id(self.school["campus"], "payroll-review:" + prepared["run"])
        self.assertTrue(deliver(event))
        self.assertFalse(deliver(event))
        recipients = frappe.get_all(
            "Daymark Notification",
            filters={"campus": self.school["campus"], "topic": "payroll.approval"},
            pluck="recipient",
        )
        self.assertIn(self.school["owner"], recipients)
        self.assertNotIn(self.hr, recipients)
        with self.assertRaises(DomainError):
            services.review(
                ReviewCommand(
                    **self.base(),
                    run=prepared["run"],
                    expected_revision=1,
                    action="Approve",
                    reason="Preparer cannot approve",
                )
            )
        with self.assertRaises(DomainError):
            self.review(prepared, "Pay", date(self.year, 2, 28))
        posted = self.review(prepared, "Approve")
        with self.assertRaises(DomainError):
            self.prepare(period)
        paid = self.review(posted, "Pay", month_bounds(period)[1])
        self.assert_balanced(paid["payment_entry"])
        self.assertEqual(
            balance(self.settings, self.employee, self.settings.payable_account, credit=True), 0
        )
        frappe.set_user(self.school["teacher"])
        payslips = queries.payslips(self.school["campus"])["rows"]
        self.assertEqual(len(payslips), 1)
        self.assertEqual(money(payslips[0]["net"]), 27000)
        with self.assertRaises(DomainError):
            queries.detail(self.school["campus"], prepared["run"])
        self.assertFalse(frappe.has_permission("Salary Slip", "read", payslips[0]["salary_slip"]))
        reversed_run = self.review(paid, "Reverse")
        self.assertEqual(reversed_run["state"], "Reversed")
        self.assertEqual(
            balance(self.settings, self.employee, self.settings.deposit_account, credit=True), 0
        )
        self.assertEqual(
            frappe.db.get_value("Salary Slip", payslips[0]["salary_slip"], "docstatus"), 2
        )
        revised = self.prepare(period)
        self.assertEqual(frappe.db.get_value("Daymark Payroll Run", revised["run"], "version"), 2)
        self.review(revised, "Approve")

    def test_advance_recovery_adjustment_and_ledger_reconciliation(self):
        frappe.set_user(self.hr)
        advance = auxiliary.request(
            AdvanceCommand(
                **self.base(),
                employee=self.employee,
                amount=6000,
                installment=2000,
                posting_date=date(self.year, 1, 10),
                first_period=f"{self.year}-01",
                reason="Approved synthetic salary advance",
            ),
            "Advance",
        )
        frappe.set_user(self.school["owner"])
        auxiliary.review(
            AuxiliaryReview(
                **self.base(),
                kind="Advance",
                record=advance["record"],
                expected_revision=1,
                action="Approve",
                reason="Independent advance cash approval",
            )
        )
        self.assertEqual(balance(self.settings, self.employee, self.settings.advance_account), 6000)
        first = self.review(self.prepare(self.finalize(1)[0]), "Approve")
        self.assertEqual(balance(self.settings, self.employee, self.settings.advance_account), 4000)
        frappe.set_user(self.hr)
        adjustment = auxiliary.request(
            AdjustmentCommand(
                **self.base(),
                employee=self.employee,
                source_run=first["run"],
                target_period=f"{self.year}-02",
                kind="Earning",
                amount=750,
                reason="Approved correction to January salary",
            ),
            "Adjustment",
        )
        frappe.set_user(self.school["owner"])
        auxiliary.review(
            AuxiliaryReview(
                **self.base(),
                kind="Adjustment",
                record=adjustment["record"],
                expected_revision=1,
                action="Approve",
                reason="Independent correction approval",
            )
        )
        second = self.review(self.prepare(self.finalize(2)[0]), "Approve")
        preview = frappe.parse_json(
            frappe.db.get_value("Daymark Payroll Run", second["run"], "preview")
        )
        self.assertEqual(money(preview["rows"][0]["net"]), 25750)
        self.assertEqual(balance(self.settings, self.employee, self.settings.advance_account), 2000)
        with self.assertRaises(DomainError):
            self.review(first, "Reverse")

    def test_native_failure_rolls_back_slips_journals_and_period_close(self):
        period, _ = self.finalize(3)
        prepared = self.prepare(period)
        with patch(
            "daymark.payroll.services.audit", side_effect=RuntimeError("Synthetic audit failure")
        ):
            with self.assertRaises(RuntimeError):
                self.review(prepared, "Approve")
        self.assertFalse(frappe.db.exists("Salary Slip", {"employee": self.employee}))
        self.assertFalse(
            frappe.db.exists("Salary Structure Assignment", {"employee": self.employee})
        )
        self.assertEqual(period_record(self.school["campus"], period).state, "Finalized")
        self.assertEqual(
            frappe.db.get_value("Daymark Payroll Run", prepared["run"], "state"), "Prepared"
        )
        self.assertEqual(
            balance(self.settings, self.employee, self.settings.deposit_account, credit=True), 0
        )
        self.review(prepared, "Approve")

    def test_hourly_unpaid_and_midmonth_contract_proration(self):
        self.contract("Revision", date(self.year, 4, 16), 36000)
        policy = policy_on(self.school["campus"], date(self.year, 4, 1))
        working = working_dates(policy, date(self.year, 4, 1), date(self.year, 4, 30))
        leave_day = working[0]
        frappe.set_user(self.school["teacher"])
        request = leave.request(
            LeaveCommand(
                **self.base(),
                employee=self.employee,
                leave_kind="Unpaid",
                from_date=leave_day,
                to_date=leave_day,
                hours=2,
                reason="Synthetic unpaid appointment",
            )
        )
        for actor, action in [(self.school["owner"], "Manager Approve"), (self.hr, "Validate")]:
            frappe.set_user(actor)
            request = leave.review(
                LeaveReview(
                    **self.base(),
                    request=request["request"],
                    expected_revision=request["revision"],
                    action=action,
                    reason="Independent attendance reconciliation",
                )
            )
        result = self.review(
            self.prepare(self.finalize(4, {working[1]: "Half Day", working[2]: "Absent"})[0]),
            "Approve",
        )
        row = frappe.parse_json(
            frappe.db.get_value("Daymark Payroll Run", result["run"], "preview")
        )["rows"][0]
        expected = money(
            (
                Decimal(30000) * (sum(d.day < 16 for d in working) - Decimal("1.75"))
                + Decimal(36000) * sum(d.day >= 16 for d in working)
            )
            / len(working)
        )
        self.assertEqual(money(row["earned_basic"]), expected)
        self.assertEqual(Decimal(row["leave_without_pay"]), Decimal("0.25"))
        self.assertEqual(Decimal(row["absent_days"]), Decimal("1.5"))
        self.assertEqual(money(row["amounts"]["deposit"]), 3000)

    def test_join_exit_proration_uses_native_employee_boundaries(self):
        frappe.set_user(self.school["owner"])
        frappe.set_user(self.school["owner"])
        employees.exit_employee(
            ExitCommand(
                **self.base(),
                employee=self.employee,
                expected_revision=1,
                exit_date=date(self.year, 1, 31),
                reason="Synthetic employment completion",
            )
        )
        frappe.set_user(self.hr)
        self.employee = employees.create(
            EmployeeCommand(
                **self.base(),
                first_name="Midmonth",
                last_name="Joiner",
                date_of_birth=date(1991, 1, 1),
                gender="Male",
                date_of_joining=date(self.year, 3, 10),
                manager=self.school["owner"],
                employee_number="PAY-002",
            )
        )["employee"]
        self.contract("Initial", date(self.year, 3, 10), 30000)
        frappe.set_user(self.school["owner"])
        employees.exit_employee(
            ExitCommand(
                **self.base(),
                employee=self.employee,
                expected_revision=1,
                exit_date=date(self.year, 3, 20),
                reason="Synthetic short contract completion",
            )
        )
        period, eligible = self.finalize(3)
        result = self.review(self.prepare(period), "Approve")
        row = frappe.parse_json(
            frappe.db.get_value("Daymark Payroll Run", result["run"], "preview")
        )["rows"][0]
        all_days = working_dates(
            policy_on(self.school["campus"], date(self.year, 3, 1)), *month_bounds(period)
        )
        self.assertEqual(money(row["gross"]), money(Decimal(30000) * len(eligible) / len(all_days)))
        self.assertEqual(money(row["amounts"]["deposit"]), 0)
        self.assertEqual(Decimal(row["payment_days"]), len(eligible))

    def test_reviewed_withholding_missing_review_and_native_tax_liability(self):
        # Explicit test-only policy setup; no production endpoint can edit approved settings.
        frappe.db.set_value(
            "Daymark Payroll Settings", self.settings.name, "tax_mode", "Reviewed withholding"
        )
        period, _ = self.finalize(5)
        with self.assertRaises(DomainError):
            self.prepare(period)
        frappe.set_user(self.hr)
        prepared = services.prepare(
            PrepareCommand(
                **self.base(),
                period=period,
                reason="Reviewed manual withholding",
                withholding=[
                    {
                        "employee": self.employee,
                        "amount": "750.00",
                        "reason": "Synthetic reviewed withholding fixture",
                    }
                ],
            )
        )
        result = self.review(prepared, "Approve")
        self.assert_balanced(result["accrual_entry"])
        self.assertEqual(
            balance(self.settings, self.employee, self.settings.tax_account, credit=True), 750
        )
        self.assertEqual(
            balance(self.settings, self.employee, self.settings.payable_account, credit=True), 26250
        )
        frappe.set_user(self.school["teacher"])
        self.assertFalse(
            frappe.has_permission("Salary Structure", "read", self.settings.salary_structure)
        )

    def test_changed_preview_and_closed_accounting_period_are_atomic(self):
        period, _ = self.finalize(6)
        prepared = self.prepare(period)
        frappe.set_user(self.hr)
        requested = auxiliary.request(
            AdvanceCommand(
                **self.base(),
                employee=self.employee,
                amount=2000,
                installment=2000,
                posting_date=date(self.year, 6, 10),
                first_period=period,
                reason="Advance after the original preview",
            ),
            "Advance",
        )
        frappe.set_user(self.school["owner"])
        auxiliary.review(
            AuxiliaryReview(
                **self.base(),
                kind="Advance",
                record=requested["record"],
                expected_revision=1,
                action="Approve",
                reason="Independent advance review",
            )
        )
        with self.assertRaises(DomainError):
            self.review(prepared, "Approve")
        self.assertFalse(frappe.db.exists("Salary Slip", {"employee": self.employee}))
        self.review(prepared, "Reject")
        refreshed = self.prepare(period)
        frappe.db.set_value(
            "Company", self.settings.company, "accounts_frozen_till_date", month_bounds(period)[1]
        )
        with self.assertRaises(DomainError):
            self.review(refreshed, "Approve")
        self.assertFalse(frappe.db.exists("Salary Slip", {"employee": self.employee}))
        frappe.db.set_value("Company", self.settings.company, "accounts_frozen_till_date", None)
        posted = self.review(refreshed, "Approve")
        self.assertEqual(posted["state"], "Posted")

    def test_missing_finalization_negative_net_and_scope(self):
        with self.assertRaises(DomainError):
            self.prepare(f"{self.year}-01")
        period, _ = self.finalize(1)
        frappe.set_user(self.hr)
        advance = auxiliary.request(
            AdvanceCommand(
                **self.base(),
                employee=self.employee,
                amount=40000,
                installment=40000,
                posting_date=date(self.year, 1, 10),
                first_period=period,
                reason="Excessive installment must block payroll",
            ),
            "Advance",
        )
        frappe.set_user(self.school["owner"])
        auxiliary.review(
            AuxiliaryReview(
                **self.base(),
                kind="Advance",
                record=advance["record"],
                expected_revision=1,
                action="Approve",
                reason="Synthetic negative net boundary",
            )
        )
        with self.assertRaises(DomainError):
            self.prepare(period)
        frappe.set_user(self.school["outsider"])
        with self.assertRaises(DomainError):
            queries.workspace(self.school["campus"])

    def test_exited_employee_deposit_return_is_independent_bounded_balanced_and_reversible(self):
        from daymark.payroll import deposits
        from daymark.payroll.schemas import DepositReturnCommand

        period, _ = self.finalize(1)
        posted = self.review(self.prepare(period), "Approve")
        paid = self.review(posted, "Pay", date(self.year, 1, 31))
        fields = dict(
            employee=self.employee,
            amount=1500,
            posting_date=date(self.year, 2, 2),
            reason="Final settlement and employee deposit return reviewed",
        )
        frappe.set_user(self.hr)
        with self.assertRaises(DomainError):
            deposits.request(DepositReturnCommand(**self.base(), **fields))
        frappe.set_user(self.school["owner"])
        employees.exit_employee(
            ExitCommand(
                **self.base(),
                employee=self.employee,
                expected_revision=1,
                exit_date=date(self.year, 2, 1),
                reason="Approved end of employment for final settlement",
            )
        )
        frappe.set_user(self.hr)
        command = DepositReturnCommand(**self.base(), **fields)
        requested = deposits.request(command)
        self.assertEqual(deposits.request(command), requested)
        with self.assertRaises(DomainError):
            auxiliary.review(
                AuxiliaryReview(
                    **self.base(),
                    kind="Deposit Return",
                    record=requested["record"],
                    expected_revision=1,
                    action="Approve",
                    reason="Preparer may not approve",
                )
            )
        frappe.set_user(self.school["owner"])
        approve = AuxiliaryReview(
            **self.base(),
            kind="Deposit Return",
            record=requested["record"],
            expected_revision=1,
            action="Approve",
            reason="Independent settlement verification",
        )
        returned = auxiliary.review(approve)
        self.assertEqual(auxiliary.review(approve), returned)
        self.assertEqual(returned["state"], "Paid")
        journal = frappe.db.get_value(
            "Daymark Deposit Return", requested["record"], "journal_entry"
        )
        self.assert_balanced(journal)
        self.assertEqual(
            balance(self.settings, self.employee, self.settings.deposit_account, credit=True), 1500
        )
        with self.assertRaises(DomainError):
            self.review(paid, "Reverse")
        frappe.set_user(self.hr)
        with self.assertRaises(DomainError):
            deposits.request(DepositReturnCommand(**self.base(), **(fields | {"amount": 1501})))
        frappe.set_user(self.school["owner"])
        auxiliary.review(
            AuxiliaryReview(
                **self.base(),
                kind="Deposit Return",
                record=requested["record"],
                expected_revision=returned["revision"],
                action="Reverse",
                reason="Approved settlement correction before reissuing",
            )
        )
        self.assertEqual(
            balance(self.settings, self.employee, self.settings.deposit_account, credit=True), 3000
        )
