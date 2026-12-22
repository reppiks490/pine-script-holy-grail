# Binance USD-M crypto cross-asset replay — 2026-12-22

## Result

Ran a frozen one-minute Supertrend / confirmed 20-minute Heikin Ashi gate on Binance BTCUSDT, ETHUSDT, and SOLUSDT USDⓈ-M futures 1m archive bars. The same rule was applied to each symbol without selecting settings on these data. Results were net-negative in train and the later split for all three contracts.

This is an independent crypto cross-asset experiment. It is **not an NQ holdout**, does not establish an NQ result, and does not support a guaranteed edge.

## Artifacts

- Runner: [`research/binance_um_crypto_st_gate_replay_20261222.py`](../research/binance_um_crypto_st_gate_replay_20261222.py)
- Tests: [`research/test_binance_um_crypto_st_gate_replay_20261222.py`](../research/test_binance_um_crypto_st_gate_replay_20261222.py)
- Full result and per-trade ledgers: [`research/binance_um_crypto_st_gate_replay_20261222.json.gz`](../research/binance_um_crypto_st_gate_replay_20261222.json.gz)
- Official archive URLs, per-file `.CHECKSUM` SHA-256s, actual file hashes, sizes, and local cache paths: [`research/binance_um_crypto_archive_manifest_20261222.json`](../research/binance_um_crypto_archive_manifest_20261222.json)
- Raw zip cache is outside this repository at `/tmp/binance_um_1m_crypto_20261222/`.

Artifact SHA-256s:

| Artifact | SHA-256 |
|---|---|
| Runner | `e0757020ebe1421139fc3d2980b65635789df48dee041ca038e4a2d8e1ba1ac3` |
| Tests | `7c896a390084fa911106493d7ae94704004b3a7f641db5b591f2bccd71bdf793` |
| Full result JSON | `7d50f1e19f659a268f58dab0c31c43e9fc69f25f3611378912c353a7b6fee22c` |
| Archive manifest | `a4631a7c6d5942e0a2422261c6a6d57432f0dfd4bfb5399942f78fc5a9892f6c` |

## Data provenance and coverage

Source is the official public [Binance Vision USDⓈ-M archive](https://data.binance.vision/data/futures/um/). The runner fetched monthly 1m klines for Dec 2023 through Nov 2026 and daily 1m klines for Dec 1–21, 2026, for each symbol. It fetched and verified the official `.CHECKSUM` for every zip before use. **All 171 actual zip hashes matched their official SHA-256 values.** The manifest retains each exact archive/checksum URL and both hash values.

Dec 2023 is indicator warm-up only. The scored period is 2024-01-01 00:00 UTC through 2026-12-21 23:59 UTC. Each symbol has 1,563,840 scored 1m bars, 0 missing-minute intervals, 0 duplicate timestamps, 0 OHLC violations, and 0 off-minute timestamps. The 2026-12-21 daily archive was available from Binance on Dec 22; no partial Dec 22 bars were included.

## Frozen protocol

- **1m signal:** standard OHLC Supertrend, ATR 14 and factor 3.5; act only on a direction flip after that 1m candle closes.
- **20m gate:** ATR 14 / factor 3.5 Supertrend on UTC-aligned 20m Heikin Ashi candles built only from 20 contiguous completed 1m bars. Gate direction must match the 1m flip. For a signal bar open, only a 20m bar whose end time is at or before that open is available.
- **Entry and bracket:** enter at the next contiguous 1m open. Initial stop is the entry-side 1m Supertrend line from the signal close, capped at 8 × signal-bar ATR; if that line is already through entry, use the cap. Target is a resting limit 4 × signal-bar ATR from the actual fill.
- **Cooldown:** 360 minutes from the prior entry fill. Position exits remain active during cooldown. An opposing Supertrend flip exits at the next open; a reversal is allowed only if the 20m gate agrees and cooldown has elapsed.
- **Costs:** fixed research assumptions of 5 bps taker fee per side and 2 bps adverse market slippage per side. Slippage applies to entries and market/stop exits, not target limits. The taker fee assumption is also charged on target-limit exits, a conservative simplification. These values are not a representation of every Binance account's fee tier.
- **Ambiguity:** if a 1m OHLC bar touches both stop and target, stop is first. A stop gap fills at the worse of open or stop, then pays adverse slippage. No queue position or intrabar path is inferred. No bars are forward-filled; an open position is closed at the prior available close when a 1m gap appears.
- **Scoring:** train trades have entry times in `[2024-01-01, 2025-10-01)` UTC; holdout trades in `[2025-10-01, 2026-12-22)` UTC. Indicators are continuous across the split; trades are assigned wholly by entry time. P&L is bps per entry notional for a one-unit linear USDT position, without leverage or compounding.

## Results

“Mean gross” includes price slippage but excludes fees. Net expectancy includes both fee sides. PF is the sum of positive net trade returns divided by the absolute sum of negative net trade returns.

| Symbol | Split | Trades | Win rate | PF | Mean gross bps/trade | Mean net bps/trade |
|---|---|---:|---:|---:|---:|---:|
| BTCUSDT | Train | 2,251 | 31.63% | 0.317 | −3.95 | −13.95 |
| BTCUSDT | Holdout | 1,567 | 30.19% | 0.290 | −4.54 | −14.54 |
| ETHUSDT | Train | 2,209 | 36.03% | 0.450 | −3.85 | −13.85 |
| ETHUSDT | Holdout | 1,539 | 34.24% | 0.419 | −3.98 | −13.98 |
| SOLUSDT | Train | 2,198 | 36.08% | 0.535 | −5.32 | −15.32 |
| SOLUSDT | Holdout | 1,520 | 38.22% | 0.511 | −2.89 | −12.89 |

The price move is already negative after execution slippage and before fees in every row. The fixed 10-bps round-trip fee assumption deepens the losses. Sample trade counts and wide cross-symbol differences should not be read as confirmation; all three are high-volume 24/7 crypto samples, not comparable to NQ session activity.

## Verification and limits

`python -B -m unittest research.test_binance_um_crypto_st_gate_replay_20261222 -v` passed all 6 crypto tests for 20m completeness, completed-HTF timing, context interval handling, next-open/cooldown behavior, stop-first collisions, and limit-target fills. After the separate NQ Pine-order model was implemented and its test import collision was fixed, full research discovery passed all 41 tests, including 15 NQ order probes. `pytest` is not installed in this runtime; the project uses the standard-library `unittest` suite.

The archive uses 1m candles, so it cannot show exact fill order, queue priority, spread, market impact, or whether target limits would have been maker fills. The cross-asset ATR bracket is a frozen normalization for comparison, not the NQ point bracket unchanged. No Pine files were edited.

The public result uses gzip compression. The runner emits the uncompressed JSON. Its SHA-256 is `7d50f1e19f659a268f58dab0c31c43e9fc69f25f3611378912c353a7b6fee22c`.
