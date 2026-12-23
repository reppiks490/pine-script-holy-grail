import unittest
from datetime import datetime

import massive_nq_2025_vwap_reclaim_screen as vwap_screen
import nq_1m_supertrend_ride_research as rr


class RthVwapTests(unittest.TestCase):
    def test_vwap_is_volume_weighted_and_resets_each_et_session(self):
        def ts(day, minute):
            return int(datetime(2025, 1, day, 9, 30 + minute, tzinfo=rr.ET).timestamp())

        first, second, next_day = ts(6, 0), ts(6, 1), ts(7, 0)
        bars = [
            rr.Bar(first, 99.0, 101.0, 99.0, 100.0),
            rr.Bar(second, 101.0, 103.0, 101.0, 102.0),
            rr.Bar(next_day, 199.0, 201.0, 199.0, 200.0),
        ]
        vwap = vwap_screen.rth_vwap_by_timestamp(bars, {first: 2.0, second: 1.0, next_day: 1.0})
        self.assertEqual(vwap[first], 100.0)
        self.assertAlmostEqual(vwap[second], 100.6666666667)
        self.assertEqual(vwap[next_day], 200.0)


if __name__ == "__main__":
    unittest.main()
