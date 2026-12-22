# Deep research handoff — 2026-12-22

## Decision

The closest measured PULSE profile to the requested trade rate and win rate is a **10-minute standard-OHLC chart profile**, not the 1-minute Supertrend rider:

- Fixed TP1 13 NQ points, stop 100 points, one NQ-equivalent contract
- Five-vote confluence threshold
- Cycle modifier off; session-structure-bias modifier off; TIDE off
- Four-hour minimum spacing between new entries
- Standard OHLC signal source, regular-session entry window, end-of-day flat
- Research costs: $2.50 commission per side and two ticks of adverse slippage

This profile is useful as the current benchmark, but it does **not** reach the requested profit factor of 9. It also falls slightly below PF 2.1 in the long historical holdout, and the separate recent-feed sample is unstable. No profile in this research establishes a 9:1 result or top-/bottom-tick execution.

This is a 10-minute PULSE benchmark, not the final requested 1-minute architecture. The displayed 10m/20m Heikin Ashi Supertrends in this PULSE source are context/plots only; they do not gate the measured entries. The separate 1-minute Supertrend rider below tests that architecture but has not met the performance targets.

## Search coverage

Across separate research grids, 3,090 configuration cells were screened: 1,298 causal basic-OHLC candidates across 11 asset/timeframe groups, 1,024 cross-asset ATR bracket cells, and 768 one-minute Supertrend-rider cells. In addition, 50 PULSE evolved parameter specs and 25 PULSE interaction profiles were swept on training data, followed by targeted gap, overnight-cutoff, HA-context, cooldown, and execution-resolution ablations. The grids use different signals and assumptions, so the cell counts are search coverage, not comparable trades. The work has not exhaustively crossed every interaction among the 200+ PULSE inputs.

Compact derived grids: [`basic_ohlc_1298_candidate_screen.csv`](../research/basic_ohlc_1298_candidate_screen.csv), [`cross_asset_1024_screen_compact.csv`](../research/cross_asset_1024_screen_compact.csv), and [`nq_1m_st_ride_768_grid_compact.csv`](../research/nq_1m_st_ride_768_grid_compact.csv). These rows contain parameter settings and aggregate train/holdout metrics, not raw bars.

## Strongest balanced measured candidate: PULSE 10m

The main historical tape contains 140,609 MNQ-labelled five-minute bars, 2024-09-20 through 2026-09-18. Bars were resampled into 10-minute standard-OHLC execution bars. Dollar results use $20 per point, so they are NQ-sized scaling on MNQ-labelled data, not literal MNQ cash P&L. The frozen chronological split is 2025-10-01 UTC. Each trade is one contract; exits are simulated with the stated commission and two-tick slippage, conservative stop-first collision handling, and lower-timeframe bar magnifier.

| Split | Trades | Win rate | 95% Wilson interval | Trades/year | Net | PF | Max drawdown |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 198 | 90.91% | 86.09–94.17% | 192.4 | +$15,240 | 1.501 | $3,520 |
| Holdout | 171 | 91.23% | 86.03–94.61% | 177.0 | +$20,535 | 2.067 | $3,645 |

The chronological holdout is above the 87% relaxed accuracy mark and inside the desired annual trade-count band. It misses 95% accuracy and PF 2.1 by a small margin on that split; PF over the combined periods is lower than the holdout PF. Average wins were about $254–$255 and average losses about $1,283–$1,691. One average loss therefore erases about five to seven average winners. The 100-point stop is much larger than the 13-point target, so the high win rate does not mean a 9:1 profit-to-loss ratio.

Because many configurations were explored against this same historical period, this chronological holdout is now a development holdout, not an untouched final test. The next legitimate validation requires a new data period, with the profile locked before its results are examined.

### Separate recent-feed stress sample

A separate Yahoo NQ five-minute feed covers 2026-10-12 through 2026-12-22. It is not continuous with the historical MNQ-labelled tape. The same five-vote/no-bias/no-cycle/TP13/SL100/four-hour profile generated 27 trades: 92.59% wins, PF 1.983, +$3,160, $3,215 drawdown, and approximately 2.6 trades/week. In the equal-trade split, 13 trades won 84.62%, PF was 0.872 and net was -$410; the later 14 trades all won. The recent result is therefore not stable enough to infer a live edge.

A separate recorded-CORE five-minute MNQ profile sharing the headline overrides (five-vote gate, no session/cycle bias, TP13/SL100, one contract) was run at MNQ's actual $2/point value. It also changed several active base inputs from the current PULSE Pine defaults (including RATE lengths, Market Profile, and OHLC flags), so it is not a pure timeframe ablation of the 10-minute candidate. It generated 410 trades overall, 88.05% wins, PF 0.972, -$217 net, and $1,919 drawdown. Its 208-trade holdout was 88.94%, PF 0.969, -$125 net and $986 drawdown after $2.50/side and two-tick costs. It is a negative result for that separate profile; see the profile-parity audit before comparing it to PULSE 10m.

A screened `conf=6, session bias=on, 180m gap` profile made 24/25 recent trades winners (96%, PF 5.10, +$4,920, $1,200 DD). That 25-trade run was selected after testing the same short recent tape; its historical holdout was only 91.45%, PF 2.06. It is a follow-up hypothesis, not the chosen profile or independent proof.

## One-minute Supertrend rider

This experiment directly follows the requested architecture: standard 1m OHLC drives confirmed 10-period/3-factor Supertrend flips, fills occur at the next contiguous 1m open, confirmed 10m/20m/60m Supertrend directions can gate entries, overnight context can be included through 08:30 ET, stops trail only after a completed bar, and positions flatten at the last RTH bar. A bar touching both stop and target is scored stop-first. Costs are $2.50 per side plus two ticks.

The user archive only provides 16 observed RTH dates (11 training, 5 holdout), so this is a short design screen, not long-run evidence. Across a 768-cell gate/target/risk grid, no setup reached 87% holdout accuracy and PF 2.1 in both splits. The best minimum-of-split-PF result was RTH-only 20m gate / TP15 / max initial risk60: train 45 trades, 75.56%, PF1.72, +$4,190; holdout 21 trades, 71.43%, PF1.49, +$1,465. Overnight+RTH context raised the 60m-gated TP13/risk80 holdout to 78.26% (23 trades, PF1.67, +$1,840), still short of the accuracy target and much too frequent.

Cooldowns made tiny holdout samples look stronger: the 240-minute cooldown produced 9/9 winners over five sessions, but training was 73.68% over 8.64 trades per five sessions. These 9 trades cannot establish 100% accuracy. A 60-minute cooldown gave 18 holdout trades, 88.89%, PF4.83, +$3,235 and $425 DD, but training accuracy was 71.79%, PF1.08, and the activity was far above 3–4 trades/week.

HA HTF context improved one short comparison modestly (RTH-only 20m gate, TP13/risk40: holdout 75%, PF1.43 vs standard context 71.43%, PF1.10), but still does not meet the target. The timing audit uses a conservative previous-completed-HTF mapping; exact TradingView boundary parity has not been confirmed in the Pine editor.

### Finer execution check

- On eight overlapping RTH sessions, all 30-second bars aggregated back to the 1-minute OHLC exactly. The baseline and 30-second replay both had 35 trades, 71.43% wins, +$315, PF1.052 and $2,805 DD; entries, exit prices, reasons and P&L were unchanged, while 14 exit timestamps became more precise.
- On one RTH session, all 390 one-minute OHLC bars matched the available one-second aggregation. Only 177 minutes had all 60 seconds. The 1s replay had the same three winning trades and +$765 as the 1m replay.
- These checks validate this tiny overlap's bar aggregation and exit timing. They do not support top-/bottom-tick fills or profitable long-run performance.

## Cross-asset and supplied-script checks

The broad screen evaluated 1,024 combinations across NQ, ES, YM, GC, SI, PL, PA and BTC, eight timeframes, and four ATR target/stop pairs. It was a screening profile with recorded overrides, not Pine defaults. Every out-of-sample cell had fewer than 30 trades; none is rankable. High PF cells such as YM 20m (six trades) and YM 1m (seven trades) are sparse outliers. A current-default replay on the short NQ/ES/YM 1m archive produced only 2, 2 and 4 trades respectively, far too few for calibration.

The supplied Mobius reversal script and Alpha Fade/Forecast resources were reviewed and modeled as hypotheses. No reliable incremental lift was measured. The Mobius pivot signal only confirms after right-side bars, so the pivot candle is not an executable signal-time fill. Alpha Fade's default holdout is not frozen and its probes differ from broker-emulator fills; Alpha Forecast mostly overlaps existing PULSE predictors. Both need locked, causal replay before integration.

## Data inventory and boundaries

- Historical futures bars available locally: MNQ-labelled 5m, 140,609 rows through 2026-09-18. The file named `mnq_5m_through_oct23.csv` is byte-identical and also ends September 18.
- Separate recent NQ Yahoo 5m tape: 13,528 rows, 2026-10-12 to 2026-12-22.
- User NQ standard 1m export: 22,068 rows, 2026-08-30 to 2026-09-22, with 16 RTH dates.
- Higher resolution archive: 30s covers about 8 RTH dates; 1s has one complete RTH date with only 177 full one-minute aggregates; 1000-tick covers about three months; 100-tick about 19 days; 1-tick about five minutes. These are chart bars, not full depth/order-book data.
- The native GitHub Actions artifact inspected contained no NQ/MNQ historical OHLC; the cached feed manifest had no futures roots selected. No full, paid exchange tick or order-book feed was available.

Raw CSVs remain local. Public repo artifacts are code, provenance, and derived aggregates only.

## Reproduction pointers

The repository contains the 1m Supertrend research runner and this summary. The full local PULSE replay harness and data remain in the shared workspace. The output files used for this handoff include:

- `nq_13x100_sessionbias_on_ablation.json`
- `nq_1m_supertrend_ride_results.json`
- `nq_1m_supertrend_frequency_screen.json`
- `nq_1m_supertrend_ha_gate_diagnostic.json`
- `nq_1m_supertrend_execution_resolution_ab.json`
- `cross_asset_atr_r_handoff_2026-12-22.md`
- `alpha_resources_audit_handoff.md`

Do not treat the 1m Supertrend screen or the recent Yahoo sample as annual validation. Continue only by locking a candidate before a genuinely new holdout and rerunning exact Python/Pine parity with realistic fees and fills.
