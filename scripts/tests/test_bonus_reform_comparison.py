#!/usr/bin/env python3
"""Independent integer oracle for BonusReformComparison.

The rate thresholds and rates come from the repository corpus. Both quick-
deduction schedules are derived from those brackets rather than copied from
the Lean module. The finite checks corroborate the reported examples; the
universal claims are checked by Lean in CnLaw/Examples/BonusReformComparison.lean.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _schedule_tables() -> tuple[
    list[tuple[int | None, int, int]], list[tuple[int | None, int, int]]
]:
    text = (ROOT / "corpus/income_tax_law.md").read_text(encoding="utf-8")
    table = text.split("个人所得税税率表一（综合所得适用）", 1)[1].split(
        "个人所得税税率表二", 1
    )[0]
    rows: list[tuple[int | None, int]] = []
    for line in table.splitlines():
        match = re.match(r"^\| (\d+) \| (.+?) \| (\d+) \|$", line)
        if match:
            description = match.group(2)
            numbers = [int(value) for value in re.findall(r"\d+", description)]
            upper = numbers[-1] if "至" in description or "不超过" in description else None
            rows.append((upper, int(match.group(3))))
    if len(rows) != 7:
        raise AssertionError(f"expected seven annual brackets, got {rows}")

    annual: list[tuple[int | None, int, int]] = []
    separate: list[tuple[int | None, int, int]] = []
    previous = 0
    annual_paid = 0
    monthly_paid = 0
    for upper, rate in rows:
        annual_quick = previous * rate // 100 - annual_paid
        monthly_quick = (previous // 12) * rate // 100 - monthly_paid
        upper_fen = None if upper is None else upper * 100
        annual.append((upper_fen, rate, annual_quick * 100))
        separate.append((upper_fen, rate, monthly_quick * 100))
        if upper is not None:
            annual_paid += (upper - previous) * rate // 100
            monthly_paid += ((upper - previous) // 12) * rate // 100
            previous = upper
    return annual, separate


ANNUAL, SEPARATE = _schedule_tables()


def tax(amount_fen: int, schedule: list[tuple[int | None, int, int]]) -> int:
    for upper, rate, quick in schedule:
        if upper is None or amount_fen <= upper:
            return amount_fen * rate // 100 - quick
    raise AssertionError("positive amount exceeds unbounded final bracket")


def combined(regular: int, deduction: int, bonus: int) -> int:
    return tax(max(0, regular + bonus - deduction), ANNUAL)


def separate(regular: int, deduction: int, bonus: int) -> int:
    return tax(max(0, regular - deduction), ANNUAL) + tax(bonus, SEPARATE)


def status_quo(regular: int, deduction: int, bonus: int) -> int:
    return min(combined(regular, deduction, bonus), separate(regular, deduction, bonus))


def path_a(regular: int, deduction: int, bonus: int) -> int:
    return combined(regular, deduction, bonus)


def path_b(regular: int, deduction: int, bonus: int) -> int:
    annual_separate = tax(max(0, regular - deduction), ANNUAL) + tax(bonus, ANNUAL)
    return min(combined(regular, deduction, bonus), annual_separate)


class BonusReformComparisonTests(unittest.TestCase):
    def test_tables_are_derived_from_corpus(self) -> None:
        self.assertEqual([row[2] for row in ANNUAL],
                         [0, 252_000, 1_692_000, 3_192_000, 5_292_000, 8_592_000, 18_192_000])
        self.assertEqual([row[2] for row in SEPARATE],
                         [0, 21_000, 141_000, 266_000, 441_000, 716_000, 1_516_000])

    def test_status_quo_witnesses(self) -> None:
        regular, deduction = 100_000_000, 6_000_000
        expected = {
            3_600_000: (79_184_000, 78_953_090),
            14_400_000: (88_673_000, 87_353_080),
            30_000_000: (99_833_000, 98_458_075),
            42_000_000: (107_458_000, 105_533_070),
            66_000_000: (122_333_000, 119_308_065),
            96_000_000: (138_808_000, 130_008_055),
        }
        for threshold, (before, after) in expected.items():
            with self.subTest(threshold=threshold):
                actual_before = regular + threshold - status_quo(regular, deduction, threshold)
                actual_after = (
                    regular + threshold + 100
                    - status_quo(regular, deduction, threshold + 100)
                )
                self.assertEqual((actual_before, actual_after), (before, after))
                self.assertLess(actual_after, actual_before)

    def test_choice_switch_at_960k(self) -> None:
        regular, deduction = 50_000_000, 6_000_000
        before = 96_000_000
        after = 96_000_100
        self.assertEqual(combined(regular, deduction, before), 44_808_000)
        self.assertEqual(separate(regular, deduction, before), 40_792_000)
        self.assertEqual(status_quo(regular, deduction, before), 40_792_000)
        self.assertEqual(combined(regular, deduction, after), 44_808_045)
        self.assertEqual(separate(regular, deduction, after), 49_592_045)
        self.assertEqual(status_quo(regular, deduction, after), 44_808_045)
        self.assertEqual(regular + before - status_quo(regular, deduction, before),
                         105_208_000)
        self.assertEqual(regular + after - status_quo(regular, deduction, after),
                         101_192_055)

    def test_no_cliff_at_300k_for_100k_income(self) -> None:
        regular, deduction = 10_000_000, 6_000_000
        before, after = 30_000_000, 30_000_100
        self.assertEqual(
            (combined(regular, deduction, before), separate(regular, deduction, before),
             status_quo(regular, deduction, before)),
            (5_308_000, 6_007_000, 5_308_000),
        )
        self.assertEqual(
            (combined(regular, deduction, after), separate(regular, deduction, after),
             status_quo(regular, deduction, after)),
            (5_308_025, 7_382_025, 5_308_025),
        )
        self.assertEqual(regular + before - status_quo(regular, deduction, before),
                         34_692_000)
        self.assertEqual(regular + after - status_quo(regular, deduction, after),
                         34_692_075)

    def test_reform_contrasts(self) -> None:
        cases = {
            (50_000_000, 6_000_000, 3_600_000): (8_016_000, 8_988_000, 8_016_000),
            (50_000_000, 6_000_000, 14_400_000): (9_327_000, 12_228_000, 9_096_000),
            (56_000_000, 6_000_000, 96_000_100): (47_508_045, 47_508_045, 34_716_045),
        }
        for inputs, expected in cases.items():
            with self.subTest(inputs=inputs):
                actual = tuple(fn(*inputs) for fn in (status_quo, path_a, path_b))
                self.assertEqual(actual, expected)

    def test_pointwise_dominance_and_fixed_income_monotonicity(self) -> None:
        regulars = [
            0, 3_000_000, 5_999_999, 6_000_000, 6_000_001, 10_000_000,
            50_000_000, 56_000_000, 100_000_000, 200_000_000,
        ]
        deductions = [0, 1_200_000, 6_000_000, 12_000_000, 20_000_000]
        bonuses = [0, 100, 1_000_000]
        for threshold in (3_600_000, 14_400_000, 30_000_000,
                          42_000_000, 66_000_000, 96_000_000):
            bonuses.extend([threshold - 100, threshold, threshold + 100, threshold + 10_000])
        bonuses.extend([150_000_000, 1_000_000_000])
        bonuses.sort()

        for regular in regulars:
            for deduction in deductions:
                previous_a = previous_b = -1
                for bonus in bonuses:
                    taxes = (status_quo(regular, deduction, bonus),
                             path_a(regular, deduction, bonus),
                             path_b(regular, deduction, bonus))
                    self.assertLessEqual(taxes[2], taxes[0])
                    self.assertLessEqual(taxes[0], taxes[1])
                    self.assertLessEqual(taxes[2], taxes[1])
                    income = regular + bonus
                    net_a = income - taxes[1]
                    net_b = income - taxes[2]
                    self.assertGreaterEqual(net_a, previous_a)
                    self.assertGreaterEqual(net_b, previous_b)
                    previous_a, previous_b = net_a, net_b


if __name__ == "__main__":
    unittest.main()
