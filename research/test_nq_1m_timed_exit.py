from datetime import datetime
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
SPEC = spec_from_file_location(
    "repo_nq_1m_supertrend_ride_research",
    ROOT / "nq_1m_supertrend_ride_research.py",
)
rr = module_from_spec(SPEC)
sys.modules[SPEC.name] = rr
SPEC.loader.exec_module(rr)


def ts(hour: int, minute: int) -> int:
    return int(datetime(2026, 9, 15, hour, minute,
                        tzinfo=rr.ET).timestamp())


class TimedExitTests(unittest.TestCase):
    def make_trade(self, boundary_open: float, boundary_high: float,
                   boundary_low: float, max_hold_minutes: int | None):
        bars = [
            rr.Bar(ts(9, 30), 100.0, 100.25, 99.75, 100.0),
            rr.Bar(ts(9, 31), 100.0, 100.5, 99.5, 100.0),
            rr.Bar(ts(9, 32), boundary_open, boundary_high,
                   boundary_low, boundary_open),
        ]
        signals = {bars[0].ts: rr.Signal(bars[0].ts, 1, 90.0, ())}
        return rr.simulate(
            bars, signals, {}, 20.0, 80.0, (), slippage_ticks=2,
            point_value=20.0, commission_per_side=2.5,
            cooldown_minutes=360, max_hold_minutes=max_hold_minutes,
        )

    def test_timed_exit_fires_at_first_eligible_open_before_later_extreme(self):
        trade, = self.make_trade(100.0, 121.0, 99.5, 1)
        self.assertEqual(trade.exit_reason, "time_exit")
        self.assertEqual(trade.exit_ts, ts(9, 32))
        self.assertEqual(trade.exit_price, 99.5)
        self.assertEqual(trade.pnl, -25.0)

    def test_stop_gap_at_time_boundary_keeps_worse_open(self):
        trade, = self.make_trade(89.75, 90.0, 89.5, 1)
        self.assertEqual(trade.exit_reason, "stop")
        self.assertEqual(trade.exit_price, 89.25)

    def test_target_gap_at_time_boundary_fills_at_limit(self):
        trade, = self.make_trade(121.0, 121.5, 120.75, 1)
        self.assertEqual(trade.exit_reason, "target")
        self.assertEqual(trade.exit_price, 120.5)

    def test_none_keeps_existing_price_bracket_behavior(self):
        trade, = self.make_trade(100.0, 121.0, 99.5, None)
        self.assertEqual(trade.exit_reason, "target")
        self.assertEqual(trade.exit_price, 120.5)

    def test_zero_time_limit_is_rejected(self):
        bars = [rr.Bar(ts(9, 30), 100.0, 100.25, 99.75, 100.0)]
        with self.assertRaises(ValueError):
            rr.simulate(bars, {}, {}, 20.0, 80.0, (), max_hold_minutes=0)


if __name__ == "__main__":
    unittest.main()
