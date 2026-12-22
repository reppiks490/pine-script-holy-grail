"""Regression checks for the small selected export as a reproducible audit."""
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

import icarus_pine_order_model_replay as audit


class FinalistIntegrity(TestCase):
    def test_duplicate_or_reordered_bars_are_rejected(self):
        with TemporaryDirectory() as folder:
            p = Path(folder) / "invalid.csv"
            for stamps in [(120, 120), (180, 120)]:
                with self.subTest(stamps=stamps):
                    p.write_text("time,open,high,low,close\n" + "".join(
                        f"{i},100,101,99,100\n" for i in stamps))
                    with self.assertRaisesRegex(ValueError, "timestamps invalid"):
                        audit.rr.load_bars(p)

    def test_future_context_must_not_change_mapping_before_close(self):
        for tf in (10, 20, 60):
            raw = [audit.rr.Bar(i*60, 100, 101, 99, 100) for i in range(2*tf + 1)]
            higher = audit.grid.aggregate_utc(raw, tf)
            up = audit.grid.map_context(raw, higher, [1, -1, 1], tf)
            alt = audit.grid.map_context(raw, higher, [1, 1, -1], tf)
            self.assertEqual(up, [None] * tf + [1] * tf + [-1])
            self.assertEqual(up[:2*tf], alt[:2*tf])

    def test_declared_member_must_match_extracted_file(self):
        with TemporaryDirectory() as td:
            folder = Path(td)
            p = folder / "NQ1!_9.csv"
            p.write_text("time,open,high,low,close\n1700000000,100,101,99,100\n")
            archive = folder / "exports.zip"
            with ZipFile(archive, "w") as z:
                z.write(p, "higher.csv")
                z.writestr("other.csv", b"different input")
            with ZipFile(archive) as z:
                _, info = audit.from_member(p, z, "higher.csv", audit.sha256(archive))
                self.assertEqual(info["path"], p.name)
                self.assertEqual(info["archive_member"], "higher.csv")
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    audit.from_member(p, z, "other.csv", audit.sha256(archive))

    def test_later_gain_cannot_shrink_historical_drawdown(self):
        days = [date(2024, 3, d) for d in (4, 5, 6)]
        values = [-1000.0, 500.0, 4000.0]
        trades = []
        for day, value in zip(days, values):
            ts = int(datetime(day.year, day.month, day.day, 15, tzinfo=timezone.utc).timestamp())
            trades.append(audit.rr.Trade(1, ts, 100, ts + 60, 105, value, "fixed", 1))
        result = audit.summarize(trades, days, None, None)
        self.assertAlmostEqual(result["max_daily_close_drawdown_pct"], 1.0)
