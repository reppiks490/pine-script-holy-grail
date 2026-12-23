import unittest
from datetime import datetime

import orb_ha_replay as orb
import nq_1m_supertrend_ride_research as nr


class OrbTimeExitTests(unittest.TestCase):
    def setUp(self):
        self.prior_target = orb.TP_POINTS
        orb.TP_POINTS = 13.0
        self.entry_ts = int(datetime(2026, 10, 5, 10, 0, tzinfo=orb.ET).timestamp())
        self.signal = {
            "day": "2026-10-05",
            "signal_ts": self.entry_ts - 60,
            "direction": 1,
            "or_high": 110.0,
            "or_low": 90.0,
            "range_width": 20.0,
            "signal_close": 100.0,
            "entry_bar_ts": self.entry_ts,
            "ha10_st": -1,
            "ha20_st": -1,
        }

    def tearDown(self):
        orb.TP_POINTS = self.prior_target

    def test_time_exit_uses_confirmed_bar_close_after_hold_limit(self):
        bars = [
            nr.Bar(self.entry_ts, 100.0, 102.0, 99.0, 101.0),
            nr.Bar(self.entry_ts + 60, 101.0, 105.0, 100.0, 103.0),
            nr.Bar(self.entry_ts + 120, 103.0, 108.0, 102.0, 107.0),
        ]
        trade = orb.simulate(bars, [self.signal], "other_side", max_hold_minutes=2)[0]
        self.assertEqual(trade["exit_reason"], "time_exit")
        self.assertEqual(trade["exit_ts"], self.entry_ts + 120)
        self.assertEqual(trade["exit_price"], 102.5)
        self.assertEqual(trade["net_usd"], 35.0)

    def test_resting_target_wins_before_time_exit(self):
        bars = [
            nr.Bar(self.entry_ts, 100.0, 102.0, 99.0, 101.0),
            nr.Bar(self.entry_ts + 60, 101.0, 114.0, 100.0, 113.0),
            nr.Bar(self.entry_ts + 120, 113.0, 114.0, 112.0, 113.5),
        ]
        trade = orb.simulate(bars, [self.signal], "other_side", max_hold_minutes=2)[0]
        self.assertEqual(trade["exit_reason"], "target")
        self.assertEqual(trade["net_usd"], 255.0)

    def test_nonpositive_time_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            orb.simulate([], [self.signal], "other_side", max_hold_minutes=0)


if __name__ == "__main__":
    unittest.main()
