from __future__ import annotations

import unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo

import massive_nq_time_of_day_screen as time_screen
from nq_1m_supertrend_ride_research import Bar


ET = ZoneInfo("America/New_York")


class TimeScreenRiskOverrideTests(unittest.TestCase):
    def test_week_summary_excludes_incomplete_disjoint_coverage_weeks(self) -> None:
        complete_rth_weeks = getattr(time_screen, "complete_rth_weeks", None)
        self.assertTrue(
            callable(complete_rth_weeks),
            "incomplete disjoint-window weeks are not filtered",
        )
        weeks = [
            {"iso_week": "W01", "observed_rth_sessions": 0},
            {"iso_week": "W02", "observed_rth_sessions": 2},
            {"iso_week": "W03", "observed_rth_sessions": 3},
            {"iso_week": "W04", "observed_rth_sessions": 5},
        ]

        self.assertEqual(
            complete_rth_weeks(weeks),
            [weeks[2], weeks[3]],
        )

    def test_summary_records_requested_initial_risk_cap(self) -> None:
        first = int(datetime(2025, 1, 2, 9, 30, tzinfo=ET).timestamp())
        second = int(datetime(2025, 1, 3, 9, 30, tzinfo=ET).timestamp())
        contract = {
            "label": "synthetic",
            "contract": "NQ",
            "raw": [
                Bar(first, 100.0, 101.0, 99.0, 100.0),
                Bar(second, 100.0, 101.0, 99.0, 100.0),
            ],
            "signals": {},
            "context": {first: (None, None), second: (None, None)},
            "days": [date(2025, 1, 2), date(2025, 1, 3)],
            "source": {},
            "boundary_signals_excluded": 0,
        }

        try:
            summary = time_screen.summarize_window(
                [contract], time_screen.RTH_START_MINUTE, time_screen.RTH_END_MINUTE,
                risk_cap_points=25.0,
            )
        except TypeError:
            self.fail("time-window replay does not accept a risk-cap override")

        self.assertEqual(summary["execution_profile"]["risk_cap_points"], 25.0)


if __name__ == "__main__":
    unittest.main()
