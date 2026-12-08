import unittest
from datetime import date

from daymark.core.errors import DomainError
from daymark.fees.calculations import amount_for, billing_dates, month_bounds


class FeeCalendarTests(unittest.TestCase):
    def test_month_end_leap_year_and_next_month_due(self):
        self.assertEqual(
            billing_dates(date(2024, 2, 1), 31, 31, 0), (date(2024, 2, 29), date(2024, 2, 29))
        )
        self.assertEqual(
            billing_dates(date(2025, 2, 1), 30, 31, 0), (date(2025, 2, 28), date(2025, 2, 28))
        )
        self.assertEqual(
            billing_dates(date(2025, 12, 1), 31, 5, 1), (date(2025, 12, 31), date(2026, 1, 5))
        )

    def test_proration_rounding_and_one_time_charges(self):
        self.assertEqual(
            amount_for(1000, 10, False, "Monthly", 15, 31, "Calendar Days")["net"], "435.48"
        )
        self.assertEqual(
            amount_for(1000, 0, False, "Annual", 15, 31, "Calendar Days")["net"], "1000.00"
        )
        self.assertEqual(amount_for(1000, 0, True, "Monthly", 15, 31, "Full Month")["net"], "0.00")
        with self.assertRaises(DomainError):
            amount_for(1000, 0, False, "Monthly", 15, 31, "Unconfigured")

    def test_invalid_period_and_calendar(self):
        for period in ["0000-01", "2025-13", "2025-1"]:
            with self.assertRaises(DomainError):
                month_bounds(period)
        with self.assertRaises(DomainError):
            billing_dates(date(2025, 1, 1), 10, 5, 0)
