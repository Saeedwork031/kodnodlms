import unittest
from decimal import Decimal

from daymark.attendance.domain import reporting_credit, totals, validate_roster
from daymark.core.errors import DomainError
from daymark.core.money import deposit_deduction, discounted, money, prorated


class MoneyRulesTest(unittest.TestCase):
    def test_partial_payment_and_credit_fixture(self):
        self.assertEqual(money("5000") - money("3000"), Decimal("2000.00"))
        self.assertEqual(money("4600") - money("3500"), Decimal("1100.00"))

    def test_discount_rounding_is_half_up(self):
        result = discounted("100.05", "10")
        self.assertEqual(
            result,
            {"gross": Decimal("100.05"), "discount": Decimal("10.01"), "net": Decimal("90.04")},
        )
        self.assertEqual(money("0.105"), Decimal("0.11"))

    def test_deposit_stops_at_cap_in_month_eleven(self):
        collected = Decimal(0)
        deductions = []
        for _ in range(11):
            value = deposit_deduction("30000", "30000", collected)
            deductions.append(value)
            collected += value
        self.assertEqual(deductions, [Decimal("3000.00")] * 10 + [Decimal("0.00")])
        self.assertEqual(collected, Decimal("30000.00"))

    def test_deposit_cannot_overcollect_on_last_month(self):
        self.assertEqual(deposit_deduction(30000, 30000, 29000), Decimal("1000.00"))
        self.assertEqual(deposit_deduction(30000, 30000, 31000), Decimal("0.00"))

    def test_proration_uses_actual_period_days(self):
        self.assertEqual(prorated("30000", 15, 30), Decimal("15000.00"))
        self.assertEqual(prorated("3100", 1, 31), Decimal("100.00"))
        with self.assertRaises(DomainError):
            prorated(100, 32, 31)
        with self.assertRaises(DomainError):
            discounted(100, 101)
        with self.assertRaises(DomainError):
            money("Infinity")


class RegisterRulesTest(unittest.TestCase):
    def test_percentage_policy_separates_credit_from_eligible_days(self):
        self.assertEqual(reporting_credit("Late", "Full", "Include"), (1, 1))
        self.assertEqual(reporting_credit("Late", "None", "Include"), (0, 1))
        self.assertEqual(reporting_credit("Absent-excused", "Full", "Exclude"), (0, 0))
        self.assertEqual(reporting_credit("Absent-excused", "Full", "Include"), (0, 1))
        self.assertEqual(reporting_credit("Unmarked", "Full", "Exclude"), (0, 1))
        self.assertEqual(reporting_credit("Present", "None", "Exclude"), (1, 1))

    def test_late_and_excused_mapping(self):
        rows = [{"attendance": state} for state in ["Present"] * 6 + ["Late", "Absent-excused"]]
        self.assertEqual(
            totals(rows), {"students": 8, "present": 7, "late": 1, "absent": 1, "excused": 1}
        )

    def test_missing_extra_or_duplicate_student_is_rejected(self):
        for ids in [["a"], ["a", "b", "c"], ["a", "a"]]:
            with self.subTest(ids=ids), self.assertRaises(DomainError):
                validate_roster(["a", "b"], [{"student": i} for i in ids])

    def test_order_changes_do_not_change_eligibility(self):
        validate_roster(["a", "b"], [{"student": "b"}, {"student": "a"}])


if __name__ == "__main__":
    unittest.main()
