# Pine Script Holy Grail — Research Workshop

This repository is the shared handoff for a standard-OHLC NQ scalp strategy with confirmed higher-timeframe Supertrend context. Pine is the deployment target; Python and archived bars are the research harness.

## Trading objective

- Execute on standard OHLC, with the main design goal of 1-minute entries guided by confirmed 10-minute and 20-minute Heikin Ashi Supertrends and higher-timeframe direction.
- Include overnight movement into the 08:30 ET premarket as context, while testing overnight context separately from overnight execution.
- Reach 160–200 completed trades/year, at least 13 NQ points on the target leg, high long-run accuracy, low drawdown, and a strong payoff distribution.
- The practical PF range previously stated was 2.1–3.7; the latest 9:1 profit-to-loss request is recorded as a more demanding PF≈9 stretch goal.
- Treat every target as unmet until it survives realistic costs and a locked, untouched forward holdout.

## Current evidence (2026-12-22)

The 10-minute PULSE standard-OHLC profile with TP1 13, a five-vote gate, 0.5 ATR chase limit, and 240-minute spacing was replayed on the two-year MNQ 5m tape with the current Evolved-capable Python port. The 5m export records close timestamps; the replay shifts them back five minutes before building 10m bars and uses the source 5m candles for bracket magnification. With $2.50 commission per side and two ticks of slippage per side, the 100-point stop version returned 344 trades, 85.76% wins, PF 0.951, -$3,850 net, and $13,270 max drawdown. Its average pace was 3.30 trades/week, but 28 observed weeks had fewer than three trades. Across 20/40/60/80/100-point stop caps, no setting was net profitable over the full period or later split. The previous manual stop table was superseded after an audit found its four-hour entry gap was never applied and its context used EMA/PERCENTRANK rather than the PULSE Supertrend/DMI context.

The later Yahoo NQ=F check for the frozen 10-minute TP13 finalist returned 27 trades, 92.59% wins (Wilson 95% interval 76.63–97.94%), PF 1.983, +$3,160, and $2,015 drawdown over 11 weeks: 2.67 trades/week, with four weeks below three. It misses the pace and PF goals and remains a small sample.

The separate compact 1-minute Supertrend candidate uses standard OHLC entries and confirmed 10m/20m Heikin Ashi context. Its screened 16-session user tape returned 15/16 wins and PF 16.93; the separate six-session Yahoo tape returned 5/6 wins and PF 1.223. These short, conflicting windows do not establish a long-run edge. The latest Pine explicitly requests extended-session standard 1m, 10m, 20m, and 60m context regardless of chart session. It blocks entries and flattens at a configured ET close; the parser rejects malformed dates, uses the earlier time for duplicate dates, and includes the observed 2026-09-07 13:00 close. Users must maintain future early-close dates. It blocks new entries one minute before close and cancels orders unconditionally at the close; a multi-minute chart gap spanning the boundary can still delay the next calculation. It carries actual entry-fill alert messages and suppresses stale brackets during allowed reversals. Seven static checks pass; TradingView compilation and broker-emulator parity remain unverified. A 100-tick OHLC audit matched the 1m replay on 12 trades (11 wins, PF 12.414, +$3,995, $350 drawdown) over 13 RTH dates. The 100-tick file corroborates the 11 target touches but is from the same development period, not a new holdout. A separate two-year 5m MNQ proxy using the same frozen rules lost $5,970 at PF 0.928 and 75.68% wins, averaging 2.49 trades/week. A conditional NQ 1,000-tick check changed one of five disputed exits but the proxy remained negative at PF 0.952 and -$3,960; NQ bars do not prove MNQ fill order. This cannot validate the 1m NQ candidate.

See the [current Pine execution audit](handoffs/2026-12-22_free_1m_candidate_execution_audit.md), [100-tick runner](research/nq_1m_100tick_exit_audit.py), [aggregate](research/nq_1m_100tick_exit_audit.json), [static checks](research/test_free_pine_candidate_static.py), [5m proxy handoff](handoffs/2026-12-22_mnq_5m_supertrend_locked_proxy.md), and [1,000-tick collision audit](handoffs/2026-12-22_mnq_5m_nq1000tick_collision_audit.md). Overnight context through 08:30 ET made only a small difference to the two-year PULSE profile (85.80% / PF 0.955 / -$3,595, versus 85.76% / PF 0.951 / -$3,850 with a 09:30 cutoff).

No script has been compiled in TradingView in this session. Neither the PULSE candidate nor the compact 1m rider meets the requested accuracy, payoff, drawdown, and risk-ratio goals together; neither is promoted as profitable.

Replay artifacts: [corrected full-tape runner](research/pulse_stop_cap_current_engine_replay.py), [stop-cap aggregate](research/pulse_stop_cap_current_engine_replay_2026-12-22_summary.json), [HTF alignment runner](research/pulse_htf_alignment_current_engine_replay.py), [HTF aggregate](research/pulse_htf_alignment_current_engine_replay_2026-12-22_summary.json), [later-feed finalist runner](research/pulse_finalists_yahoo_recent_replay.py), and [later-feed aggregate](research/pulse_finalists_yahoo_recent_2026-12-22_summary.json). The full explanation is in the [PULSE correction handoff](handoffs/2026-12-22_pulse_timestamp_gap_correction.md).

## Research coverage

Research spans include a 14,400-setting 1m Supertrend / HA gate screen on 16 RTH sessions, a 1,024-cell cross-asset/timeframe bracket screen, a 1,298-cell OHLC grid, and earlier PULSE input and interaction sweeps. They vary data windows, models, and execution assumptions; they are not exhaustive over every interaction among 200+ PULSE inputs. The PULSE input screen is only a shortlist: corrected current-engine replays do not reproduce the old positive stop-cap result. The refreshed 50-case one-factor replay found no later-period edge: all 50 later splits were net-negative with PF below 1.0. The best full-tape row (120-point stop) had 87.88% wins, PF 1.115 and +$7,415, then lost $2,915 at PF 0.919 in the later split. See the [50-case handoff](handoffs/2026-12-22_pulse_50_input_current_engine_screen.md), [runner](research/pulse_current_engine_50_input_screen.py), and [aggregate JSON](research/pulse_current_engine_50_input_screen_2026-12-22.json). A separate 240-case 5m bracket/spacing grid (TP13–50, risk caps 10–120, gaps 240–480m) produced zero rows at 90% wins, PF2.1 and three trades/week in either full or later periods. Its highest later win rate was 90.77% at PF1.206 and 2.58 trades/week; the 5m MNQ proxy remains a distinct instrument/timeframe and does not validate 1m NQ. See the [240-case report](handoffs/2026-12-22_mnq_5m_bracket_grid.md), [runner](research/mnq_5m_supertrend_bracket_grid.py), and [complete result grid](research/mnq_5m_supertrend_bracket_grid_2026-12-22.json). Download the [1,298-cell OHLC grid](research/basic_ohlc_1298_candidate_screen.csv), [1,024-cell cross-asset grid](research/cross_asset_1024_screen_compact.csv), and [768-cell 1m rider grid](research/nq_1m_st_ride_768_grid_compact.csv). The cross-asset screen had fewer than 30 OOS trades in every cell. Full evidence and parity boundaries are in the dated handoffs below.

## Research layout

- `pine/`: runnable Pine candidates and experimental ports.
- `research/`: runners, parameter specs, and derived aggregate results. Raw user bars are not included.
- `handoffs/`: dated audits, ablations, provenance, and next steps.
- `docs/GOAL_SPEC.md`: evaluation contract.
- `docs/DATA_SOURCES.md`: data ranges, sources, and limitations.

Start with the [deep research handoff](handoffs/2026-12-22_deep_research_update.md), the [goal contract](docs/GOAL_SPEC.md), and the [data audit](docs/DATA_SOURCES.md).

The [pasted Mobius reversal indicator audit](handoffs/2026-12-22_original_mobius_script_audit.md) found material accounting and timing issues in that indicator: new signals overwrite one tracked trade state, TP1/TP2 do not book partial exits, and same-bar TP/stop/trail outcomes can be ambiguous. A default-only 16-session signal-volume check is explicitly not an accuracy replay. The compact Supertrend candidate is a different strategy family and does not currently use the Mobius A+ zone condition.

The [causal Mobius zone-gate ablation](handoffs/2026-12-22_nq_1m_mobius_zone_gate_followup.md) tested the pasted indicator's default 0.25-ATR proximity rule against the frozen candidate. Both the signal-bar-updated zone and previous-bar snapshot retain only the same one of 16 trades (a winner), removing 14 baseline wins and the sole loss. This is too sparse for the requested weekly frequency and provides no accuracy evidence.

The [accessible NQ/ES data inventory](handoffs/2026-12-22_accessible_nq_es_data_inventory.md) finds no later NQ 1m RTH holdout. The 30s/10s files overlap the current sample; the 1s file contains one sparse RTH session; NQ 1000-tick data adds dates but not a clock-time transaction/quote tape. ES1! 1m is available over the same 16-session window for a frozen cross-asset transfer check. The manifest's claimed Oct 23 Databento cache has no matching local file, so those rows cannot be replayed.

The [frozen NQ profile transferred to ES 1m](handoffs/2026-12-22_es_frozen_nq_candidate_transfer.md) reproduced the NQ reference exactly at 15/16 wins but did not transfer its accuracy to ES: ES returned 11/18 wins (61.11%, PF 2.467) overall and 2/5 (40%, PF 1.328) in the later five-session slice. ES had already been used as NQ HTF context on these dates; this is a no-tuning transfer check, not a clean blind cross-asset holdout.

The [two-year MNQ 5m session-window ablation](handoffs/2026-12-22_mnq_5m_session_window_screen.md) tested three predeclared entry-time windows with the existing Supertrend(14,3.5), completed 20m HA agreement, TP20/risk80 and 360m spacing held fixed. Every variant lost in training; the best later-split rate was 83.54% at PF 1.242 and 1.57 trades/week, while the best later PF was 1.273 at 83.33% and 1.79 trades/week. None meets the accuracy/pace requirement. This is a 5m MNQ proxy with NQ-equivalent P&L illustration, not proof for NQ 1m; the later period was previously seen in development.

## Latest 1-minute grid — 2026-12-22

The compact Free-plan 1-minute Supertrend candidate, 4,800-case base screen, and expanded 14,400-case Heikin-gate screen are documented in the [latest handoff](handoffs/2026-12-22_free_plan_1m_grid_update.md). The 18-trade, 83.33%-win, PF 1.568 result (training: 75% / PF 0.941) is the former 60m-standard baseline, not the current saved input preset. The expanded grid has 20 configurations that meet 92% wins, three trades per five sessions and PF 9 in aggregate, but none meet all three in both train and later slices. The saved Pine defaults now match its strongest pooled row: 20m Heikin Ashi gate, ATR 14/factor 3.5, TP20, risk cap80, and 360-minute spacing. On the 16-session tape it returned 15/16 wins and PF 16.93; training was 10/11 wins (90.91%) and the five-trade later slice was 5/5 with undefined PF. Observed ISO-week counts were 5/5/5/1; the final week is a single Monday because the tape ends 2026-09-21. The selected row was identified after screening, so these numbers are development evidence, not a fresh test or validated edge; it does not prove 92% in training or at least three trades in every week. The compact [Pine candidate](pine/icarus_free_1m_supertrend_candidate.pine) is 271 lines with 4 unique `request.security` calls and 8 plot outputs. Its source footprint is small; Pine compilation remains unverified.

The [joint chronological constraint recount](handoffs/2026-12-22_chronological_constraint_audit.md) makes the split requirement explicit: among 14,400 rows, zero meet ≥90% wins, PF ≥2.1, and ≥3 trades per five observed RTH sessions in both the 11-session train and five-session later split; five meet the same screen at ≥85%. The later split was already used during grid screening, so the result is a development diagnostic, not untouched validation.


## Cross-asset breadth audit correction — 2026-12-22

The earlier 3-of-6/4-of-6 stock-breadth result that appeared to show a perfect short holdout and PF 10.66 has now been replayed from the pinned stock CSV members with completed-bar joins. It returns 14/17 wins (82.4%, PF 1.463) for 3-of-6; training is 9/12 (75.0%, PF 0.941), and the later slice is only 5/5. The 4-of-6 version returns 11/15 wins and PF 0.998. The original code/result artifact was not retained, so the earlier high-score figures are unverified. See the [reproducible audit](handoffs/2026-12-22_nq_1m_bats_breadth_audit.md).


## Independent recent-feed 1m stress update — 2026-12-22

The frozen 1m Supertrend(14, 3.5) / 20m-HA gate, TP20, risk-cap80 profile returned 5/6 wins (83.33%), PF 1.223, +$360, and $1,615 max trade-close drawdown on six separate Yahoo NQ=F RTH sessions. The predeclared Globex-direction gate retained 3/3 target winners but had complete 18:00–08:30 context on only three of six sessions; the next partial week had no trade. A 20-point risk cap lowered recent-sample drawdown to $415 and raised PF to 4.759, but the same fixed signals fell to 9/16 wins (56.25%) on the already-screened September NQ1! tape. No default changed. These short, different-source samples do not establish the requested long-run edge.

See the [frozen risk-cap and Globex handoff](handoffs/2026-12-22_frozen_risk_cap_and_globex_update.md), [fixed Yahoo replay](handoffs/2026-12-22_nq_yahoo_1m_fixed_replay.md), [Globex replay](handoffs/2026-12-22_nq_yahoo_1m_globex_filter.md), and the [risk-cap results](research/risk_cap_sensitivity_20261222.json). The Pine candidate remains uncompiled in TradingView.


## Cross-source risk and provenance follow-up — 2026-12-22

The frozen 1m 20m-HA candidate returned 5/6 wins, PF 1.223, +$360 and $1,615 max trade-close drawdown on the separate recent Yahoo NQ=F tape. On that short sample, reducing the initial risk cap from 80 to 20 points cut drawdown to $415 and raised PF to 4.759; the same 20-point cap returned 9/16 wins and PF 1.224 on the already-screened September tape. The best cap flips by source. Adding a 60m standard gate scored 11/11 on September but 3/4 and PF 0.734 on Yahoo. No default is promoted.

Correction: the first local MNQ stop-cap runner did not enforce its advertised 240-minute entry gap (it never updated `PulseStrategy.paused`) and used EMA/PERCENTRANK context instead of the port's PULSE Supertrend/DMI context. Its 425–490-trade table is not valid for the stated PULSE profile and is superseded. The corrected current-engine, timestamp-shifted, 5m-bar-magnified replay tested only the stop cap on a frozen TP13/five-vote/0.5 ATR chase profile. Full win rates for 20/40/60/80/100-point stops were 60.06/74.62/81.44/83.28/85.76%, with PF 0.924/0.944/0.983/0.881/0.951 and net -$4,130/-$3,750/-$1,190/-$9,820/-$3,850. Every setting lost over the full period and later split. See the [corrected PULSE handoff](handoffs/2026-12-22_pulse_timestamp_gap_correction.md).

The owned-repository audit found that the 2,000-variant PULSE sweep uses synthetic tune/hold feeds, so those positive rows are not NQ evidence. The repository’s real PULSE-derived MNQ replays are marked rejected by their TUNE/HOLD gates. A one-session 1-second replay matched the 1m target outcome but cannot prove top-tick execution. See the [cross-source handoff](handoffs/2026-12-22_cross_source_1m_gate_risk_followup.md) for full results and limitations.

## Overnight and cross-asset follow-up — 2026-12-22

The fixed 1m context ablation separated 1m history from 20m-HA history. Full ETH/ETH reproduces the 15/16 baseline, PF 16.929, +$5,575 and $350 close drawdown; recalculating 1m Supertrend on RTH-only bars while keeping the ETH 20m HA gate changes it to 14/17, PF 1.986, +$2,745 and $1,995 drawdown. This shows that session choice materially changes this short screened sample, but not that ETH context creates a durable edge. The [overnight ablation](handoffs/2026-12-22_overnight_context_ablation_followup.md) records all four cells and signal differences.

The predeclared five-case cross-asset screen did not improve the 1m baseline: ES and a two-of-six gate returned 13/15 wins, PF 4.63 and $760 close drawdown; YM and ES+YM returned 10/13, PF 2.12 and $760 drawdown. The baseline remained 15/16, PF 16.93 and $350 close drawdown. The later date slice was already part of research screening, not an untouched validation set. See the [cross-asset report](handoffs/2026-12-22_nq_1m_cross_asset_gate_screen.md).

Daily Sharpe, Sortino, and Calmar diagnostics are published with each bracket row in the [risk-ratio report](handoffs/2026-12-22_nq_1m_daily_risk_ratio_diagnostic.md). They annualize 6–16 observed sessions and should not be interpreted as stable or account-level performance. The [Pine parity audit](handoffs/2026-12-22_free_1m_pine_parity_audit.md) records the extended 1m source and manual early-close schedule. Future early-close dates need to be added by the user, and a multi-minute missing-bar gap can still defer a queued next-open fill; TradingView compile and live fills remain unverified.

Sensitivity runners now live in research/nq_1m_20mha_cap_sensitivity.py and research/nq_1m_gate_sensitivity.py; both expect local raw CSVs, which remain outside this public repository.
The corrected PULSE runner and aggregate result are in [research/pulse_stop_cap_current_engine_replay.py](research/pulse_stop_cap_current_engine_replay.py) and [research/pulse_stop_cap_current_engine_replay_2026-12-22_summary.json](research/pulse_stop_cap_current_engine_replay_2026-12-22_summary.json). It requires the local MNQ CSV and Icarus-engine checkout. The earlier manual stop-cap runner/result remain in the repository only as an audit trail and are superseded.

## Recent 30-day data request — 2026-12-22

A single unauthenticated Yahoo NQ=F 1m request returned HTTP 429 and no bars. No retry was made, so there are no new sessions or replay results. The saved six-session snapshot remains 5/6 wins, PF 1.223, +$360, and $1,615 trade-close drawdown. See the [30-day feed probe](handoffs/2026-12-22_nq_yahoo_30d_availability_probe.md) and [response record](research/nq_yahoo_1m_30d_followup_2026-12-22.json).

## Macro-calendar stress check — 2026-12-22

The fixed 15-minute post-release endpoint screen classified none of the 16 NQ development trades inside the included official BLS/BEA/Fed windows. One of six recent Yahoo trades matched the Dec 16 ECI window; deleting it descriptively worsens the remaining sample to 4/5 wins, PF 0.978, and −$35. This is not a deployable filter test. See the [full macro handoff](handoffs/2026-12-22_nq_1m_macro_calendar_stress.md), [reproducible runner](research/nq_1m_macro_calendar_stress.py), and [event/source ledger](research/nq_1m_macro_calendar_stress_2026-12-22.json).
