from __future__ import annotations

import importlib
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

def load_filter():
    for module_name in (
        "massive_nq_time_of_day_screen",
        "research.massive_nq_time_of_day_screen",
    ):
        try:
            module = importlib.import_module(module_name)
            return module.filter_by_entry_window
        except (ImportError, AttributeError):
            continue
    return None


filter_by_entry_window = load_filter()
try:
    count_joint_passes_by_period = importlib.import_module(
        "massive_nq_time_of_day_screen"
    ).count_joint_passes_by_period
except (ImportError, AttributeError):
    count_joint_passes_by_period = None
try:
    select_rth_days = importlib.import_module(
        "massive_nq_time_of_day_screen"
    ).select_rth_days
except (ImportError, AttributeError):
    select_rth_days = None

ET = ZoneInfo("America/New_York")


def timestamp(hour: int, minute: int) -> int:
    return int(datetime(2025, 1, 2, hour, minute, tzinfo=ET).timestamp())


class TimeOfDayWindowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(
            callable(filter_by_entry_window),
            "production time-window filter has not been implemented",
        )
        self.assertTrue(
            callable(count_joint_passes_by_period),
            "per-period joint-pass aggregation has not been implemented",
        )
        self.assertTrue(
            callable(select_rth_days),
            "RTH session-date selection has not been implemented",
        )

    def test_window_uses_next_bar_entry_time_and_excludes_end(self) -> None:
        signals = {
            timestamp(9, 59): "entry_at_start",
            timestamp(10, 0): "entry_inside",
            timestamp(10, 59): "entry_at_end",
        }

        filtered = filter_by_entry_window(signals, 10 * 60, 11 * 60)

        self.assertEqual(
            filtered,
            {
                timestamp(9, 59): "entry_at_start",
                timestamp(10, 0): "entry_inside",
            },
        )

    def test_window_rejects_invalid_minute_bounds(self) -> None:
        signals = {timestamp(10, 0): "signal"}

        for start, end in ((-1, 60), (60, 1441), (600, 600), (700, 600)):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    filter_by_entry_window(signals, start, end)

    def test_joint_pass_count_is_reported_for_each_period(self) -> None:
        windows = [
            {"cross_contract_2026": {"periods": [
                {"label": "NQH6_Q1_2026", "full_et_weeks_below_three_trades": 0,
                 "full": {"win_rate_pct": 93.0, "profit_factor": 2.5,
                          "trades_per_5_sessions": 3.1}},
                {"label": "NQU6_Q3_2026", "full_et_weeks_below_three_trades": 0,
                 "full": {"win_rate_pct": 95.0, "profit_factor": 1.9,
                          "trades_per_5_sessions": 3.5}},
            ]}},
            {"cross_contract_2026": {"periods": [
                {"label": "NQH6_Q1_2026", "full_et_weeks_below_three_trades": 1,
                 "full": {"win_rate_pct": 97.0, "profit_factor": 3.0,
                          "trades_per_5_sessions": 4.0}},
                {"label": "NQU6_Q3_2026", "full_et_weeks_below_three_trades": 0,
                 "full": {"win_rate_pct": 90.0, "profit_factor": 2.5,
                          "trades_per_5_sessions": 3.5}},
            ]}},
        ]

        counts = count_joint_passes_by_period(
            windows, ("NQH6_Q1_2026", "NQU6_Q3_2026")
        )

        self.assertEqual(counts, {"NQH6_Q1_2026": 1, "NQU6_Q3_2026": 0})

    def test_pre_filtered_contract_keeps_loader_calendar_sessions(self) -> None:
        days = [datetime(2026, 6, 19).date(), datetime(2026, 6, 22).date()]

        selected = select_rth_days(
            days, datetime(2026, 6, 20).date(), datetime(2026, 9, 18).date(),
            filter_local_dates=False,
        )

        self.assertEqual(selected, days)


if __name__ == "__main__":
    unittest.main()
