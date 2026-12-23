import unittest
import re
from datetime import date, datetime, time
from pathlib import Path

import massive_nq_front_month_1m_stress as stress
import massive_nq_2025_lead_transfer as transfer
import nq_1m_supertrend_ride_research as rr


SOURCE = Path(__file__).resolve().parents[1] / "pine/icarus_nq_1m_supertrend_screened_lead.pine"


class ScreenedLeadStaticTests(unittest.TestCase):
    def test_screened_parameters_are_present(self):
        pine = SOURCE.read_text()
        self.assertIn('input.int(14, "Supertrend ATR length"', pine)
        self.assertIn('input.float(3.0, "Supertrend factor"', pine)
        self.assertIn('input.float(13.0, "Fixed target', pine)
        self.assertIn('input.float(100.0, "Maximum initial risk (points)"', pine)
        self.assertIn('input.int(480, "Minimum spacing between entries (minutes)"', pine)
        self.assertIn('input.string("10m+20m HA+60m Standard"', pine)

    def test_first_rth_open_signal_is_skipped_for_chart_session_parity(self):
        pine = SOURCE.read_text()
        self.assertIn("time_close > rthOpenTs", pine)
        self.assertNotIn("time_close >= rthOpenTs", pine)

    def test_script_is_marked_as_unqualified_research(self):
        pine = SOURCE.read_text().lower()
        self.assertIn("not forward-qualified", pine)
        self.assertIn("screened lead", pine)

    def test_observed_2025_and_2026_early_closes_match_replay_calendar(self):
        expected = {
            date(2025, 1, 20): time(13, 0),
            date(2025, 2, 17): time(13, 0),
            date(2025, 5, 26): time(13, 0),
            date(2025, 6, 19): time(13, 0),
            date(2025, 7, 3): time(13, 15),
            date(2025, 7, 4): time(13, 0),
            date(2025, 9, 1): time(13, 0),
            date(2025, 11, 27): time(13, 0),
            date(2025, 11, 28): time(13, 15),
            date(2025, 12, 24): time(13, 15),
            date(2026, 1, 19): time(13, 0),
            date(2026, 2, 16): time(13, 0),
            date(2026, 5, 25): time(13, 0),
            date(2026, 7, 3): time(13, 0),
            date(2026, 9, 7): time(13, 0),
            date(2026, 11, 26): time(13, 0),
            date(2026, 11, 27): time(13, 15),
        }
        pine = SOURCE.read_text()
        match = re.search(r'input\.string\("([^\"]*)", "Early closes', pine)
        self.assertIsNotNone(match)
        pine_dates = set(match.group(1).split(";"))
        expected_strings = {
            f"{day.isoformat()}@{close.strftime('%H:%M')}"
            for day, close in expected.items()
        }
        self.assertTrue(expected_strings.issubset(pine_dates))
        self.assertNotIn("2026-11-11@15:00", pine_dates)
        self.assertNotIn(date(2026, 11, 11), stress.EARLY_CLOSES_ET)
        for day, close in expected.items():
            self.assertEqual(stress.EARLY_CLOSES_ET.get(day), close, day.isoformat())

    def test_goal_gate_requires_accuracy_pf_pace_and_no_short_full_week(self):
        metrics = {
            "win_rate_pct": 92.0,
            "profit_factor": 2.1,
            "trades_per_5_sessions": 3.0,
        }
        self.assertTrue(transfer.passes_goal(metrics, weeks_below_three=0))
        self.assertFalse(transfer.passes_goal(metrics, weeks_below_three=1))
        self.assertFalse(transfer.passes_goal({**metrics, "win_rate_pct": 91.99}))
        self.assertFalse(transfer.passes_goal({**metrics, "profit_factor": 2.099}))
        self.assertFalse(transfer.passes_goal({**metrics, "trades_per_5_sessions": 2.99}))

    def test_overnight_drift_ends_at_0829_et(self):
        def ts(day, hour, minute):
            return int(datetime(2025, 1, day, hour, minute, tzinfo=rr.ET).timestamp())

        bars = [
            rr.Bar(ts(2, 18, 0), 100.0, 105.0, 99.0, 104.0),
            rr.Bar(ts(3, 8, 29), 104.0, 110.0, 103.0, 108.0),
            rr.Bar(ts(3, 8, 30), 108.0, 120.0, 108.0, 119.0),
        ]
        self.assertEqual(transfer.overnight_drift_by_rth_day(bars), {date(2025, 1, 3): 8.0})


if __name__ == "__main__":
    unittest.main()
