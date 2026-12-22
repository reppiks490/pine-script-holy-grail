# Frozen 1m NQ risk-cap and Globex update — 2026-12-22

## Scope

This is a fixed-signal sensitivity check, not another parameter-selection pass. The entry model remained standard 1m Supertrend(14, 3.5), causal 20m Heikin-Ashi Supertrend(14, 3.5), 360-minute minimum spacing, RTH-only entries, one NQ contract, $2.50 commission per side, two ticks adverse market-side slippage, stop-first same-minute ambiguity, and end-of-session flattening. TP and initial risk cap were varied only to assess the payoff tail. A separately predeclared overnight gate required the 18:00 ET Globex open-to-08:30 ET close direction to agree with the signal.

The December base row was asserted against the separately saved six-trade Yahoo replay before the sensitivity outputs were written. The September candidate already participated in the 14,400-setting screen; it is development evidence.

## 20-point target: stop-cap sensitivity

| Source | Gate | Risk cap | Trades / wins | Win rate | PF | Net | Max trade-close DD | Trades / five sessions |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Sep NQ1! (16 RTH sessions) | 20m HA | 20 pt | 16 / 9 | 56.25% | 1.224 | +$650 | $910 | 5.00 |
| Sep NQ1! | 20m HA | 40 pt | 16 / 12 | 75.00% | 1.696 | +$1,945 | $1,165 | 5.00 |
| Sep NQ1! | 20m HA | 80 pt | 16 / 15 | 93.75% | 16.929 | +$5,575 | $350 | 5.00 |
| Sep NQ1! | 20m HA + Globex | 40 pt | 11 / 9 | 81.82% | 2.181 | +$1,925 | $815 | 3.44 |
| Sep NQ1! | 20m HA + Globex | 80 pt | 11 / 11 | 100.00% | undefined | +$4,345 | $0 | 3.44 |
| Dec Yahoo NQ=F (6 RTH sessions) | 20m HA | 20 pt | 6 / 5 | 83.33% | 4.759 | +$1,560 | $415 | 5.00 |
| Dec Yahoo NQ=F | 20m HA | 40 pt | 6 / 5 | 83.33% | 2.423 | +$1,160 | $815 | 5.00 |
| Dec Yahoo NQ=F | 20m HA | 80 pt | 6 / 5 | 83.33% | 1.223 | +$360 | $1,615 | 5.00 |
| Dec Yahoo NQ=F | 20m HA + Globex | 20–80 pt | 3 / 3 | 100.00% | undefined | +$1,185 | $0 | 2.50 |

The 20-point cap cuts recent-sample close drawdown substantially but does not improve win rate, and it drops September accuracy from 93.75% to 56.25%. This is not a stable improvement. The 80-point setting that looked strongest in September is the same setting whose single December loss cost $1,615 after fees and slippage.

The confidence bounds are wide: September's 15/16 baseline wins have a Wilson 95% interval of 71.7–98.9%; December's 5/6 wins have 43.6–97.0%; the filtered 3/3 December trades have 43.9–100%. Those samples do not support a 92% long-run accuracy claim.

## 13-point target check

At the 80-point cap, the September 20m-HA-only row is 15/16 (93.75%), PF 10.929, +$3,475, and $350 max trade-close drawdown. On the recent Yahoo tape, the same row is 5/6 (83.33%), PF 0.789, -$340, and $1,615 drawdown. Tightening the cap to 20 points changes the recent Yahoo row to 5/6, PF 3.072, +$860, and $415 drawdown, while September is only 11/16 (68.75%), PF 1.352. The apparent stop improvement does not transfer across these two short samples.

## Overnight gate result

The exact-boundary Globex-direction gate produced 11/11 winners on the September development tape, but only four of five later sessions had any accepted trade. It produced three winners on the recent Yahoo tape, with complete context available on only three of six sessions. The weekly proxy was 3 trades across W51's five sessions and 0 across W52's one completed session. PF is undefined in each all-win sample; that does not establish a PF of 9 or stable accuracy. Missing start bars block sessions rather than imputing a direction.

## Source and fill limits

- September input: `/workspace/user_nq_chart_exports/NQ1!_1_3.csv`, 22,068 rows, 16 RTH sessions, SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`.
- December input: Yahoo Finance Chart API `NQ=F`, 1m; 8,298 rows from Dec 14 through Dec 22 premarket, SHA-256 `0dfa8911343390c89ea82b1e904981b4f5118519ac6a9b878bfe61a7c30d9ed0`. Yahoo's front-expiry construction is not NQ1!'s volume-roll series.
- Close drawdown is marked at trade closes; it does not measure intratrade excursion or margin exposure.
- 1m OHLC cannot establish queue priority or exact top/bottom-tick fills. Stops may gap or slip beyond their nominal cap.
- Pine was not compiled in TradingView. Browser setup failed before Pine Editor opened; no emulator-parity claim is made.
- Private f4de/Kolos Discord content was not accessible through the connected sources. No unverified formula from those communities was added.

## Decision and next validation

No Pine default changed: the stop cap and Globex filter do not generalize across the available short samples. The existing Pine file remains a compact research candidate, not a qualified winner. The next score-changing work is a continuous, source-identified multi-month standard-candle 1m tape with complete overnight bars, followed by a locked forward replay and native TradingView compile/emulator parity. Existing raw user bars stay local; this report contains derived metrics only.

Reproduction:

```bash
python /workspace/risk_cap_sensitivity.py
```

Machine-readable output: [`risk_cap_sensitivity_20261222.json`](../research/risk_cap_sensitivity_20261222.json). Runner: [`risk_cap_sensitivity_20261222.py`](../research/risk_cap_sensitivity_20261222.py). The underlying frozen replays are [`2026-12-22_nq_yahoo_1m_fixed_replay.md`](2026-12-22_nq_yahoo_1m_fixed_replay.md) and [`2026-12-22_nq_yahoo_1m_globex_filter.md`](2026-12-22_nq_yahoo_1m_globex_filter.md).
