from __future__ import annotations

import importlib
import unittest

from nq_1m_supertrend_ride_research import Bar

try:
    breakout = importlib.import_module("massive_nq_donchian_breakout_screen")
except ImportError:
    breakout = None

donchian_levels = getattr(breakout, "donchian_levels", None) if breakout else None
breakout_direction = getattr(breakout, "breakout_direction", None) if breakout else None


class DonchianBreakoutTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(callable(donchian_levels), "prior RTH channel calculation is missing")
        self.assertTrue(callable(breakout_direction), "confirmed breakout rule is missing")

    def test_channel_uses_only_the_prior_lookback_bars(self) -> None:
        prior = [
            Bar(1_000_000 + i * 60, 100.0, 101.0 + i, 99.0 - i, 100.0)
            for i in range(20)
        ]

        levels = donchian_levels(prior, 20)

        self.assertEqual(levels, (120.0, 80.0))

    def test_breakout_requires_close_past_channel_and_aligned_context(self) -> None:
        long_bar = Bar(1_000_000, 105.0, 107.0, 104.0, 106.0)
        short_bar = Bar(1_000_060, 95.0, 96.0, 93.0, 94.0)

        long_direction = breakout_direction(long_bar, 105.0, 95.0, ((10, 1), (20, 1), (60, 1)))
        short_direction = breakout_direction(short_bar, 105.0, 95.0, ((10, -1), (20, -1), (60, -1)))
        rejected = breakout_direction(long_bar, 105.0, 95.0, ((10, 1), (20, -1), (60, 1)))

        self.assertEqual(long_direction, 1)
        self.assertEqual(short_direction, -1)
        self.assertIsNone(rejected)

    def test_incomplete_channel_has_no_levels(self) -> None:
        prior = [Bar(1_000_000, 100.0, 101.0, 99.0, 100.0)]

        self.assertIsNone(donchian_levels(prior, 20))


if __name__ == "__main__":
    unittest.main()
