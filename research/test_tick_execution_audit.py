"""Synthetic transaction and bar tests. No proprietary data is required."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parent), *sys.path]):
    import tick_execution_audit as audit


def window(prices, times_ms=None, delay=0):
    times_ms = times_ms or list(range(len(prices) - 1)) + [60000]
    tape = audit.Tape([m * 1_000_000 for m in times_ms], prices)
    return audit.Window(tape, 0, delay, audit.MINUTE)


class TickExecutionTests(unittest.TestCase):
    def test_long_limit_needs_penetration_but_fills_at_limit(self):
        w = window([400, 454, 455, 470])
        fill = w.tick_fill(audit.MINUTE, 1, 13, 20)
        self.assertEqual((fill.kind, fill.index, fill.exit_ticks, fill.net_usd),
                         ("target", 2, 454, 255))
        self.assertEqual(w.tick_fill(audit.MINUTE, 1, 13, 20, 0).index, 1)

    def test_short_touch_then_gap_crossing_is_a_stop_with_slippage(self):
        w = window([400, 346, 483, 480])
        self.assertEqual(w.tick_fill(audit.MINUTE, -1, 13, 20, 0).kind, "target")
        stop = w.tick_fill(audit.MINUTE, -1, 13, 20)
        self.assertEqual((stop.kind, stop.exit_ticks, stop.net_usd), ("stop", 485, -440))

    def test_equal_time_trades_use_original_order_and_bar_ties_use_stop(self):
        w = window([400, 455, 320, 400], [0, 1, 1, 60000])
        self.assertEqual(w.tick_fill(audit.MINUTE, 1, 13, 20).kind, "target")
        bar = w.bar_fill(audit.MINUTE, 1, 13, 20)
        self.assertTrue(bar.collision)
        self.assertEqual((bar.kind, bar.exit_ticks), ("stop", 320))
        reversed_ties = window([400, 320, 455, 400], [0, 1, 1, 60000])
        self.assertEqual(reversed_ties.tick_fill(audit.MINUTE, 1, 13, 20).kind, "stop")

    def test_delayed_entry_excludes_earlier_extremes_in_both_models(self):
        w = window([400, 300, 420, 475, 400], [0, 99, 101, 102, 60000], delay=100)
        self.assertEqual(w.entry, 2)
        for fill in (w.tick_fill, w.bar_fill):
            self.assertEqual(fill(audit.MINUTE, 1, 13, 20).kind, "target")

    def test_expiry_precedes_brackets_on_same_print_and_includes_costs(self):
        w = window([400, 401, 460], [0, 59999, 60000])
        for fill in (w.tick_fill, w.bar_fill):
            result = fill(audit.MINUTE, 1, 13, 20)
            self.assertEqual((result.kind, result.exit_ticks, result.net_usd), ("time", 458, 275))

    def test_covering_print_after_deadline_is_required(self):
        with self.assertRaises(ValueError):
            window([400, 401], [0, 59999])
        with self.assertRaises(ValueError):
            window([400, 401], [0, 60000], delay=500)

    def test_multiple_deadlines_do_not_leak_later_crossings(self):
        tape = audit.Tape([0, audit.MINUTE, audit.MINUTE+1, audit.MINUTE*2], [400, 401, 455, 450])
        w = audit.Window(tape, 0, 0, audit.MINUTE*2)
        for fill in (w.tick_fill, w.bar_fill):
            self.assertEqual(fill(audit.MINUTE, 1, 13, 20).kind, "time")
            self.assertEqual(fill(audit.MINUTE*2, 1, 13, 20).kind, "target")

    def test_invalid_tape_and_off_tick_price_rejected(self):
        with self.assertRaises(ValueError):
            audit.Tape([2, 1], [400, 401])
        with self.assertRaises(ValueError):
            audit.ticks("100.1")


if __name__ == "__main__":
    unittest.main()
