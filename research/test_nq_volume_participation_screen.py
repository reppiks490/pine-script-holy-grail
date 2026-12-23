from __future__ import annotations

import importlib
import tempfile
import unittest
from pathlib import Path

from nq_1m_supertrend_ride_research import Bar

try:
    volume_screen = importlib.import_module("massive_nq_volume_participation_screen")
except ImportError:
    volume_screen = None

volume_ratio_by_timestamp = (
    getattr(volume_screen, "volume_ratio_by_timestamp", None)
    if volume_screen is not None else None
)
filter_signals_by_volume_ratio = (
    getattr(volume_screen, "filter_signals_by_volume_ratio", None)
    if volume_screen is not None else None
)
resolve_volume_source = (
    getattr(volume_screen, "resolve_volume_source", None)
    if volume_screen is not None else None
)


class VolumeParticipationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(
            callable(volume_ratio_by_timestamp),
            "causal volume ratio calculation is missing",
        )
        self.assertTrue(
            callable(filter_signals_by_volume_ratio),
            "volume signal filter is missing",
        )
        self.assertTrue(
            callable(resolve_volume_source),
            "volume sidecar source selection is missing",
        )

    def test_signal_bar_volume_ratio_is_independent_of_future_volume(self) -> None:
        bars = [Bar(1_000_000 + i * 60, 100, 101, 99, 100) for i in range(21)]
        volumes = {bar.ts: 10.0 for bar in bars}
        volumes[bars[-1].ts] = 20.0
        future = Bar(1_000_000 + 21 * 60, 100, 101, 99, 100)

        prefix = volume_ratio_by_timestamp(bars, volumes, reference_length=20)
        extended = volume_ratio_by_timestamp(
            [*bars, future], {**volumes, future.ts: 1000.0}, reference_length=20
        )

        self.assertEqual(prefix[bars[-1].ts], 2.0)
        self.assertEqual(prefix[bars[-1].ts], extended[bars[-1].ts])

    def test_high_and_low_volume_gates_include_threshold_boundaries(self) -> None:
        signals = {10: "low", 20: "equal", 30: "high", 40: "missing"}
        ratios = {10: 0.8, 20: 1.0, 30: 1.2}

        high = filter_signals_by_volume_ratio(signals, ratios, "high", 1.0)
        low = filter_signals_by_volume_ratio(signals, ratios, "low", 1.0)

        self.assertEqual(high, {20: "equal", 30: "high"})
        self.assertEqual(low, {10: "low", 20: "equal"})

    def test_volume_ratio_rejects_invalid_reference_or_gate(self) -> None:
        bar = Bar(1_000_000, 100, 101, 99, 100)
        with self.assertRaises(ValueError):
            volume_ratio_by_timestamp([bar], {bar.ts: 10.0}, reference_length=0)
        with self.assertRaises(ValueError):
            filter_signals_by_volume_ratio({bar.ts: "signal"}, {bar.ts: 1.0}, "middle", 1.0)

    def test_volume_sidecar_is_used_only_when_primary_file_has_no_volume(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            primary = Path(folder) / "ohlc.csv"
            sidecar = Path(folder) / "volume.csv"
            primary.write_text("time,ticker,open,high,low,close\n", encoding="utf-8")
            sidecar.write_text("time,ticker,volume\n", encoding="utf-8")

            self.assertEqual(resolve_volume_source(primary, sidecar), sidecar)

            primary.write_text("time,ticker,open,high,low,close,volume\n", encoding="utf-8")
            self.assertEqual(resolve_volume_source(primary, sidecar), primary)


if __name__ == "__main__":
    unittest.main()
