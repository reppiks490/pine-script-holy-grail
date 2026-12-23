from __future__ import annotations

import importlib
import unittest

from nq_1m_supertrend_ride_research import Bar

try:
    reversal = importlib.import_module("massive_nq_failed_break_reversal_screen")
except ImportError:
    reversal = None

failed_break_direction = (
    getattr(reversal, "failed_break_direction", None) if reversal else None
)


class FailedBreakReversalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(
            callable(failed_break_direction),
            "failed-break reclaim signal logic is missing",
        )

    def test_close_back_inside_lower_channel_with_bullish_htfs_is_long(self) -> None:
        bar = Bar(1_000_000, 95.5, 97.0, 94.0, 96.0)

        direction = failed_break_direction(
            bar, 105.0, 95.0, ((10, 1), (20, 1), (60, 1))
        )

        self.assertEqual(direction, 1)

    def test_close_back_inside_upper_channel_with_bearish_htfs_is_short(self) -> None:
        bar = Bar(1_000_060, 104.5, 106.0, 103.0, 104.0)

        direction = failed_break_direction(
            bar, 105.0, 95.0, ((10, -1), (20, -1), (60, -1))
        )

        self.assertEqual(direction, -1)

    def test_reversal_requires_a_sweep_reclaim_body_and_htf_alignment(self) -> None:
        bar = Bar(1_000_120, 95.5, 97.0, 94.0, 96.0)

        no_sweep = failed_break_direction(
            Bar(1_000_180, 96.0, 97.0, 95.5, 96.5),
            105.0, 95.0, ((10, 1), (20, 1), (60, 1)),
        )
        misaligned = failed_break_direction(
            bar, 105.0, 95.0, ((10, 1), (20, -1), (60, 1))
        )
        wrong_body = failed_break_direction(
            Bar(1_000_240, 96.5, 97.0, 94.0, 96.0),
            105.0, 95.0, ((10, 1), (20, 1), (60, 1)),
        )

        self.assertIsNone(no_sweep)
        self.assertIsNone(misaligned)
        self.assertIsNone(wrong_body)


if __name__ == "__main__":
    unittest.main()
