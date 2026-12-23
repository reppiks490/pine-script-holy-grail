from __future__ import annotations

import importlib
import unittest

from nq_1m_supertrend_ride_research import Bar

try:
    breakout = importlib.import_module("massive_nq_prior_session_breakout_screen")
except ImportError:
    breakout = None

breakout_direction = getattr(breakout, "breakout_direction", None) if breakout else None


class PriorSessionBreakoutTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(callable(breakout_direction), "prior-session breakout rule is missing")

    def test_close_beyond_prior_session_extreme_with_aligned_htfs(self) -> None:
        long_bar = Bar(1_000_000, 105.0, 108.0, 104.0, 107.0)
        short_bar = Bar(1_000_060, 95.0, 96.0, 92.0, 93.0)

        long = breakout_direction(long_bar, 105.0, 95.0, ((10, 1), (20, 1), (60, 1)))
        short = breakout_direction(short_bar, 105.0, 95.0, ((10, -1), (20, -1), (60, -1)))

        self.assertEqual(long, 1)
        self.assertEqual(short, -1)

    def test_equal_close_or_misaligned_context_is_not_a_breakout(self) -> None:
        equal_bar = Bar(1_000_120, 104.0, 106.0, 103.0, 105.0)
        beyond_bar = Bar(1_000_180, 105.0, 108.0, 104.0, 107.0)

        equal = breakout_direction(equal_bar, 105.0, 95.0, ((10, 1), (20, 1), (60, 1)))
        misaligned = breakout_direction(beyond_bar, 105.0, 95.0, ((10, 1), (20, -1), (60, 1)))

        self.assertIsNone(equal)
        self.assertIsNone(misaligned)


if __name__ == "__main__":
    unittest.main()
