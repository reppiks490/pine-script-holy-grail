"""Offline regression tests for schedule vintages."""

import csv
import tempfile
import unittest
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

from . import build


def day_pairs(mode="gate", **kwargs):
    return {
        (name, event.date().isoformat())
        for name, event in build.release_times(mode, **kwargs)
    }


class CalendarTest(unittest.TestCase):
    def test_rebuild(self):
        self.assertEqual(build.EVENTS.read_bytes(), build.render())
        rows = build.build_rows()
        self.assertEqual(len(rows), 361)
        for mode in ("gate", "sensitivity"):
            pairs = build.release_times(mode)
            self.assertEqual(len(pairs), len(set(pairs)))
            self.assertEqual(
                pairs, [(r["event"], build.local_time(r)) for r in rows if r[mode]]
            )
            self.assertEqual([x[1] for x in pairs], sorted(x[1] for x in pairs))
        for row in rows:
            if row["gate"]:
                self.assertLess(row["known_by_et"], row["date_et"])
            if row["sensitivity"]:
                self.assertIn(row["status"], ("scheduled", "revised", "ex_post"))
            if not row["time_et"]:
                self.assertFalse(
                    row["gate"] or row["sensitivity"] or row["datetime_utc"]
                )
            for url in filter(None, (row["source"], row["change_source"])):
                self.assertEqual(urlparse(url).scheme, "https")
                self.assertIn(
                    urlparse(url).hostname,
                    {
                        "www.bls.gov",
                        "www.bea.gov",
                        "www.federalreserve.gov",
                        "bidenwhitehouse.archives.gov",
                    },
                )

    def test_coverage_and_coincidences(self):
        pairs = build.release_times("sensitivity")
        self.assertEqual(
            Counter(name for name, _ in pairs),
            {
                "NFP": 59,
                "CPI": 59,
                "PPI": 59,
                "FOMC": 40,
                "PCE": 59,
                "GDP": 59,
            },
        )
        self.assertEqual(
            Counter(t.year for _, t in pairs),
            {
                2022: 68,
                2023: 68,
                2024: 68,
                2025: 60,
                2026: 71,
            },
        )
        self.assertEqual(
            Counter(t.year for n, t in pairs if n == "FOMC"),
            {y: 8 for y in range(2022, 2027)},
        )
        self.assertEqual(
            {n for n, t in pairs if t.date() == date(2024, 6, 12)}, {"CPI", "FOMC"}
        )
        self.assertEqual(
            {n for n, t in pairs if t.date() > build.SNAPSHOT}, {"GDP", "PCE"}
        )
        self.assertEqual(
            [str(t.date()) for n, t in pairs if n == "PCE" and t.hour == 10],
            ["2024-11-27", "2025-04-30", "2025-12-05", "2026-01-22"],
        )

    def test_timezone_and_irregular_weekdays(self):
        events = {
            (r["event"], r["date_et"]): r
            for r in build.build_rows()
            if r["sensitivity"]
        }
        for name, day, utc in [
            ("NFP", "2024-03-08", "13:30"),
            ("CPI", "2024-03-12", "12:30"),
            ("NFP", "2025-07-03", "12:30"),
            ("NFP", "2026-07-02", "12:30"),
            ("FOMC", "2024-11-07", "19:00"),
            ("FOMC", "2024-06-12", "18:00"),
            ("PCE", "2024-11-27", "15:00"),
        ]:
            row = events[name, day]
            instant = datetime.fromisoformat(row["datetime_utc"])
            self.assertEqual(instant.utcoffset(), timedelta(0))
            self.assertEqual(instant.strftime("%H:%M"), utc)
            self.assertEqual(build.local_time(row).astimezone(UTC), instant)
            self.assertEqual(build.local_time(row).tzinfo.key, "America/New_York")

    def test_shutdown_uncertainty(self):
        gate, final = day_pairs(), day_pairs("sensitivity")
        self.assertEqual(
            gate - final,
            {
                ("NFP", "2025-10-03"),
                ("CPI", "2025-10-15"),
                ("PPI", "2025-10-16"),
                ("GDP", "2025-10-30"),
                ("PCE", "2025-10-31"),
            },
        )
        self.assertEqual(
            final - gate,
            {
                ("CPI", "2025-10-24"),
                ("NFP", "2025-11-20"),
                ("PPI", "2026-01-14"),
            },
        )
        self.assertEqual(
            {
                (r["event"], r["reference"])
                for r in build.build_rows()
                if r["status"] == "canceled"
            },
            {
                ("NFP", "2025-10"),
                ("CPI", "2025-10"),
                ("PPI", "2025-10"),
                ("GDP", "2025-Q3-advance"),
            },
        )
        self.assertIn(("PPI", "2025-11-25"), gate)
        self.assertIn(("NFP", "2025-12-16"), gate)
        self.assertIn(("CPI", "2025-12-18"), gate)
        self.assertNotIn(("PPI", "2025-12-11"), gate)

    def test_same_day_notices_wait_until_next_midnight(self):
        # The February BLS calendar is marked updated February 4.
        before = day_pairs(as_of_et=date(2026, 2, 4))
        after = day_pairs(as_of_et=date(2026, 2, 5))
        self.assertEqual(before - after, {("NFP", "2026-02-06"), ("CPI", "2026-02-11")})
        self.assertEqual(after - before, {("NFP", "2026-02-11"), ("CPI", "2026-02-13")})
        self.assertIn(("CPI", "2025-10-15"), after)  # No retroactive change.
        self.assertNotIn(("NFP", "2026-02-06"), day_pairs())
        self.assertNotIn(("CPI", "2026-02-11"), day_pairs())

    def test_reject_invalid_modes_and_corrupt_input(self):
        with self.assertRaises(ValueError):
            build.release_times("final")
        with self.assertRaises(ValueError):
            build.release_times("sensitivity", as_of_et=build.SNAPSHOT)
        with self.assertRaises(TypeError):
            build.release_times(as_of_et=datetime(2025, 1, 1))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.csv"
            with build.EVIDENCE.open() as stream:
                header, row, *_ = csv.reader(stream)
            for entries in ([row, row], [[*row[:4], "10:00", *row[5:]]]):
                with path.open("w", newline="") as out:
                    csv.writer(out).writerows([header, *entries])
                with self.assertRaises(ValueError):
                    build.build_rows(path)
