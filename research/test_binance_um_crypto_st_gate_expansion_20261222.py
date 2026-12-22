import importlib.util
from pathlib import Path
import sys
import unittest


RUNNER_PATH = Path(__file__).with_name("binance_um_crypto_st_gate_expansion_20261222.py")


def load_runner(test_case):
    test_case.assertTrue(RUNNER_PATH.is_file(), "expanded Binance crypto replay runner has not been implemented")
    spec = importlib.util.spec_from_file_location("binance_crypto_expansion", RUNNER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class BinanceUmCryptoExpansionTests(unittest.TestCase):
    def setUp(self):
        self.r = load_runner(self)

    def test_symbol_universe_is_exactly_ten_predeclared_other_contracts(self):
        self.assertEqual(self.r.SYMBOLS, (
            "BNBUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "LINKUSDT",
            "LTCUSDT", "BCHUSDT", "AVAXUSDT", "DOTUSDT", "TRXUSDT",
        ))

    def test_frozen_protocol_parameters_are_preserved(self):
        self.assertEqual(self.r.ST_LENGTH, 14)
        self.assertEqual(self.r.ST_FACTOR, 3.5)
        self.assertEqual(self.r.GATE_MINUTES, 20)
        self.assertEqual(self.r.TARGET_ATR, 4.0)
        self.assertEqual(self.r.MAX_RISK_ATR, 8.0)
        self.assertEqual(self.r.COOLDOWN_MINUTES, 360)
        self.assertEqual(self.r.TAKER_FEE_BPS_SIDE, 5.0)
        self.assertEqual(self.r.MARKET_SLIPPAGE_BPS_SIDE, 2.0)

    def test_archive_periods_cover_the_same_warmup_and_scored_window(self):
        periods = self.r._periods()
        self.assertEqual(len(periods), 57)
        self.assertEqual(periods[0][1], "2023-12")
        self.assertEqual(periods[1][1], "2024-01")
        self.assertEqual(periods[35][1], "2026-11")
        self.assertEqual(periods[36][1], "2026-12-01")
        self.assertEqual(periods[56][1], "2026-12-21")

    def test_20m_aggregation_requires_all_twenty_contiguous_minutes(self):
        Bar = self.r.Bar
        bars = [Bar(i * 60_000, 100 + i, 103 + i, 98 + i, 101 + i) for i in range(20)]
        bars_with_gap = bars[:9] + bars[10:]

        self.assertEqual(self.r.aggregate_20m(bars_with_gap), [])
        out = self.r.aggregate_20m(bars)
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0].ts_ms, out[0].o, out[0].h, out[0].l, out[0].c),
                         (0, 100, 122, 98, 120))

    def test_confirmed_htf_mapping_uses_only_bars_ended_by_signal_open(self):
        self.assertEqual(self.r.confirmed_htf_direction([1_200, 2_400], [1, -1], 1_199), 0)
        self.assertEqual(self.r.confirmed_htf_direction([1_200, 2_400], [1, -1], 1_200), 1)
        self.assertEqual(self.r.confirmed_htf_direction([1_200, 2_400], [1, -1], 2_400), -1)

    def test_supertrend_keeps_contiguous_20m_context_bars_together(self):
        Bar = self.r.Bar
        bars = [Bar(i * 20 * 60_000, 100, 101 + (i % 2), 99, 100.5)
                for i in range(16)]
        try:
            directions, _, _ = self.r.supertrend(bars, bar_interval_ms=20 * 60_000)
        except TypeError as exc:
            self.fail(f"Supertrend must accept the actual context interval: {exc}")
        self.assertEqual(int((directions != 0).sum()), 3)

    def test_stop_wins_when_one_minute_bar_touches_stop_and_target(self):
        Bar = self.r.Bar
        Signal = self.r.Signal
        bars = [
            Bar(0, 100, 100, 100, 100),
            Bar(60_000, 100, 103, 99, 101),
            Bar(120_000, 100, 105, 94, 99),
        ]
        trades = self.r.simulate(bars, {0: Signal(0, 1, 95, 1, 1)}, cooldown_minutes=360)

        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].exit_reason, "stop")
        self.assertLess(trades[0].net_bps, -510)

    def test_target_limit_exit_does_not_receive_market_slippage(self):
        Bar = self.r.Bar
        Signal = self.r.Signal
        bars = [
            Bar(0, 100, 100, 100, 100),
            Bar(60_000, 100, 103, 99, 101),
            Bar(120_000, 100, 105, 99, 104),
        ]
        trades = self.r.simulate(bars, {0: Signal(0, 1, 95, 1, 1)}, cooldown_minutes=360)

        self.assertEqual(trades[0].exit_reason, "target")
        self.assertAlmostEqual(trades[0].exit_px, 104.02)

    def test_cooldown_blocks_early_reverse_but_allows_entry_at_360_minutes(self):
        Bar = self.r.Bar
        Signal = self.r.Signal
        bars = [Bar(i * 60_000, 100, 100.5, 99.5, 100) for i in range(363)]
        signals = {
            0: Signal(0, 1, 99, 1, 1),
            120_000: Signal(120_000, -1, 101, 1, -1),
            21_600_000: Signal(21_600_000, 1, 99, 1, 1),
        }
        trades = self.r.simulate(bars, signals, cooldown_minutes=360)

        self.assertEqual(len(trades), 2)
        self.assertEqual([x.side for x in trades], [1, 1])
        self.assertEqual(trades[0].exit_reason, "supertrend_flip")
        self.assertGreaterEqual(trades[1].entry_ts_ms - trades[0].entry_ts_ms, 360 * 60_000)


if __name__ == "__main__":
    unittest.main()
