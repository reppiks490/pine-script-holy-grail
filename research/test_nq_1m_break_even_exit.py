import unittest
from datetime import datetime

import massive_nq_front_month_1m_stress as stress
import nq_1m_supertrend_ride_research as rr


class BreakEvenExitTests(unittest.TestCase):
    def test_break_even_stop_arms_after_favorable_bar_and_fills_next_bar(self):
        def ts(minute):
            return int(datetime(2025, 1, 6, 9, 30 + minute, tzinfo=rr.ET).timestamp())

        bars = [
            rr.Bar(ts(0), 100.0, 100.0, 100.0, 100.0),
            rr.Bar(ts(1), 100.0, 107.0, 100.0, 106.0),
            rr.Bar(ts(2), 101.5, 103.0, 101.0, 102.0),
        ]
        signal = rr.Signal(
            ts(0), 1, 90.0, ((10, 1), (20, 1), (60, 1))
        )
        context = {bar.ts: (1, 90.0) for bar in bars}
        trades, diagnostics = stress.simulate_pine_orders(
            bars,
            {signal.ts: signal},
            context,
            target_points=13.0,
            max_initial_risk_points=100.0,
            cooldown_minutes=480,
            gates=(10, 20, 60),
            break_even_trigger_points=5.0,
            break_even_lock_points=1.0,
        )
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].exit_reason, "break_even_stop")
        self.assertEqual(trades[0].entry_ts, ts(1))
        self.assertEqual(trades[0].exit_ts, ts(2))
        self.assertAlmostEqual(trades[0].pnl, 5.0)
        self.assertFalse(diagnostics["open_position_at_end"])


if __name__ == "__main__":
    unittest.main()
