import unittest
from datetime import datetime

import massive_nq_front_month_1m_stress as stress
import nq_1m_supertrend_ride_research as rr


class TimeExitTests(unittest.TestCase):
    def test_time_exit_fills_at_first_rth_open_after_limit(self):
        def ts(minute):
            return int(datetime(2025, 1, 6, 9, 30 + minute, tzinfo=rr.ET).timestamp())

        bars = [
            rr.Bar(ts(0), 100.0, 100.0, 100.0, 100.0),
            rr.Bar(ts(1), 100.0, 101.0, 99.5, 100.5),
            rr.Bar(ts(2), 101.0, 102.0, 100.5, 101.5),
            rr.Bar(ts(3), 101.75, 102.0, 101.25, 101.5),
        ]
        signal = rr.Signal(ts(0), 1, 50.0, ((10, 1), (20, 1), (60, 1)))
        context = {bar.ts: (1, 50.0) for bar in bars}
        trades, diagnostics = stress.simulate_pine_orders(
            bars,
            {signal.ts: signal},
            context,
            target_points=13.0,
            max_initial_risk_points=100.0,
            cooldown_minutes=480,
            gates=(10, 20, 60),
            max_hold_minutes=2,
        )
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].exit_reason, "time_exit")
        self.assertEqual(trades[0].entry_ts, ts(1))
        self.assertEqual(trades[0].exit_ts, ts(3))
        self.assertAlmostEqual(trades[0].exit_price, 101.25)
        self.assertAlmostEqual(trades[0].pnl, 10.0)
        self.assertFalse(diagnostics["open_position_at_end"])

    def test_nonpositive_hold_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            stress.simulate_pine_orders([], {}, {}, max_hold_minutes=0)


if __name__ == "__main__":
    unittest.main()
