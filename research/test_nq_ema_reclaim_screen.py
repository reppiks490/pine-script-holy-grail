from __future__ import annotations

import importlib
import unittest

from nq_1m_supertrend_ride_research import Bar

try:
    ema_screen = importlib.import_module("massive_nq_ema_reclaim_screen")
except ImportError:
    ema_screen = None

if ema_screen is None:
    ema_by_timestamp = None
    pullback_reclaim_direction = None
    swing_stop_line = None
else:
    ema_by_timestamp = getattr(ema_screen, "ema_by_timestamp", None)
    pullback_reclaim_direction = getattr(
        ema_screen, "pullback_reclaim_direction", None
    )
    swing_stop_line = getattr(ema_screen, "swing_stop_line", None)


class EmaReclaimTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(callable(ema_by_timestamp), "EMA calculation is missing")
        self.assertTrue(
            callable(pullback_reclaim_direction),
            "causal EMA reclaim signal logic is missing",
        )
        self.assertTrue(callable(swing_stop_line), "pullback swing stop is missing")

    def test_ema_at_a_bar_is_independent_of_future_prices(self) -> None:
        bars = [
            Bar(1_000_000 + i * 60, close, close + 0.25, close - 0.25, close)
            for i, close in enumerate((100.0, 101.0, 99.0, 102.0, 103.0))
        ]
        later = Bar(1_000_000 + 5 * 60, 103.0, 140.0, 103.0, 140.0)

        prefix = ema_by_timestamp(bars, 3)
        extended = ema_by_timestamp([*bars, later], 3)

        self.assertEqual(prefix[bars[-1].ts], extended[bars[-1].ts])

    def test_reclaim_requires_confirmed_cross_and_aligned_context(self) -> None:
        previous = Bar(1_000_000, 100.0, 101.0, 99.0, 99.5)
        current = Bar(1_000_060, 99.5, 102.0, 99.0, 101.0)

        direction = pullback_reclaim_direction(
            previous, current, 100.0, 100.25,
            ((10, 1), (20, 1), (60, 1)), (10, 20, 60),
        )

        self.assertEqual(direction, 1)

    def test_reclaim_rejects_misaligned_context_and_nonpositive_ema_length(self) -> None:
        previous = Bar(1_000_000, 100.0, 101.0, 99.0, 99.5)
        current = Bar(1_000_060, 99.5, 102.0, 99.0, 101.0)

        self.assertIsNone(pullback_reclaim_direction(
            previous, current, 100.0, 100.25,
            ((10, 1), (20, -1), (60, 1)), (10, 20, 60),
        ))
        with self.assertRaises(ValueError):
            ema_by_timestamp([previous], 0)

    def test_pullback_swing_stop_uses_recent_extreme(self) -> None:
        bars = [
            Bar(1_000_000 + i * 60, 10.0, high, low, 10.0)
            for i, (high, low) in enumerate(
                ((12.0, 9.0), (13.0, 8.0), (11.0, 9.0), (15.0, 7.0), (14.0, 8.0))
            )
        ]

        self.assertEqual(swing_stop_line(bars, 4, 1, 5), 7.0)
        self.assertEqual(swing_stop_line(bars, 4, -1, 5), 15.0)


if __name__ == "__main__":
    unittest.main()
