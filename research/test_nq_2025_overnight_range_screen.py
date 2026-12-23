import unittest
from datetime import datetime

import massive_nq_2025_overnight_range_screen as overnight_screen
import nq_1m_supertrend_ride_research as rr


class OvernightRangeTests(unittest.TestCase):
    def test_range_uses_prior_1800_through_0829_et_only(self):
        def ts(day, hour, minute):
            return int(datetime(2025, 1, day, hour, minute, tzinfo=rr.ET).timestamp())

        bars = [
            rr.Bar(ts(2, 18, 0), 95.0, 101.0, 90.0, 100.0),
            rr.Bar(ts(2, 23, 59), 100.0, 105.0, 98.0, 104.0),
            rr.Bar(ts(3, 8, 29), 104.0, 110.0, 99.0, 108.0),
            rr.Bar(ts(3, 8, 30), 108.0, 150.0, 80.0, 120.0),
        ]
        self.assertEqual(
            overnight_screen.overnight_range_by_rth_day(bars),
            {datetime(2025, 1, 3, tzinfo=rr.ET).date(): (110.0, 90.0)},
        )


if __name__ == "__main__":
    unittest.main()
