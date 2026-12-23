from __future__ import annotations

import importlib
import unittest
from datetime import date

from nq_1m_supertrend_ride_research import Bar

try:
    prior_session = importlib.import_module("massive_nq_prior_session_reclaim_screen")
except ImportError:
    prior_session = None

previous_session_levels = (
    getattr(prior_session, "previous_session_levels", None)
    if prior_session else None
)
reclaim_direction = (
    getattr(prior_session, "reclaim_direction", None)
    if prior_session else None
)


class PriorSessionReclaimTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(callable(previous_session_levels), "prior RTH levels are missing")
        self.assertTrue(callable(reclaim_direction), "prior-session reclaim rule is missing")

    def test_level_for_today_uses_only_the_previous_session(self) -> None:
        first = date(2025, 1, 2)
        second = date(2025, 1, 3)
        rth_by_day = {
            first: [Bar(1_000_000, 100.0, 105.0, 95.0, 101.0)],
            second: [Bar(1_086_400, 101.0, 130.0, 80.0, 110.0)],
        }

        levels = previous_session_levels(rth_by_day)

        self.assertEqual(levels[second], (105.0, 95.0))

    def test_prior_high_and_low_reclaims_require_aligned_htfs(self) -> None:
        long_bar = Bar(1_000_000, 104.0, 107.0, 103.0, 106.0)
        short_bar = Bar(1_000_060, 96.0, 97.0, 93.0, 94.0)

        long = reclaim_direction(long_bar, 105.0, 95.0, ((10, 1), (20, 1), (60, 1)))
        short = reclaim_direction(short_bar, 105.0, 95.0, ((10, -1), (20, -1), (60, -1)))
        rejected = reclaim_direction(long_bar, 105.0, 95.0, ((10, 1), (20, -1), (60, 1)))

        self.assertEqual(long, 1)
        self.assertEqual(short, -1)
        self.assertIsNone(rejected)

    def test_level_reclaim_requires_wick_sweep_and_close_back_across(self) -> None:
        no_sweep = Bar(1_000_120, 104.0, 107.0, 105.0, 106.0)
        no_reclaim = Bar(1_000_180, 104.0, 105.0, 102.0, 104.0)

        self.assertIsNone(reclaim_direction(no_sweep, 105.0, 95.0, ((10, 1), (20, 1), (60, 1))))
        self.assertIsNone(reclaim_direction(no_reclaim, 105.0, 95.0, ((10, 1), (20, 1), (60, 1))))


if __name__ == "__main__":
    unittest.main()
