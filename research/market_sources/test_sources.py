"""Small synthetic tests. No market files, downloads or trading results."""

import gzip
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
from bars import prior_session, quality
from replay import attach_date, compute


class SourceTests(unittest.TestCase):
    def test_roll_uses_previous_session(self):
        t = pd.to_datetime(
            ["2024-09-13 20:59", "2024-09-15 22:00", "2024-09-16 22:00"], utc=True
        )
        frame = attach_date(
            pd.DataFrame(
                {
                    "time": (t.astype("int64") // 10**9).repeat(2),
                    "symbol": ["U", "Z"] * 3,
                    "volume": [100, 50, 50, 200, 9000, 2],
                }
            )
        )
        picked, rolls = prior_session(frame)
        self.assertEqual(picked.symbol.tolist(), ["U", "Z"])
        self.assertEqual([v["session"] for v in rolls], ["2024-09-16", "2024-09-17"])
        for row in rolls:
            self.assertLessEqual(
                pd.Timestamp(row["selection_data_through_utc"]),
                pd.Timestamp(row["session_first_utc"]),
            )

    def test_missing_chosen_contract_cannot_fall_back(self):
        t = pd.to_datetime(["2024-09-13 20:59", "2024-09-15 22:00"], utc=True)
        d = attach_date(
            pd.DataFrame(
                {
                    "time": t.astype("int64") // 10**9,
                    "symbol": ["U", "Z"],
                    "volume": [1, 1],
                }
            )
        )
        with self.assertRaisesRegex(ValueError, "missing an entire session"):
            prior_session(d)

    def test_preserve_equal_timestamp_order_and_empty_minutes(self):
        name = "NQ_2026-07-01.json.gz"
        blob = {
            "day": "2026-07-01",
            "sym": "NQ",
            "contract": "NQU6",
            "tick": 0.25,
            "t0": int(pd.Timestamp("2026-07-01 13:30:00", tz="UTC").timestamp() * 1000),
            "dt": [0, 0, 120000],
            "p": [101.5, 100.25, 100.5],
            "s": [3, 4, 1],
        }
        with TemporaryDirectory() as directory:
            path = Path(directory, name)
            path.write_bytes(gzip.compress(json.dumps(blob).encode()))
            with patch("replay.fetch", return_value=path):
                data, stats = compute(name)
        self.assertEqual(stats["trades"], 3)
        self.assertEqual(data.open.tolist(), [101.5, 100.5])
        self.assertEqual(data.close.tolist(), [100.25, 100.5])
        self.assertEqual(data.volume.tolist(), [7, 1])
        data = attach_date(data)
        self.assertEqual(quality(data)["rth_internal_missing_minutes"], 1)
        data.loc[1, "high"] = 100.55
        with self.assertRaises(ValueError):
            quality(data)


if __name__ == "__main__":
    unittest.main()
