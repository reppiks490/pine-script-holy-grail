from __future__ import annotations

import importlib
import unittest

from nq_1m_supertrend_ride_research import Bar

try:
    volatility = importlib.import_module("massive_nq_volatility_gate_screen")
    atr_ratio_by_timestamp = volatility.atr_ratio_by_timestamp
    filter_signals_by_volatility = volatility.filter_signals_by_volatility
except (ImportError, AttributeError):
    atr_ratio_by_timestamp = None
    filter_signals_by_volatility = None


class VolatilityGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(
            callable(atr_ratio_by_timestamp),
            "causal ATR ratio calculation has not been implemented",
        )
        self.assertTrue(
            callable(filter_signals_by_volatility),
            "volatility signal filter has not been implemented",
        )

    def test_atr_ratio_at_signal_is_unchanged_by_future_bars(self) -> None:
        bars = [
            Bar(1_000_000 + i * 60, 100.0, 101.0, 100.0, 101.0)
            for i in range(80)
        ]
        signal_bar = Bar(1_000_000 + 80 * 60, 101.0, 112.0, 101.0, 112.0)
        bars.append(signal_bar)
        future_bar = Bar(1_000_000 + 81 * 60, 112.0, 160.0, 112.0, 160.0)

        prefix = atr_ratio_by_timestamp(bars, atr_length=14, baseline_length=60)
        extended = atr_ratio_by_timestamp(
            [*bars, future_bar], atr_length=14, baseline_length=60
        )

        self.assertGreater(prefix[signal_bar.ts], 1.0)
        self.assertEqual(prefix[signal_bar.ts], extended[signal_bar.ts])

    def test_high_and_low_gates_include_threshold_boundaries(self) -> None:
        signals = {10: "low", 20: "equal", 30: "high"}
        ratios = {10: 0.8, 20: 1.0, 30: 1.2}

        high = filter_signals_by_volatility(signals, ratios, "high", 1.0)
        low = filter_signals_by_volatility(signals, ratios, "low", 1.0)

        self.assertEqual(high, {20: "equal", 30: "high"})
        self.assertEqual(low, {10: "low", 20: "equal"})

    def test_volatility_gate_rejects_unknown_mode_and_nonpositive_threshold(self) -> None:
        signals = {10: "signal"}
        ratios = {10: 1.1}

        with self.assertRaises(ValueError):
            filter_signals_by_volatility(signals, ratios, "middle", 1.0)
        with self.assertRaises(ValueError):
            filter_signals_by_volatility(signals, ratios, "high", 0.0)


if __name__ == "__main__":
    unittest.main()
