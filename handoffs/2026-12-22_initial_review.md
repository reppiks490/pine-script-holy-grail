# Handoff — Initial Review and Corrected Baseline

Date: 2026-12-22. Workspace replay used 10-minute bars built from 5-minute data, standard OHLC signals, one RATE contract, $2.50/side commission, two ticks slippage, and $20/point NQ scaling.

## Parity fixes and validation

- Matched all 215 literal Pine input defaults modeled by Python; zero mismatches remain.
- Fixed Evolved SMC and family discounts to lower only the agreeing side's threshold.
- Fixed LTF timing to preserve Pine's one-bar-offset helper result. The 5-minute tape still cannot supply the 2-minute LTF channel.
- Exposed per-side thresholds in telemetry.
- 27 unit tests passed and modified Python modules compiled.

## Measured 10-minute baseline

Settings: standard OHLC, TP1 13 points, stop 100 points, one contract, RTH entries, no TIDE.

| Window | Trades | Win rate | Trades/year | PF | Net | Max DD |
|---|---:|---:|---:|---:|---:|---:|
| Train, before 2025-10-01 UTC | 183 | 91.8% | 177.8 | 1.747 | $18,225 | $4,770 |
| Holdout, 2025-10-01 UTC onward | 173 | 89.6% | 179.1 | 1.686 | $16,080 | $3,900 |

This approaches requested frequency, but misses 95% accuracy and the 2.1 PF floor. Holdout Wilson 95% interval for accuracy is 84.15–93.32%.

The naive all-session variant increased volume but had negative train expectancy: train 420 trades at 81.2%, PF 0.844, DD $22,530; holdout 427 at 86.4%, PF 1.093, DD $10,565. Overnight context needs to guide RTH trades rather than simply opening the gate all night.

## Cached bracket screening

A 90-cell target/stop screen reused accepted baseline entries. These are screening estimates; changing brackets can change future entry eligibility. Every finalist requires full replay.

- TP1 20 / stop 150: holdout 90.17%, PF 2.167, DD $6,105; train 86.34%, PF 0.962, DD $14,630.
- TP1 18 / stop 150: holdout 90.75%, PF 2.193, DD $4,965; train 88.52%, PF 1.090, DD $8,690.
- TP1 13 / stop 150: holdout 91.91%, PF 2.092, DD $3,625; train 91.80%, PF 1.239, DD $7,770.
- TP1 15 / stop 100: train 90.71%, PF 1.714, DD $4,570; holdout 89.02%, PF 1.784, DD $3,510.
- No screened pair achieved PF >=2.1 on both halves.

Wide stops lift accuracy but leave much larger occasional losses. Accuracy alone would overstate quality.

## Cross-asset finding

Existing 20-minute screens cover eight assets (NQ, ES, YM, GC, SI, PL, PA, BTC), four chart timeframes, and six ATR target/stop combinations (192 cells total). The shared Icarus settings generally miss the requested frequency and risk targets; some very high PF rows have too few trades to support a conclusion. A separate short-window 1-minute cross-asset study should normalize exits by ATR/R, include contract costs, and label the recent window as stress-only.

## Next work

1. Extract and fingerprint standard 1-minute bars for all eight assets and chart variants.
2. Search other owner archives for longer 1-minute NQ coverage; don't synthesize a 1-minute tape from 5-minute OHLC.
3. Test 1m standard-OHLC entries with confirmed 10m/20m/60m Supertrend context. Separate overnight context from overnight execution; compare premarket cutoff at 08:30 ET.
4. Fully replay shortlist exits on 1m data and use 1-second data for a small exact-fill subset where available.
5. Revisit macro/event, breadth, volatility, dollar/rates, and cross-asset context using data available without paid TradingView features.
6. Keep raw proprietary data outside this public repo.