# GitHub research handoff: ORB with confirmed HA trend context

## Candidate found

The distinct public-source mechanism is a New York opening-range breakout: accumulate the first **5 or 15 RTH minutes**, then take the first 1-minute close outside the range, at most once per day. The source stops at the other side of the range or its midpoint and targets multiples of that risk. It supports a last-entry cutoff; the source default is noon ET. This uses standard 1-minute candles for the trigger and can use confirmed 10-minute / 20-minute HA Supertrend as a direction gate. It is fundamentally different from entering on a 1-minute Supertrend flip.

**Pinned source:** [`TradingSignalBot/tradingview-strategies`, `indicators/opening-range-breakout.pine`](https://github.com/TradingSignalBot/tradingview-strategies/blob/431040f88dd5f42aca041a64ab49ef06bfc3324b/indicators/opening-range-breakout.pine), commit `431040f88dd5f42aca041a64ab49ef06bfc3324b`, GitHub blob SHA `b15c048349541b5986ad05359f7172eb7bd2c33d`. Source lines 4–9 summarize the first-close/one-signal rule; lines 302–307 define the range, cutoff and stop choices; lines 358–419 build the range and emit the first breakout. Header identifies MIT. The README at the same commit lists this Pine file with 5-minute default chart candles. This is an indicator with drawn signals and alerts, not a Strategy Tester backtest; it supplies no verified win-rate evidence.

## Fixed replay protocol

- Source rule: 09:30 ET range, 5m and default 15m variants, first close beyond an edge, one first breakout per day, no signal at/after noon ET.
- Test objective: 13-point gross target from the actual entry fill; stop at the opposite range edge by default. The source-supported midpoint stop and 20/40/80-point risk caps were included as risk sensitivity checks.
- Entries: next 1m open, 2 ticks adverse slippage. Market stop exits also take 2 ticks adverse slippage; limit target gets no slippage. $2.50 commission per side; NQ point value $20. Stop is assumed first if 1m OHLC touches both stop and target. Flatten on the last observed RTH bar.
- HA gate: use the latest fully closed 10m/20m HA Supertrend(14, 3.5), matching the shared current NQ candidate parameters. Gate is read as-of the breakout candle’s opening time, so a just-forming HTF bar cannot leak into the signal. Test source “first break only” semantics: if that first range break fails the gate, there is no later same-day attempt.
- HTF context scope: 18:00–08:30 ET plus RTH. 08:30–09:30 is excluded to match the existing local overnight-context study convention; confirm that convention against the actual intended chart before porting.
- Reproducible runner: [`orb_ha_replay.py`](../research/orb_ha_replay.py). Results: [`orb_ha_replay_20261222.json`](../research/orb_ha_replay_20261222.json).

## Replay results

The user NQ1! 1m tape is a development sample with only 16 RTH sessions. The most attractive row was the 15m range + 20m HA gate, but its payoff is heavily skewed and the evidence is far too small to qualify it.

| Configuration | Tape | Trades | Wins | Win rate | PF | Net | Max close DD | Initial stop risk | Frequency |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m ORB, opposite-edge stop, 20m HA ST gate | User NQ1! development | 12 | 11 | 91.67% | 1.558 | +$1,005 | $1,800 | median 96.5 pt; max 220.5 pt | 3.75 / 5 RTH days |
| Same, plus 10m HA ST alignment | User NQ1! development | 8 | 8 | 100% | undefined | +$2,040 | $0 | median 134.5 pt; max 220.5 pt | 2.50 / 5 RTH days |
| 5m ORB, opposite-edge stop, 20m HA ST gate | User NQ1! development | 9 | 9 | 100% | undefined | +$2,295 | $0 | median 63.25 pt; max 119.5 pt | 2.81 / 5 RTH days |
| 15m ORB, opposite-edge stop, 20m HA gate, risk capped at 40pt | User NQ1! development | 12 | 7 | 58.33% | 0.438 | -$2,290 | $2,800 | 40 pt | 3.75 / 5 RTH days |
| 15m ORB, opposite-edge stop, 20m HA ST gate | Later Yahoo NQ=F check | 2 | 2 | 100% | undefined | +$510 | $0 | median 211 pt | 1.67 / 5 RTH days |

On the development row, each winning trade nets $255 (12.75 points after commission) while the one stopped trade loses $1,800. The gross target-to-median-risk ratio is only 0.135R; the observed accuracy is barely above the ~87.6% break-even win rate implied by this payoff. Its Wilson 95% interval is 64.6–98.5%. The 8/8 dual-gate interval is 67.6–100%. The 2/2 Yahoo interval is 34.2–100%. Zero observed drawdown in 8 trades is not evidence of low drawdown.

The small later Yahoo tape does not corroborate the required frequency: it has 2 trades in the only fully observed five-session week and 0 in the one-session partial week. It is a different feed/contract construction, and it lacks the full 18:00 Globex warm-up (the file begins at midnight ET), so it is **not** a clean same-contract locked holdout. No true holdout was reserved: the September range/stop alternatives and this later check were all inspected during this exploration.

## Decision

Treat ORB as a **rejected as-is alternate**, not a ready candidate. The 15m + 20m gate superficially reaches the minimum accuracy/frequency on the small development tape, but it misses the requested PF floor, has large NQ stop risk, and fails the later-feed frequency check. Tightening risk to 40 points sharply lowers the development hit rate. The dual 10m/20m gate improves the small-sample hit rate but drops below the 3-trade weekly minimum. No row simultaneously demonstrates accuracy, frequency, risk control and a trustworthy sample. The one credible contribution is a cheap, testable range-breakout hypothesis for further parent review, not a performance claim.

The core logic is small enough for a Free-plan Pine study: OR accumulation on the 1m chart plus two confirmed HTF `request.security` directions, a few signal/level plots, and no lower-timeframe requests. Native TradingView compilation/emulator parity was not checked. 1m OHLC cannot prove exact queue fills or top/bottom-tick execution.

## Data and artifact provenance

- Development data: `/workspace/user_nq_chart_exports/NQ1!_1_3.csv`, 22,068 rows, 16 RTH sessions, SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`.
- Later check: `/workspace/nq_yahoo_NQF_1m_2026-12-14_to_latest.csv`, 8,298 rows, 6 RTH sessions, SHA-256 `0dfa8911343390c89ea82b1e904981b4f5118519ac6a9b878bfe61a7c30d9ed0`.
- Runner SHA-256: `b2e41e265c4f10d80235a05590fb9db0b98bf7afe0d635f0e9eb244ffa3866ba`.
- Result JSON SHA-256: `0739b3075f30deec38a9c90424c80d1b171edae93ccd9cc12207ecc59ecb95f6`.
- No Pine repository or remote GitHub repository was changed.
