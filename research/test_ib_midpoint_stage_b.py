"""Stage B reporting checks run without private data or TradingView."""
from datetime import date, datetime, time, timedelta
import hashlib
from importlib import import_module
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile


with patch.object(sys, "path", [str(Path(__file__).resolve().parent), *sys.path]):
    ib = import_module("ib_midpoint_stage_b_replay_2026-12-22")


def session(day, minutes=390):
    start = int(datetime.combine(day, time(9, 30), ib.rr.ET).timestamp())
    return [ib.rr.Bar(start + i * 60, 1, 1, 1, 1) for i in range(minutes)]


def trade(net):
    return {"date_et": "2026-09-14", "net_usd": net, "scratch": net == 0,
            "exit_reason": "target" if net > 0 else "stop",
            "ambiguous_stop_target_same_1m_bar": False}


class StageBTests(unittest.TestCase):
    def test_published_ledgers_still_match_the_original_exploratory_replay(self):
        result = json.loads(ib.OUTPUT.read_text(encoding="utf-8"))
        ledgers = {variant: {ticks: run["trade_ledger"] for ticks, run in runs.items()}
                   for variant, runs in result["variants"].items()}
        payload = json.dumps(ledgers, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(payload).hexdigest(),
                         "4d505e28e04c8838bdae0c2b6c36fa8ae72852ceee72916163b2673c52a0f368")
        self.assertEqual(result["exploratory_candidate_gates"], ib.candidate_gates(result["variants"]))

    def test_shortened_session_counts_for_coverage_only_and_zero_weeks_count(self):
        start = date(2026, 9, 7)
        days = [start + timedelta(days=i) for i in (0, 1, 2, 3, 4, 7, 8, 9, 10, 11, 14)]
        raw = [bar for d in days for bar in session(d, 210 if d == start else 390)]
        by_day, eligible = ib.complete_rth_days(raw)
        self.assertNotIn(start, eligible)
        weeks = ib.week_coverage(by_day, eligible)
        self.assertEqual(weeks["2026-W37"]["coverage"], "complete_with_shortened_session")
        self.assertEqual(weeks["2026-W37"]["complete_rth_sessions_observed"], 4)
        self.assertEqual(weeks["2026-W39"]["coverage"], "partial")
        metrics = ib.metrics([trade(1)] * 3, weeks, 2)
        self.assertEqual(metrics["weeks"]["2026-W37"]["trades"], 0)
        self.assertEqual(metrics["complete_weeks"], 2)
        self.assertEqual(metrics["complete_weeks_with_at_least_3_trades"], 1)
        self.assertFalse(metrics["complete_weekly_minimum_3"])
        # A short day must contain the exact expected minutes, even at the correct count.
        by_day[start][2] = by_day[start][1]
        self.assertEqual(ib.week_coverage(by_day, eligible)["2026-W37"]["coverage"], "partial")

    def test_no_complete_week_cannot_pass_and_missing_weeks_remain_visible(self):
        first, last = date(2026, 8, 31), date(2026, 9, 14)
        coverage = ib.week_coverage({first: session(first), last: session(last)}, [first, last])
        self.assertEqual(coverage["2026-W37"]["covered_sessions"], 0)
        self.assertFalse(ib.metrics([trade(1)] * 3, coverage, 2)["complete_weekly_minimum_3"])

    def test_gates_use_candidate_cost_cases_and_unrounded_values(self):
        days = [date(2026, 9, d) for d in range(14, 19)]
        coverage = ib.week_coverage({d: session(d) for d in days}, days)

        def gates(base, stress):
            return ib.candidate_gates({ib.CANDIDATE: {
                "2": {"metrics": ib.metrics(base, coverage, 2)},
                "4": {"metrics": ib.metrics(stress, coverage, 4)},
            }})

        good = [trade(1)] * 154 + [trade(-1)] * 6
        self.assertTrue(all(g["passed"] for g in gates(good, good).values()))
        # 120/124 has a lower bound of 91.99885%, displayed as 92.00%.
        near = [trade(1)] * 120 + [trade(-1)] * 4
        checks = gates(near, [trade(1)])
        self.assertFalse(checks["two_sided_95_wilson_lower_bound_at_least_92_percent"]["passed"])
        self.assertFalse(checks["at_least_160_replay_trades"]["passed"])
        self.assertTrue(checks["net_profit_factor_at_least_2_1"]["passed"])
        self.assertFalse(checks["positive_expectancy_and_pf_at_least_1_5_at_four_ticks"]["passed"])
        # Both PF values round up to the cutoffs at four decimals.
        checks = gates([trade(2099.99), trade(-1000)], [trade(1499.99), trade(-1000)])
        self.assertFalse(checks["net_profit_factor_at_least_2_1"]["passed"])
        self.assertFalse(checks["positive_expectancy_and_pf_at_least_1_5_at_four_ticks"]["passed"])
        self.assertFalse(any(g["passed"] for g in gates([], []).values()))

    def test_source_must_match_the_named_archive_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bars.csv"
            path.write_bytes(b"time,open,high,low,close\n0,1,1,1,1\n")
            archive = Path(tmp) / "source.zip"
            with ZipFile(archive, "w") as z:
                z.write(path, ib.HA20_MEMBER)
                z.writestr(ib.RAW_MEMBER, b"different")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            with ZipFile(archive) as z:
                _, info = ib.load_verified_source(path, z, digest, ib.HA20_MEMBER)
                self.assertEqual(info["archive_member"], "Csv files for different chart types/CME_MINI_DL_NQ1!, 9.csv")
                self.assertEqual(info["archive_sha256"], digest)
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    ib.load_verified_source(path, z, digest, ib.RAW_MEMBER)


if __name__ == "__main__":
    unittest.main()
