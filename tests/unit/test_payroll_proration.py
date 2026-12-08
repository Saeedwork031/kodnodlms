import unittest
from datetime import date, timedelta
from decimal import Decimal

from daymark.core.errors import DomainError
from daymark.payroll.calculations import earned_salary


class PayrollProrationTest(unittest.TestCase):
    def fixture(self):
        start, end = date(2026, 4, 1), date(2026, 4, 30)
        working = [
            start + timedelta(days=n)
            for n in range(30)
            if (start + timedelta(days=n)).weekday() < 5
        ]
        row = {
            "joining_date": "2026-04-10",
            "exit_date": "2026-04-20",
            "entries": [
                {"attendance_date": str(d), "status": "Present"}
                for d in working
                if 10 <= d.day <= 20
            ],
            "leave": [],
        }
        contracts = [
            {
                "name": "initial",
                "effective_from": "2026-04-10",
                "effective_to": None,
                "basic_salary": "30000",
            }
        ]
        return row, contracts, start, end, working

    def test_calendar_join_exit_includes_eligible_holidays(self):
        args = self.fixture()
        result = earned_salary(*args, 8, "Calendar Days")
        self.assertEqual(result["earned_basic"], "11000.00")
        self.assertEqual(Decimal(result["payment_days"]), 11)
        self.assertEqual(earned_salary(*args, 8, "Working Days")["earned_basic"], "9545.45")

    def test_calendar_revision_and_half_unpaid_leave(self):
        row, contracts, start, end, working = self.fixture()
        contracts.append(
            {
                "name": "revision",
                "effective_from": "2026-04-16",
                "effective_to": None,
                "basic_salary": "36000",
            }
        )
        row["leave"] = [
            {
                "from_date": "2026-04-17",
                "to_date": "2026-04-17",
                "leave_kind": "Unpaid",
                "hours": 0,
                "half_day": 1,
                "half_day_date": "2026-04-17",
            }
        ]
        result = earned_salary(row, contracts, start, end, working, 8, "Calendar Days")
        self.assertEqual(result["earned_basic"], "11400.00")
        self.assertEqual(Decimal(result["leave_without_pay"]), Decimal("0.5"))
        contracts[0]["effective_to"] = "2026-04-12"
        with self.assertRaises(DomainError):
            earned_salary(row, contracts, start, end, working, 8, "Calendar Days")
