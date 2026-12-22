# Free-plan 1m candidate and 14,400-setting screen — 2026-12-22

## Decision snapshot

No tested 1m setup currently meets the full target of at least 92% wins, three trades per five sessions, and PF 9 in both train and later data. The compact strategy is suitable for a TradingView Free-plan compile/visual check, but the replay says **do not treat it as a validated money-making setup**.

The expanded screen tested 14,400 combinations on a short 16-session NQ sample. Twenty settings cleared the numeric target in the combined sample, but none cleared it in both train and later slices. The parameter search itself consumed the five-session later slice, so that slice is now development data, not a fresh final test.

## Compact Pine candidate

File: `pine/ICARUS_Free_1m_ST_ScreenedCandidate.pine`

- Runs on a standard 1-minute NQ chart. Entry and exit prices use regular OHLC.
- A confirmed 1-minute Supertrend flip queues a market entry for the next open. The entry gate is selectable: none, 10m HA, 20m HA, 10m+20m HA, 60m standard, or those HA gates combined with 60m standard. The saved default now selects the exact 20m-HA pooled screen leader below.
- Confirmed 10-minute and 20-minute Heikin Ashi Supertrends are plotted as context and are available to the selectable entry gate.
- The saved lead preset uses a 20-point NQ target (the input minimum is 13). Initial risk is capped at 80 points; a completed 1-minute Supertrend can trail the stop. RTH entries and close flattening are enabled.
- Default entry spacing is 360 minutes. On this 6.5-hour RTH session, this permits at most two entries, with any pair at least six hours apart.
- One contract, $2.50 per-side commission and two ticks of adverse market slippage are modeled.
- Footprint: three `request.security` calls, eight plot/marker outputs, and no loops or lower-timeframe requests. The current Pine source forces extended-session HTF context and uses strategy order-fill alert messages; the earlier `alertcondition()` description is superseded by the [current execution audit](2026-12-22_free_1m_candidate_execution_audit.md).

The Pine source has not been compiled in TradingView. A Python replay is not proof of Pine's `request.security` merge or broker-emulator parity.

## Prior 60m-standard baseline replay

Source is the user's standard NQ 1-minute chart export plus its native 60-minute chart export. The 1-minute file contains 22,068 bars, 16 observed RTH sessions, and ends 2026-09-22. The chronological split is 11 train sessions and five later sessions.

| Window | Trades | Wins | Win rate | Trades / 5 sessions | Net | PF | Max trade-close DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 12 | 9 | 75.00% | 5.45 | -$145 | 0.941 | $1,890 |
| Later five sessions | 6 | 6 | 100.00% | 6.00 | +$1,530 | Undefined | $0 |
| All | 18 | 15 | 83.33% | 5.63 | +$1,385 | 1.568 | $1,890 |

The average win was $255 and the average loss was $813. The train expectancy was -$12.08/trade. On all 16 sessions, fixed-$100,000 annualized daily-return proxies were Sharpe 2.41, Sortino 2.79 and Calmar 12.80; train values were negative. These proxies are unstable on 16 sessions and do not override the poor training result. The later six-win PF is undefined because it contains no losses; it is not evidence of PF 9.

These metrics are the former 10/3.0/13-point/80-point/60m-standard settings, retained as the control. They do not describe the newly saved 20m-HA preset; that exact preset is the 14,400-grid lead below.

## 4,800-combination screen

Reproducible search file: `research/icarus_1m_st_grid.py`

Grid file: `research/icarus_1m_st_grid_4800.csv.gz` (gzip-compressed full CSV; unpack with `gzip -dc research/icarus_1m_st_grid_4800.csv.gz`). Summary: `research/icarus_1m_st_grid_4800_summary.json`.

Dimensions: 5 Supertrend ATR lengths (5, 7, 10, 14, 20) × 6 factors (1.5–4.0) × 2 gate choices (none / confirmed 60-minute standard) × 5 targets (13, 15, 20, 25, 30 points) × 4 risk caps (40, 60, 80, 100 points) × 4 spacing values (0, 240, 360, 480 minutes). Every run used the same 11/5 session split, $2.50 commission per side, two ticks of adverse market slippage, one NQ contract and stop-first same-bar handling.

| Selected screen leader | Train | Later five sessions |
|---|---|---|
| Best train PF among rows with at least 10 train and 5 later trades: ST 10/3.5, no 60m gate, TP20, risk80, 480m gap | 10/11 wins, 90.91%, PF 11.97, +$3,620, DD $330 | 2/5 wins, 40.00%, PF 0.391, -$1,230, DD $1,230 |
| Best later PF among the same minimum-count rows: ST 5/3.0, 60m gate, TP20, risk60, 240m gap | 7/17 wins, 41.18%, PF 0.407, -$4,030, DD $4,030 | 6/7 wins, 85.71%, PF 31.21, +$2,115, DD $70 |

The apparent PF leaders reverse sharply between the two slices. This is the pattern expected from selection on a tiny sample, not a stable edge. The screen covered these six parameter axes; it is not a search across every input in the large PULSE script.

## Expanded 14,400-combination Heikin Ashi gate screen

Runner: `research/icarus_1m_st_mtf_grid.py`. Full output: `research/icarus_1m_st_mtf_grid_14400.csv.gz`; summary: `research/icarus_1m_st_mtf_grid_14400_summary.json`.

The screen tested the same five ATR lengths, six factors, five target sizes and four risk caps, plus eight gate sets (none, 10m HA, 20m HA, 10m+20m HA, 60m standard, 10m HA+60m, 20m HA+60m, and 10m+20m HA+60m) and three gaps (240, 360 and 480 minutes). The same costs and chronological 11/5 session split were used. A control run exactly reproduced the baseline 18 trades, 83.33% wins and PF 1.568.

The strongest combined-sample row was the 20m HA-only gate with Supertrend ATR 14/factor 3.5, TP20, risk cap80 and 360-minute spacing:

| Window | Trades / wins | Win rate (Wilson 95% lower bound) | PF | Net | Max DD | Trades / 5 sessions |
|---|---:|---:|---:|---:|---:|---:|
| All 16 sessions | 16 / 15 | 93.75% (71.67%) | 16.93 | +$5,575 | $350 | 5.00 |
| Train, 11 sessions | 11 / 10 | 90.91% (62.26%) | 11.29 | +$3,600 | $350 | 5.00 |
| Later five sessions | 5 / 5 | 100.00% (56.55%) | Undefined | +$1,975 | $0 | 5.00 |

This is a promising configuration to inspect in TradingView, not a qualified winner: training misses 92%, the five-trade later slice cannot establish high accuracy, and its PF is undefined. Its observed calendar-week counts are 5/5/5/1; the final count is a single Monday because the tape ends 2026-09-21. The sample does not establish a true minimum of three trades in every week. Twenty configurations meet 92% / 3-per-five-sessions / PF9 on all 16 sessions, but none pass those targets in both train and later slices. The highest later-slice PF example is 4/5 wins at PF34; its training slice is 4/11 wins, PF0.358 and -$4,270. That is a direct warning against selecting on the five later sessions.

Context timing check: the native 20m HA export matches the 1m-built 20m HA series on all 1,073 fully comparable bars after skipping the 30-bar HA initialization window and excluding one unfinished terminal 20m candle. No native 10m time-bar export was found, so 10m HA is reconstructed from the user's 1m regular OHLC. Pine's own 10m/20m request merge still needs a TradingView compile/replay check.

## Higher-timeframe and recent-data context

Separate research should not be mixed with the 1-minute candidate:

- The 10-minute standard-OHLC PULSE profile tested on the longer MNQ 5-minute archive produced 198 train trades at 90.91% / PF 1.501 and 171 development-holdout trades at 91.23% / PF 2.067. Pace was 3.69 and 3.39 trades per five sessions. It is near the older practical PF range, but misses 92% and PF 9; that holdout was reused during screening.
- A more recent 10-minute PULSE check from 2026-10-12 through 2026-12-22 has 23 trades at 95.65% / PF 4.675 and 2.27 per week. First half was 10/11 (90.91%, PF 2.125); second half 12/12. It misses the three-per-week and PF 9 targets, and the 23-trade sample has a wide 95% Wilson interval (79.01–99.23%).
- The distinct TP8 recent replay recorded 34 trades, 94.12%, PF 1.543 and 3.36/week, but the target was 8 points, below the user's 13-point minimum, with average win $155 against average loss $1,607.50. It is not a valid substitute for the 13-point objective.
- Prior cross-asset OHLC sweep: 1,024 asset/timeframe/bracket cells across NQ, ES, YM, GC, SI, PL, PA and BTC. None had 30 OOS trades; the few large PF values were sparse, and full replay often removed them.

## Execution precision and source discovery

The 30-second, 10-second and 1-second exports cover 8, 3 and 1 fully matched RTH sessions. They changed some target timestamps but not the target PnL. The individual-tick export covers about five minutes outside the scored RTH window; the 100/1,000-tick exports are aggregated bars. The available tape cannot establish top-tick/bottom-tick fills, queue priority, or long-run fill quality.

The public Blackbox repository contains level/anchor geometry and a failed 16-extreme benchmark, not a validated entry/exit edge. The accessible public f4d3 clips are not the private f4de Discord math. No source-backed Kolos formula was found. The private Discord material is not available through the connected tools. No provider budget or live brokerage action was used.

The earlier six-stock breadth filter has now been reproduced against the pinned BATS 5-minute CSV members from the user's `multi-level-csv` commit. The prior summary reported 3-of-6 at 15/15 and 4-of-6 at 14/15 with PF 10.66. Those figures are not reproduced by the pinned replay below; the original code/result artifact was not retained, so treat the earlier values as unverified rather than as a point-for-point rerun. With the specified latest-completed-5m vote at each NQ signal close, 3-of-6 produced 17 trades, 14 wins (82.4%, Wilson 95% 59.0–93.8%), PF 1.463, +$1,130 and $1,890 max trade-close DD. Train was 9/12 (75.0%, PF 0.941); the five later-session trades were all wins, but their Wilson lower bound is only 56.6%. The 4-of-6 gate produced 11/15 wins (73.3%), PF 0.998 and -$5 overall. Exact sources, member hashes, per-event votes and weekly counts are in `research/nq_1m_bats_breadth_audit_results.json` and the [six-stock audit](handoffs/2026-12-22_nq_1m_bats_breadth_audit.md). This filter does not qualify as a performance improvement.

## TradingView Free fit

TradingView Free has one chart tab, two script slots, 5,000 chart bars, a 0.5-second calculation budget, no Deep Backtesting/CSV trade export/Bar Magnifier and no persistent technical alerts. With overnight 1-minute bars, 5,000 bars cover roughly 3–4 sessions, which cannot validate 160–200 trades/year. This lean Pine file has three unique higher-timeframe requests and eight plot/marker outputs, under the published static limits; actual compilation and runtime still need to be checked in TradingView.

## Files and reproduction

- Pine: `pine/ICARUS_Free_1m_ST_ScreenedCandidate.pine`
- Baseline replay runner: `research/icarus_free_1m_candidate_replay.py`
- Baseline result: `research/icarus_free_1m_candidate_results.json`
- Grid runner: `research/icarus_1m_st_grid.py`
- Full grid: `research/icarus_1m_st_grid_4800.csv.gz`
- Grid summary: `research/icarus_1m_st_grid_4800_summary.json`
- Expanded 10m/20m HA gate runner: `research/icarus_1m_st_mtf_grid.py`
- Expanded grid: `research/icarus_1m_st_mtf_grid_14400.csv.gz`
- Expanded grid summary: `research/icarus_1m_st_mtf_grid_14400_summary.json`
- Six-stock replay/audit: `research/nq_1m_bats_breadth_audit.py`, `research/nq_1m_bats_breadth_audit_results.json`, and `handoffs/2026-12-22_nq_1m_bats_breadth_audit.md`
- Baseline simulator dependency: `research/nq_1m_supertrend_ride_research.py`

Both Python runners expect the two NQ exports under `/workspace/user_nq_chart_exports/`; the CSV tapes are not copied to this public repository.
