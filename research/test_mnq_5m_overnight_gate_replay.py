import importlib.util
from datetime import datetime
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "research" / "mnq_5m_overnight_gate_replay.py"
SPEC = importlib.util.spec_from_file_location("mnq_overnight_gate_replay", SOURCE)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def bar(local_time, open_, high, low, close):
    ts = int(local_time.replace(tzinfo=MODULE.rr.ET).timestamp())
    return MODULE.rr.Bar(ts, open_, high, low, close)


class OvernightGateReplayTests(unittest.TestCase):
    def test_0830_bar_is_excluded_from_overnight_move(self):
        bars = [
            bar(datetime(2026, 1, 4, 18, 0), 100.0, 101.0, 99.5, 100.5),
            bar(datetime(2026, 1, 5, 8, 25), 100.5, 101.0, 100.0, 100.75),
            bar(datetime(2026, 1, 5, 8, 30), 100.75, 110.0, 100.75, 110.0),
            bar(datetime(2026, 1, 5, 9, 30), 110.0, 111.0, 109.0, 110.5),
        ]
        features = MODULE.overnight_features(bars)
        feature = features[datetime(2026, 1, 5).date()]
        self.assertEqual(feature["overnight_bars"], 2)
        self.assertEqual(feature["overnight_last_close_before_0830"], 100.75)
        self.assertEqual(feature["overnight_move_points"], 0.75)

    def test_range_gate_requires_twenty_completed_rth_ranges(self):
        feature = {
            "overnight_move_points": 8.0,
            "prior_20_rth_median_range_points": None,
        }
        self.assertTrue(MODULE.allowed("overnight_direction", 1, feature))
        self.assertFalse(MODULE.allowed("overnight_direction_and_range", 1, feature))


if __name__ == "__main__":
    unittest.main()
