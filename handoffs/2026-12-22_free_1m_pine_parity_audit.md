# Free 1m Pine candidate audit — 2026-12-22

> **Historical pre-fix review.** This audit inspected the earlier Pine source (`af2565c4…`). The chart-session dependence was addressed by requesting the standard extended-session 1m series. The shortened-session mismatch was addressed for the observed 2026-09-07 date with a manual ET early-close schedule input; the script does not discover future exchange holidays or early closes automatically, so users must maintain this list. See [the cross-source follow-up](2026-12-22_cross_source_research_followup.md) for current behavior and static checks. TradingView compilation remains unverified.

## Result

The Pine file is compact and its confirmed higher-timeframe request pattern is non-repainting by construction: each `request.security` expression returns the previous completed Supertrend value, with `lookahead_on`. The script also checks for a standard 1-minute chart, uses ordinary chart OHLC for the 1-minute Supertrend, and queues entries for the next available bar open.

Two parity details need to be treated as release blockers for a faithful replay: the 1-minute chart itself must include extended-session bars to match the research tape, and the Pine file's fixed 16:00 close logic does not match the Python simulator's “last observed RTH bar” flattening on shortened sessions. The current 14,400-cell runner does match the Pine's saved defaults (ATR 14 / factor 3.5 / 20m HA / TP20 / 80pt cap / 360m gap); the older `icarus_free_1m_candidate_replay.py` does not. Its numbers must not be presented as a replay of the current default.

No TradingView compile was performed. The three local static tests pass, but they do not validate Pine compilation, security merge behavior, broker-emulator fills, or the saved default's full-trade ledger.

## Findings to resolve first

### 1. Make the 1-minute chart session explicit for parity — high priority

At lines 52–53, `ta.supertrend()` runs on the chart's bars. Only the 10m/20m/60m requests explicitly switch to the extended ticker at lines 43–50. The 1m grid runner consumes the 22,068-row NQ 1m export, which contains extended-session data, and calculates Supertrend through those bars before allowing only RTH entries. If a user applies the Pine script to a regular-session-only chart, its 1m ATR and direction state will differ from the research result even though its HTF context still includes ETH.

Either document and enforce “standard candle chart with extended session enabled” as a required setup, or move the 1m Supertrend calculation to a standard-OHLC extended-session ticker and validate its merge against the chart export. `chart.is_standard` checks candle style, not whether the chart session contains overnight bars.

### 2. Align early-close/session-end flattening — high priority

Lines 58–62 define RTH as fixed weekdays 09:30–16:00 ET; lines 161–170 flatten only on the bar closing at/after 16:00. This leaves a position open on a shortened session whose final bar is before 16:00. In contrast, the research simulator closes at the last observed RTH bar of each date (see `research/nq_1m_supertrend_ride_research.py:456–465`). The research source has a 210-bar shortened date within its 16-session sample, so this is not merely theoretical. With ETH data present, the Pine position can remain exposed after that session's close and be managed/traded differently from the replay.

In this tape, 2026-09-07 has only 210 RTH-window bars, from 09:30 through 12:59 ET. Use an exchange/session-aware close rule that handles early closes, or add explicit shortened-session handling and replay it. Until then, Pine and Python trade ledgers are not fully equivalent around those dates.

### 3. Keep the old replay runner clearly labeled as a different baseline — high priority

The current Pine defaults at lines 27–34 are ATR 14, factor 3.5, TP20, max initial risk 80, 360-minute spacing, and a 20m HA gate. `research/icarus_1m_st_mtf_grid.py` uses a 14,400-case screen, same length/factor across 1m and requested HTFs, and includes this exact default combination. Its summarized pooled result is 15/16 wins (93.75%), PF 16.93, +$5,575, $350 trade-close DD; the chronological 11-session training slice is 10/11 (90.91%), and the five-session later slice is 5/5. This was a development-selected row and is not long-run or untouched OOS evidence.

By contrast, `research/icarus_free_1m_candidate_replay.py` imports `BASE_ST_LENGTH=10`, `BASE_ST_FACTOR=3.0`, uses only a 60m standard gate for its replay controls, and states that 10m/20m HA are display-only. Its JSON candidate description is the older baseline, not the current Pine default. Keep its 83.33% / PF 1.568 baseline separate; do not use it as Pine parity evidence.

### 4. Treat `maxInitialRiskPts` as a modeled distance cap, not a hard realized-loss guarantee

The 80-point setting sizes the initial stop relative to the expected/actual fill, but gaps, adverse execution, stop slippage, order cancellation around reversals, and session boundaries can exceed the configured distance (lines 88–92, 108–120, 134–159). It does not cap account drawdown. On a blocked opposite flip, the script cancels working orders and queues a market close (lines 151–159), leaving the exit dependent on the next available fill; during an allowed reversal it replaces the bracket with a reversing market order. These mechanics must be included in any risk claim.

## Mechanics checked

- **Higher-timeframe lookahead:** lines 37–50 use `[1]` inside the requested timeframe and `lookahead_on`, the conventional confirmed-HTF pattern. No obvious HTF lookahead leak is present. This still needs TradingView replay confirmation with the actual symbol/session.
- **Regular OHLC entries:** `chart.is_standard` is required at line 53; the 1m signal comes from chart OHLC. `fill_orders_on_standard_ohlc=true` does not make Heikin Ashi entry signals regular; the chart guard is what enforces standard chart type.
- **Signal and fill timing:** confirmed flips are detected at bar close (line 65) and market orders use next-open behavior (`process_orders_on_close=false`, line 12). The BUY/SELL markers at lines 202–203 mark submission, not fill; the inline alert text at lines 205–206 correctly tells the operator to use strategy order-fill alerts.
- **Initial and later brackets:** the initial relative `loss`/`profit` bracket is submitted with entry (lines 143–150), then recalculated from `strategy.position_avg_price` after the fill is observed (lines 108–120). The later Supertrend stop is only updated from a completed bar for the next bar (lines 172–188). With `calc_on_order_fills=false`, there is no immediate Pine recalculation on fill; the first-bar protection depends on the initially submitted relative bracket and TradingView's emulator.
- **Intrabar ambiguity:** no Bar Magnifier or lower-timeframe execution data is configured. A 1m bar touching both target and stop cannot prove which filled first. `backtest_fill_limits_assumption=0` also permits a limit fill at the exact touch in the emulator; OHLC touch is not proof of queue position or top/bottom tick execution.
- **Same-day spacing:** `lastEntryTs` is set to the signal close (line 140); for a contiguous 1m next-open fill, that timestamp equals the next bar's open and matches the simulator's cooldown convention. It blocks any new entry or reversal until the configured elapsed minutes pass.
- **TradingView plan fit:** source footprint is three unique `request.security` calls and eight plot/marker calls, with no arrays, loops, or lower-timeframe requests. This is computationally small. Free-plan loaded history is still too short for annual trade-count validation on a 1m chart; exact current plan bars/alert entitlements were not independently verified here.

## Verification run

Ran `python -m unittest research/test_free_pine_candidate_static.py -v` in the Pine repo: all three static checks passed (order-fill messages, stale-bracket suppression on allowed reversal, and extended-session HTF ticker selection). This is source-text checking only.

No Pine compiler or TradingView strategy tester was available in this audit, so syntax and broker-emulator behavior remain unverified. The report and JSON record source hashes and the test outcome.

## Reproduction/source files

- Pine: `pine/icarus_free_1m_supertrend_candidate.pine`
- Matching current-default grid runner: `research/icarus_1m_st_mtf_grid.py`
- Grid summary: `research/icarus_1m_st_mtf_grid_14400_summary.json`
- Older, non-matching baseline runner: `research/icarus_free_1m_candidate_replay.py`
- Older, non-matching baseline result: `research/icarus_free_1m_candidate_results.json`
- Static checks: `research/test_free_pine_candidate_static.py`
