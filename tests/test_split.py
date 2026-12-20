"""Unit tests for the OrbitSplit split algorithm and amount conversion."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orbitsplit.split import (  # noqa: E402
    Participant,
    is_valid_stellar_address,
    make_plan,
    split_equal,
    split_weighted,
    stroops_to_xlm,
    xlm_to_stroops,
)

ALICE = "GAOZVI2GZ76QSX4CWB3NL5775HT76JJ7ORRPXXMAYITE4H6OPMRLKW52"
BOB = "GB7XO7G3NMWZJOELFYIUUOVMWA2SJE7EWT3C5BXOWHGBIXF2YCRCFIZR"
CAROL = "GBW5IPFMK3L3OVEVECILOJ2SVXHADEQHFFKJFFX4V2DXFJEIXBGLYAUA"
DAVE = "GDP3K543WF4Q4B6V2OBM3SJK6WHYR4FSYU2B7WBYQWK3VM4MAYSNFXMC"


def people(weights=(1, 1, 1)):
    addrs = [ALICE, BOB, CAROL, DAVE]
    names = ["Alice", "Bob", "Carol", "Dave"]
    return [Participant(n, a, w) for n, a, w in zip(names, addrs, weights)]


class TestAmountConversion(unittest.TestCase):
    def test_xlm_to_stroops(self):
        self.assertEqual(xlm_to_stroops("1"), 10_000_000)
        self.assertEqual(xlm_to_stroops("12.5"), 125_000_000)
        self.assertEqual(xlm_to_stroops("0.0000001"), 1)
        self.assertEqual(xlm_to_stroops("100"), 1_000_000_000)

    def test_stroops_to_xlm(self):
        self.assertEqual(stroops_to_xlm(10_000_000), "1")
        self.assertEqual(stroops_to_xlm(125_000_000), "12.5")
        self.assertEqual(stroops_to_xlm(1), "0.0000001")
        self.assertEqual(stroops_to_xlm(0), "0")

    def test_roundtrip(self):
        for text in ["0.1", "33.3333333", "9999.9999999", "7"]:
            self.assertEqual(stroops_to_xlm(xlm_to_stroops(text)), text)

    def test_rejects_bad_amounts(self):
        for bad in ["", "-5", "abc", "1.12345678", "1,000"]:
            with self.assertRaises(ValueError, msg=bad):
                xlm_to_stroops(bad)
        with self.assertRaises(ValueError):
            stroops_to_xlm(-1)


class TestAddressValidation(unittest.TestCase):
    def test_valid_addresses(self):
        for addr in [ALICE, BOB, CAROL, DAVE]:
            self.assertTrue(is_valid_stellar_address(addr), addr)

    def test_invalid_addresses(self):
        for bad in ["", "G123", "not-an-address", ALICE.lower(), ALICE[:-1] + "A", None, 42]:
            self.assertFalse(is_valid_stellar_address(bad), repr(bad))

    def test_participant_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            Participant("X", "G123")
        with self.assertRaises(ValueError):
            Participant("", ALICE)
        with self.assertRaises(ValueError):
            Participant("X", ALICE, weight=0)
        with self.assertRaises(ValueError):
            Participant("X", ALICE, weight=-2)


class TestEqualSplit(unittest.TestCase):
    def test_exact_division(self):
        plan = split_equal(xlm_to_stroops("90"), people())
        self.assertEqual([s.amount_xlm for s in plan.shares], ["30", "30", "30"])
        self.assertTrue(plan.check_sum())

    def test_remainder_goes_to_earliest_participants(self):
        # 100 stroops / 3 = 33.33... -> 34, 33, 33 (deterministic order)
        plan = split_equal(100, people())
        self.assertEqual([s.stroops for s in plan.shares], [34, 33, 33])
        self.assertTrue(plan.check_sum())

    def test_single_participant_gets_everything(self):
        plan = split_equal(12345, people()[:1])
        self.assertEqual(plan.shares[0].stroops, 12345)

    def test_sum_always_equals_total(self):
        for total in [1, 2, 3, 7, 100, 999_999, 10_000_001]:
            for n in [1, 2, 3, 4]:
                plan = split_equal(total, people((1, 1, 1, 1))[:n])
                self.assertTrue(plan.check_sum(), (total, n))
                amounts = [s.stroops for s in plan.shares]
                self.assertLessEqual(max(amounts) - min(amounts), 1)


class TestWeightedSplit(unittest.TestCase):
    def test_demo_ratio_2_1_1(self):
        plan = split_weighted(xlm_to_stroops("100"), people((2, 1, 1)))
        self.assertEqual([s.amount_xlm for s in plan.shares], ["50", "25", "25"])
        self.assertTrue(plan.check_sum())

    def test_largest_remainder_rounding(self):
        # weights 1:1:1 over 10 stroops -> 4,3,3; weights 3:1 over 10 -> 8,2
        plan = split_weighted(10, people((3, 1)))
        self.assertEqual([s.stroops for s in plan.shares], [8, 2])
        # weights 1:2 over 10 stroops: exact 3.33/6.67 -> floors 3/6,
        # leftover 1 goes to the larger remainder (Bob, 0.67) -> 3,7
        plan = split_weighted(10, people((1, 2)))
        self.assertEqual([s.stroops for s in plan.shares], [3, 7])
        self.assertTrue(plan.check_sum())

    def test_proportionality_within_one_stroop(self):
        total = 1_000_003
        weights = (5, 3, 2)
        plan = split_weighted(total, people(weights))
        for share, w in zip(plan.shares, weights):
            exact = total * w / sum(weights)
            self.assertLess(abs(share.stroops - exact), 1.0)

    def test_sum_always_equals_total(self):
        for total in [1, 5, 101, 777_777]:
            plan = split_weighted(total, people((7, 11, 13)))
            self.assertTrue(plan.check_sum(), total)


class TestPlanValidation(unittest.TestCase):
    def test_rejects_non_positive_total(self):
        with self.assertRaises(ValueError):
            split_equal(0, people())
        with self.assertRaises(ValueError):
            split_weighted(-10, people())

    def test_rejects_empty_participants(self):
        with self.assertRaises(ValueError):
            split_equal(100, [])

    def test_rejects_duplicate_addresses(self):
        dup = [Participant("A", ALICE), Participant("B", ALICE)]
        with self.assertRaises(ValueError):
            split_equal(100, dup)

    def test_make_plan_modes(self):
        plan = make_plan("100", people((2, 1, 1)), mode="weighted")
        self.assertEqual(plan.mode, "weighted")
        plan = make_plan("100", people((2, 1, 1)), mode="equal")
        self.assertEqual(plan.mode, "equal")
        self.assertTrue(plan.check_sum())
        with self.assertRaises(ValueError):
            make_plan("100", people(), mode="random")


if __name__ == "__main__":
    unittest.main()
