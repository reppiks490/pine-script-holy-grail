# Frozen NQ 1m candidate: multi-resolution exit audit

This replays the saved ATR14/factor3.5 1m candidate with the confirmed 20m HA gate, TP20, risk cap80, 360-minute spacing, 2 ticks adverse market slippage and $2.50 per side. It does not tune settings.

Across 16 RTH dates, the 1m model produced 16 trades: 15 targets and 1 stop exits. This is the same screened development sample.

## Exact time-based OHLC overlap

A date is counted only if every regular-session minute is covered and re-aggregates to the archived 1m OHLC; 10s/30s also require exactly six/two children per minute.

| Resolution | Fully verified RTH dates | Candidate trades | Outcome/fill matches | Exit time changed | Wins |
|---|---:|---:|---:|---:|---:|
| 30s | 8 | 8 | 8/8 | 4 | 8 |
| 10s | 3 | 3 | 3/3 | 3 | 3 |
| 1s | 1 | 1 | 1/1 | 1 | 1 |

The 30s run covers Sep 10–21 (eight complete RTH dates); the 10s run covers Sep 17, 18 and 21; the 1s run covers Sep 21 only. Lower-timeframe sequencing preserved each candidate trade's side, exit reason, fill price and PnL. It moved some recorded exit timestamps to the actual subbar time. This verifies level-touch order for these slices, not fills at the best tick.

## Tick-count bars

The prior 100-tick audit covers 13 RTH dates and 120 bracket-exit minutes. Fully contained 100-tick bars confirm 11 target exits; the remaining stop is unresolved by a contained 100-tick bar and retains its 1m stop. The common-window result is 11/12 wins, PF 12.414, net $3,995.

For the 1000-tick export, safe bars inside the exit minute corroborate 8/15 target touches. Other target exits and the stop have no contained bar that resolves the level, so the 1m outcome remains. The 1000-tick bars are sparse at one-minute resolution.

The separate 1-tick file has 672 close-only records over roughly five minutes on Sep 22 UTC, outside the RTH trade windows. It cannot verify RTH top/bottom fills.

## Interpretation

The higher-resolution OHLC exports corroborate target-level touches on their covered windows and resolve some within-minute exit timestamps. They do not provide a long independent sample, transaction-level fills, queue priority, live profitability, or TradingView broker-emulator parity. No performance claim should be generalized from these same-period slices.

Reproduce with `python -B nq_1m_multires_execution_audit.py`. The JSON contains all per-date OHLC coverage checks, per-trade exit comparisons, source SHA-256 hashes, and explicit unresolved cases.
