"""Unit tests for SEP-7 link generation and report rendering."""

import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orbitsplit.report import plan_table  # noqa: E402
from orbitsplit.sep7 import TESTNET_PASSPHRASE, pay_link, plan_links, share_link  # noqa: E402
from orbitsplit.split import Participant, make_plan  # noqa: E402

ALICE = "GAOZVI2GZ76QSX4CWB3NL5775HT76JJ7ORRPXXMAYITE4H6OPMRLKW52"
BOB = "GB7XO7G3NMWZJOELFYIUUOVMWA2SJE7EWT3C5BXOWHGBIXF2YCRCFIZR"
CAROL = "GBW5IPFMK3L3OVEVECILOJ2SVXHADEQHFFKJFFX4V2DXFJEIXBGLYAUA"


def demo_plan():
    return make_plan(
        "100",
        [
            Participant("Alice", ALICE, 2),
            Participant("Bob", BOB, 1),
            Participant("Carol", CAROL, 1),
        ],
        mode="weighted",
    )


class TestSep7Links(unittest.TestCase):
    def test_pay_link_structure(self):
        link = pay_link(ALICE, "50", memo="OrbitSplit demo")
        self.assertTrue(link.startswith("web+stellar:pay?"))
        params = parse_qs(urlparse(link).query)
        self.assertEqual(params["destination"], [ALICE])
        self.assertEqual(params["amount"], ["50"])
        self.assertEqual(params["memo"], ["OrbitSplit demo"])
        self.assertEqual(params["memo_type"], ["text"])

    def test_memo_with_special_chars_is_encoded(self):
        link = pay_link(BOB, "25", memo="dinner & drinks #42")
        self.assertNotIn(" ", link)
        self.assertNotIn("#", link)
        params = parse_qs(urlparse(link).query)
        self.assertEqual(params["memo"], ["dinner & drinks #42"])

    def test_share_link_amount_matches_share(self):
        plan = demo_plan()
        for share in plan.shares:
            link = share_link(share, memo="OrbitSplit demo")
            params = parse_qs(urlparse(link).query)
            self.assertEqual(params["destination"], [share.participant.address])
            self.assertEqual(params["amount"], [share.amount_xlm])
            self.assertEqual(params["network_passphrase"], [TESTNET_PASSPHRASE])

    def test_plan_links_cover_every_participant(self):
        links = plan_links(demo_plan(), memo="OrbitSplit demo")
        self.assertEqual([name for name, _ in links], ["Alice", "Bob", "Carol"])
        self.assertTrue(all(link.startswith("web+stellar:pay?") for _, link in links))

    def test_no_memo_omits_memo_params(self):
        link = pay_link(ALICE, "1")
        params = parse_qs(urlparse(link).query)
        self.assertNotIn("memo", params)
        self.assertNotIn("network_passphrase", params)


class TestReportRendering(unittest.TestCase):
    def test_plan_table_lists_shares_and_total(self):
        table = plan_table(demo_plan())
        self.assertIn("Alice", table)
        self.assertIn("50", table)
        self.assertIn("**100**", table)
        self.assertIn(ALICE, table)


if __name__ == "__main__":
    unittest.main()
