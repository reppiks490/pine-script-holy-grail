"""Regression tests for the source-aligned Pine order model.

The legacy ``simulate()`` remains a screening model. These probes exercise a
separate implementation intended to mirror the current Pine source's order
timing under explicit conservative Python OHLC assumptions.
"""
from __future__ import annotations

import unittest
from datetime import date, datetime
import importlib.util
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

RR_PATH = Path(__file__).resolve().parent / "nq_1m_supertrend_ride_research.py"
RR_SPEC = importlib.util.spec_from_file_location("repo_pine_order_model_research", RR_PATH)
rr = importlib.util.module_from_spec(RR_SPEC)
sys.modules[RR_SPEC.name] = rr
RR_SPEC.loader.exec_module(rr)


ET = ZoneInfo("America/New_York")
DAY = (2026, 9, 21)


def minute(hour: int, minute: int) -> int:
    return int(datetime(*DAY, hour, minute, tzinfo=ET).timestamp())


def minute_on(day: date, hour: int, minute: int) -> int:
    return int(datetime(day.year, day.month, day.day, hour, minute, tzinfo=ET).timestamp())


def bar(ts: int, o: float, h: float, l: float, c: float) -> rr.Bar:
    return rr.Bar(ts, o, h, l, c)


def run(bars: list[rr.Bar], signals: dict[int, rr.Signal], **options) -> list[rr.Trade]:
    model = getattr(rr, "simulate_pine_order_model", None)
    if model is None:
        raise AssertionError("source-aligned Pine order model is not implemented")
    gates = options.pop("gates", ())
    cooldown_minutes = options.pop("cooldown_minutes", 0)
    return model(
        bars,
        signals,
        {},  # no trailing updates in these isolated order probes
        target_pts=20.0,
        max_risk_pts=80.0,
        gates=gates,
        slippage_ticks=2,
        point_value=20.0,
        commission_per_side=2.5,
        cooldown_minutes=cooldown_minutes,
        **options,
    )


class PinePythonOrderModelTests(unittest.TestCase):
    def test_missing_minute_keeps_pending_market_entry_for_next_available_open(self):
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        t0933 = minute(9, 33)  # the 09:32 bar is absent
        bars = [
            bar(t0930, 100, 101, 99, 100),
            bar(t0931, 100, 101, 99, 100),
            bar(t0933, 105, 126, 104, 125),
        ]
        # The 09:31 bar's confirmed flip submits a market order for the next
        # available open. Pine can fill it at 09:33; the legacy simulator
        # searched only for a signal exactly one minute before an open.
        signals = {t0931: rr.Signal(t0931, 1, 95.0, ())}

        trades = run(bars, signals)

        self.assertEqual(
            len(trades), 1,
            "expected the queued Pine entry to fill at the next available 09:33 open",
        )
        self.assertEqual(trades[0].entry_ts, t0933)

    def test_final_rth_minute_is_blocked_by_pines_one_minute_close_buffer(self):
        t1558 = minute(15, 58)
        t1559 = minute(15, 59)
        bars = [
            bar(t1558, 100, 101, 99, 100),
            bar(t1559, 100, 101, 99, 100),
        ]
        # At 15:58 close, the next open is 15:59, exactly one minute before
        # the 16:00 close. Pine blocks it; the legacy simulator entered it.
        signals = {t1558: rr.Signal(t1558, 1, 90.0, ())}

        trades = run(bars, signals)

        self.assertEqual(
            trades, [],
            "expected Pine's final-minute entry buffer to reject this order",
        )

    def test_first_entry_bar_uses_signal_relative_stop_after_opening_gap(self):
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        t0932 = minute(9, 32)
        bars = [
            bar(t0930, 100, 101, 99, 100),
            # Gap from the 100 close to a 120 open. Pine's pre-attached
            # relative stop is ~10.5 points from fill and is touched at 108.
            # The simulator recalculates from the actual fill and ST line 90,
            # leaving the first-bar stop at 90, so it does not stop here.
            bar(t0931, 120, 122, 108, 121),
            bar(t0932, 121, 122, 120, 121),
        ]
        signals = {t0930: rr.Signal(t0930, 1, 90.0, ())}

        trades = run(bars, signals)

        self.assertEqual(len(trades), 1)
        self.assertEqual(
            trades[0].exit_reason, "stop",
            "expected Pine's signal-close-relative entry-bar stop to be hit after the gap",
        )

    def test_bracket_exit_bar_suppresses_flat_reentry_on_its_flip(self):
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        t0932 = minute(9, 32)
        t0933 = minute(9, 33)
        bars = [
            bar(t0930, 100, 101, 99, 100),
            bar(t0931, 100, 101, 99, 100),
            # The long stop is crossed on this bar, which also closes with an
            # opposite flip. Pine observes the close and blocks a fresh flat
            # entry on this bar; the simulator reuses the flip at 09:33.
            bar(t0932, 100, 101, 80, 89),
            bar(t0933, 89, 90, 88, 89),
        ]
        signals = {
            t0930: rr.Signal(t0930, 1, 90.0, ()),
            t0932: rr.Signal(t0932, -1, 110.0, ()),
        }

        trades = run(bars, signals)

        self.assertEqual(trades[0].exit_reason, "stop")
        self.assertEqual([trade.direction for trade in trades], [1])
        self.assertEqual(
            len(trades), 1,
            "expected the same-bar bracket exit to suppress a fresh entry from that flip",
        )

    def test_same_bar_stop_and_target_collision_is_resolved_stop_first(self):
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        t0932 = minute(9, 32)
        bars = [
            bar(t0930, 100, 101, 99, 100),
            bar(t0931, 100, 101, 99, 100),
            # Both the signal-relative stop (90) and the 20-point target
            # (120.5 after the declared entry slip) are crossed intrabar.
            bar(t0932, 100, 121, 89, 100),
        ]
        signals = {t0930: rr.Signal(t0930, 1, 90.0, ())}

        trades = run(bars, signals)

        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].exit_reason, "stop")

    def test_preopen_signal_is_ignored_on_rth_chart_but_filled_on_extended_chart(self):
        t0929 = minute(9, 29)
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        bars = [
            bar(t0929, 99, 100, 98, 100),
            bar(t0930, 100, 121, 99, 120),
            bar(t0931, 100, 101, 99, 100),
        ]
        signals = {t0929: rr.Signal(t0929, 1, 90.0, ())}

        rth_chart = run(bars, signals)
        extended_chart = run(bars, signals, chart_session="extended")

        self.assertEqual(rth_chart, [])
        self.assertEqual(len(extended_chart), 1)
        self.assertEqual(extended_chart[0].entry_ts, t0930)

    def test_preopen_order_survives_a_missing_0930_rth_bar(self):
        t0929 = minute(9, 29)
        t0931 = minute(9, 31)
        bars = [
            bar(t0929, 99, 100, 98, 100),
            bar(t0931, 100, 121, 99, 120),
        ]
        signals = {t0929: rr.Signal(t0929, 1, 90.0, ())}

        trades = run(bars, signals, chart_session="extended")

        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].entry_ts, t0931)
        self.assertEqual(trades[0].exit_reason, "target")

    def test_early_close_override_applies_close_buffer_to_signal(self):
        t1258 = minute(12, 58)
        t1259 = minute(12, 59)
        bars = [
            bar(t1258, 100, 101, 99, 100),
            bar(t1259, 100, 101, 99, 100),
        ]
        signals = {t1258: rr.Signal(t1258, 1, 90.0, ())}

        trades = run(
            bars,
            signals,
            session_close_overrides={date(*DAY): 13 * 60},
        )

        self.assertEqual(trades, [])

    def test_early_close_override_flattens_on_the_configured_eod_bar(self):
        t1257 = minute(12, 57)
        t1258 = minute(12, 58)
        t1259 = minute(12, 59)
        t1300 = minute(13, 0)
        bars = [
            bar(t1257, 100, 101, 99, 100),
            bar(t1258, 100, 101, 99, 100),
            bar(t1259, 100, 101, 99, 100),
        ]
        signals = {t1257: rr.Signal(t1257, 1, 90.0, ())}

        trades = run(
            bars,
            signals,
            session_close_overrides={date(*DAY): 13 * 60},
        )

        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].entry_ts, t1258)
        self.assertEqual(trades[0].exit_reason, "session_close")
        self.assertEqual(trades[0].exit_ts, t1300)

    def test_opposite_flip_reverses_at_next_available_open_when_gate_passes(self):
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        t0932 = minute(9, 32)
        t0933 = minute(9, 33)
        t0934 = minute(9, 34)
        bars = [
            bar(t0930, 100, 101, 99, 100),
            bar(t0931, 100, 101, 99, 100),
            bar(t0932, 100, 101, 99, 100),
            bar(t0933, 100, 101, 99, 100),
            bar(t0934, 80, 81, 79, 80),
        ]
        signals = {
            t0930: rr.Signal(t0930, 1, 90.0, ((20, 1),)),
            t0932: rr.Signal(t0932, -1, 110.0, ((20, -1),)),
        }

        trades = run(bars, signals, gates=(20,))

        self.assertEqual([trade.direction for trade in trades], [1, -1])
        self.assertEqual(trades[0].exit_reason, "supertrend_flip")
        self.assertEqual(trades[0].exit_ts, t0933)
        self.assertEqual(trades[1].entry_ts, t0933)

    def test_cooldown_is_measured_from_signal_close_when_fill_was_delayed(self):
        t0930 = minute(9, 30)
        t0933 = minute(9, 33)  # entry fills two minutes after the signal close
        t1031 = minute(10, 31)
        t1032 = minute(10, 32)
        bars = [
            bar(t0930, 100, 101, 99, 100),
            bar(t0933, 100, 101, 99, 100),
            bar(t1031, 100, 101, 99, 100),
            bar(t1032, 100, 101, 79, 80),
        ]
        signals = {
            t0930: rr.Signal(t0930, 1, 90.0, ()),
            t1031: rr.Signal(t1031, -1, 110.0, ()),
        }

        trades = run(bars, signals, cooldown_minutes=60)

        self.assertEqual([trade.direction for trade in trades], [1, -1])
        self.assertEqual(trades[0].exit_reason, "supertrend_flip")
        self.assertEqual(trades[0].exit_ts, t1032)
        self.assertEqual(trades[1].entry_ts, t1032)

    def test_blocked_opposite_flip_closes_without_reversing(self):
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        t0932 = minute(9, 32)
        t0933 = minute(9, 33)
        bars = [
            bar(t0930, 100, 101, 99, 100),
            bar(t0931, 100, 101, 99, 100),
            bar(t0932, 100, 101, 99, 100),
            bar(t0933, 100, 101, 99, 100),
        ]
        signals = {
            t0930: rr.Signal(t0930, 1, 90.0, ((20, 1),)),
            t0932: rr.Signal(t0932, -1, 110.0, ((20, 1),)),
        }

        trades = run(bars, signals, gates=(20,))

        self.assertEqual([trade.direction for trade in trades], [1])
        self.assertEqual(trades[0].exit_reason, "supertrend_flip")
        self.assertEqual(trades[0].exit_ts, t0933)

    def test_rth_pending_order_survives_missing_close_calculation_until_next_rth_open(self):
        t1557 = minute(15, 57)
        next_open = minute_on(date(2026, 9, 22), 9, 30)
        bars = [
            bar(t1557, 100, 101, 99, 100),
            bar(next_open, 100, 121, 99, 120),
        ]
        signals = {t1557: rr.Signal(t1557, 1, 90.0, ())}

        trades = run(bars, signals)

        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].entry_ts, next_open)
        self.assertEqual(trades[0].exit_reason, "target")

    def test_extended_chart_pending_order_can_fill_at_first_postclose_open(self):
        t1557 = minute(15, 57)
        t1600 = minute(16, 0)
        bars = [
            bar(t1557, 100, 101, 99, 100),
            bar(t1600, 100, 121, 99, 120),
        ]
        signals = {t1557: rr.Signal(t1557, 1, 90.0, ())}

        trades = run(bars, signals, chart_session="extended")

        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].entry_ts, t1600)
        self.assertEqual(trades[0].exit_reason, "target")

    def test_exact_scheduled_close_bar_flattens_position_at_close(self):
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        t1559 = minute(15, 59)
        t1600 = minute(16, 0)
        bars = [
            bar(t0930, 100, 101, 99, 100),
            bar(t0931, 100, 101, 99, 100),
            bar(t1559, 100, 101, 99, 100),
        ]
        signals = {t0930: rr.Signal(t0930, 1, 90.0, ())}

        trades = run(bars, signals)

        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].exit_reason, "session_close")
        self.assertEqual(trades[0].exit_ts, t1600)

    def test_missing_close_calculation_does_not_fabricate_session_exit(self):
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        t1558 = minute(15, 58)
        bars = [
            bar(t0930, 100, 101, 99, 100),
            bar(t0931, 100, 101, 99, 100),
            bar(t1558, 100, 101, 99, 100),  # no 15:59 eodBar calculation
        ]
        signals = {t0930: rr.Signal(t0930, 1, 90.0, ())}

        trades = run(bars, signals)

        self.assertEqual(
            trades, [],
            "expected the still-open position to remain unclosed when Pine's eodBar never executes",
        )

    def test_open_position_survives_missing_eod_calculation_in_both_chart_sessions(self):
        t0930 = minute(9, 30)
        t0931 = minute(9, 31)
        t1558 = minute(15, 58)
        next_open = minute_on(date(2026, 9, 22), 9, 30)
        bars = [
            bar(t0930, 100, 101, 99, 100),
            bar(t0931, 100, 101, 99, 100),
            bar(t1558, 100, 101, 99, 100),  # no 15:59 eodBar calculation
            bar(next_open, 100, 101, 89, 90),
        ]
        signals = {t0930: rr.Signal(t0930, 1, 90.0, ())}

        for session in ("rth", "extended"):
            with self.subTest(chart_session=session):
                trades = run(bars, signals, chart_session=session)
                self.assertEqual(len(trades), 1)
                self.assertEqual(trades[0].entry_ts, t0931)
                self.assertEqual(trades[0].exit_ts, next_open)
                self.assertEqual(trades[0].exit_reason, "stop")


if __name__ == "__main__":
    unittest.main(verbosity=2)
