# Binance USD-M crypto gate expansion — 2026-12-22

## Result

Extended the prior frozen Binance replay to ten additional liquid USDⓈ-M contracts: BNBUSDT, XRPUSDT, ADAUSDT, DOGEUSDT, LINKUSDT, LTCUSDT, BCHUSDT, AVAXUSDT, DOTUSDT, and TRXUSDT. No symbol-specific tuning was performed. All ten symbols were net-negative in both the train and later holdout splits after the stated cost assumptions. This is a descriptive crypto cross-asset screen, **not an NQ holdout**, and it does not establish a guaranteed edge.

## Artifacts

- Runner: [`research/binance_um_crypto_st_gate_expansion_20261222.py`](../research/binance_um_crypto_st_gate_expansion_20261222.py)
- Tests: [`research/test_binance_um_crypto_st_gate_expansion_20261222.py`](../research/test_binance_um_crypto_st_gate_expansion_20261222.py)
- Full result and per-trade ledgers: [`research/binance_um_crypto_st_gate_expansion_20261222.json.gz`](../research/binance_um_crypto_st_gate_expansion_20261222.json.gz)
- Archive manifest with every source URL, `.CHECKSUM` URL, official SHA-256, actual SHA-256, byte count, and `/tmp` cache path: [`research/binance_um_crypto_expansion_archive_manifest_20261222.json`](../research/binance_um_crypto_expansion_archive_manifest_20261222.json)
- Raw zips: `/tmp/binance_um_1m_crypto_expansion_20261222/` (kept outside the repository)

Artifact SHA-256 values:

| Artifact | SHA-256 |
|---|---|
| Runner | `63932cc99475e4a2394fb025011aac01d3618d5c4ea22d6dfa0c2b86cf88275f` |
| Tests | `bc356ad4c5a6eaab8fd8cf0e2327d2649367acd964b0a1cc6c2ecfeecccbdfbe` |
| Result JSON | `7047adcc3e4956ad96b5e9a97e99acaf400535b670bcc50010aa341a21b8730b` |
| Archive manifest | `b31c456ba41d1028de92853e716a1aecc87f22d96f9b4448fc8d1e033b1a9755` |

## Data provenance and coverage

Source: the official public [Binance Vision USDⓈ-M futures archive](https://data.binance.vision/data/futures/um/). For each symbol, the replay used 36 monthly archives from Dec 2023 through Nov 2026 and 21 daily archives for Dec 1–21, 2026. All 570 requested archive and `.CHECKSUM` endpoints were available. Each downloaded zip was checked against the SHA-256 from its corresponding official `.CHECKSUM`; **570/570 actual hashes matched**. Exact URLs and hashes are in the manifest. No requested symbol or period was missing, and no substitute data were used.

Dec 2023 supplied indicator warm-up only. The scored window was 2024-01-01 00:00 UTC through 2026-12-21 23:59 UTC, split by trade entry time into train `[2024-01-01, 2025-10-01)` and holdout `[2025-10-01, 2026-12-22)`. Every symbol had 1,563,840 scored 1m bars (1,086 full days), zero missing-minute intervals, zero duplicate or backward timestamps, zero off-minute timestamps, and zero OHLC violations. Indicators were continuous across the split; trades were assigned wholly by entry time.

## Frozen protocol and costs

- Standard OHLC 1m Supertrend(14, 3.5); signal only after a direction flip is confirmed at the 1m close.
- Gate with the direction of completed UTC-aligned 20m Heikin Ashi Supertrend(14, 3.5), built from 20 contiguous 1m bars. At a signal bar open, only a completed 20m bar ending by that open is available.
- Enter at the next contiguous 1m open. Initial stop uses the signal-close 1m Supertrend line, capped at 8 × signal-bar ATR (use the cap if the line is through entry). Target is a resting limit 4 × signal-bar ATR from fill.
- 360-minute cooldown from the previous entry fill; exits continue during cooldown. Stop wins same-minute stop/target collisions. Stop gaps use the worse of the bar open and stop, then adverse market slippage.
- Fixed cost assumptions: 5 bps taker fee per side and 2 bps adverse market slippage per side. The runner charges the taker-fee assumption on both sides, including target-limit exits, as a conservative simplification. Market slippage applies to entries and market/stop exits, not target limits. These assumptions are not a claim about an account's actual fee tier or live execution.
- Results are bps per entry notional for a one-unit linear USDT position, without leverage or compounding. “Mean gross” below already includes execution slippage and excludes fees; “mean fee” is about 10 bps per round trip; net expectancy includes both.

## Results

PF is the sum of positive net trade returns divided by the absolute sum of negative net trade returns.

| Symbol | Split | Trades | Win rate | PF | Mean gross bps/trade | Mean fee bps/trade | Net expectancy bps/trade |
|---|---|---:|---:|---:|---:|---:|---:|
| BNBUSDT | Train | 2,251 | 34.07% | 0.364 | −4.60 | 10.00 | −14.60 |
| BNBUSDT | Holdout | 1,564 | 34.02% | 0.330 | −3.69 | 10.00 | −13.69 |
| XRPUSDT | Train | 2,204 | 36.98% | 0.544 | −3.58 | 10.00 | −13.58 |
| XRPUSDT | Holdout | 1,537 | 36.56% | 0.452 | −4.20 | 10.00 | −14.20 |
| ADAUSDT | Train | 2,205 | 37.60% | 0.603 | −2.98 | 10.00 | −12.98 |
| ADAUSDT | Holdout | 1,476 | 36.92% | 0.534 | −5.16 | 10.00 | −15.16 |
| DOGEUSDT | Train | 2,187 | 38.45% | 0.625 | −2.70 | 10.00 | −12.70 |
| DOGEUSDT | Holdout | 1,532 | 38.51% | 0.528 | −2.05 | 10.00 | −12.05 |
| LINKUSDT | Train | 2,219 | 38.17% | 0.556 | −4.58 | 10.00 | −14.58 |
| LINKUSDT | Holdout | 1,549 | 38.22% | 0.467 | −4.48 | 10.00 | −14.48 |
| LTCUSDT | Train | 2,228 | 37.07% | 0.511 | −4.00 | 10.00 | −14.00 |
| LTCUSDT | Holdout | 1,546 | 36.55% | 0.394 | −6.17 | 10.00 | −16.17 |
| BCHUSDT | Train | 2,213 | 36.29% | 0.506 | −5.00 | 10.00 | −15.00 |
| BCHUSDT | Holdout | 1,570 | 36.94% | 0.453 | −4.69 | 10.00 | −14.69 |
| AVAXUSDT | Train | 2,218 | 39.22% | 0.600 | −3.44 | 10.00 | −13.44 |
| AVAXUSDT | Holdout | 1,539 | 38.40% | 0.501 | −3.85 | 10.00 | −13.85 |
| DOTUSDT | Train | 2,207 | 36.79% | 0.540 | −4.88 | 10.00 | −14.88 |
| DOTUSDT | Holdout | 1,481 | 37.95% | 0.580 | −4.17 | 10.00 | −14.17 |
| TRXUSDT | Train | 2,258 | 31.67% | 0.282 | −2.62 | 10.00 | −12.62 |
| TRXUSDT | Holdout | 1,615 | 15.48% | 0.078 | −3.38 | 10.00 | −13.38 |

Across these rows, the mean gross return is already negative after the assumed slippage, before the roughly 10-bps round-trip fee. All holdout profit factors are below 1; these observations do not establish transferable performance or a stable future result.

## Verification and limits

`python -m unittest research.test_binance_um_crypto_st_gate_expansion_20261222 -v` passed all 9 expansion tests. `python -m py_compile research/binance_um_crypto_st_gate_expansion_20261222.py` passed. The tests cover the exact ten-symbol universe and frozen parameters, archive-period boundaries, complete 20m aggregation, completed-HTF timing, interval-aware Supertrend, stop-first collisions, target-limit slippage, and cooldown behavior.

Binance 1m OHLC bars do not expose exact intrabar path, queue priority, spread, or market impact. The stop-first collision rule is conservative but cannot prove executable fill order. Fees and slippage are fixed assumptions, not measured live costs. This ATR-normalized crypto screen is not the NQ point-based candidate unchanged and must not be called an NQ holdout.

## README update (handoff only)

Suggested README sentence: “A frozen cross-asset Binance USDⓈ-M screen across ten additional contracts had complete 2024-01-01–2026-12-21 1m coverage and verified all 570 official archive hashes; all ten symbols had negative train and holdout net expectancy under fixed 5 bps/side taker-fee and 2 bps/side market-slippage assumptions. See [the expansion handoff](2026-12-22_binance_um_crypto_st_gate_expansion.md) for the protocol, per-symbol results, and limitations; this is not NQ validation.”

The public result uses gzip compression. The runner emits the uncompressed JSON. Its SHA-256 is `7047adcc3e4956ad96b5e9a97e99acaf400535b670bcc50010aa341a21b8730b`.
