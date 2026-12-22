# Pine Script Holy Grail — Research Workshop

This repository is the shared handoff for a standard-OHLC NQ scalp strategy with confirmed higher-timeframe Supertrend context. Pine is the deployment target; Python and archived bars are the research harness.

## Trading objective

- Execute on standard OHLC, with the main design goal of 1-minute entries guided by confirmed 10-minute and 20-minute Heikin Ashi Supertrends and higher-timeframe direction.
- Include overnight movement into the 08:30 ET premarket as context, while testing overnight context separately from overnight execution.
- Reach 160–200 completed trades/year, at least 13 NQ points on the target leg, high long-run accuracy, low drawdown, and a strong payoff distribution.
- The practical PF range previously stated was 2.1–3.7; the latest 9:1 profit-to-loss request is recorded as a more demanding PF≈9 stretch goal.
- Treat every target as unmet until it survives realistic costs and a locked, untouched forward holdout.

## Current evidence (2026-12-22)

The closest measured volume/accuracy profile is the 10-minute PULSE standard-OHLC candidate: TP1 13, SL 100, one NQ-equivalent contract, five-vote gate, cycle/session-bias modifiers off, TIDE off, and a 240-minute entry gap. With $2.50 per-side commission, two ticks of adverse slippage, and 5-minute bar magnifier inputs:

| Period | Trades | Win rate | PF | Net | Max DD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 198 | 90.91% | 1.501 | +$15,240 | $3,520 |
| Chronological holdout | 171 | 91.23% | 2.067 | +$20,535 | $3,645 |

Trade pace was 192/year in train and 177/year in holdout. This clears the relaxed win-rate and volume marks on that tape, but misses 95% accuracy and PF 2.1 slightly. The holdout was reused during broad screening and is now a development holdout, not a clean final test. Average loss was about five to seven average wins.

Important stress results: a separate recorded-CORE 5-minute MNQ profile shared the headline overrides but also changed several active base inputs from the current PULSE Pine defaults; it lost $217 at $2/point (PF 0.972; 410 trades). On a separate recent Yahoo NQ tape, the exact 10-minute profile produced 27 trades, 92.59% wins and PF 1.983, but its first 13 trades lost $410 (PF 0.872) and its later 14 trades all won. That short feed is not independent long-run proof.

The separate 1-minute Supertrend rider screen used standard OHLC entries with confirmed 10m/20m/60m context. It did not meet the accuracy/PF goals on a 16-session sample. Finer 30s/1s checks preserved trade outcomes on their small overlaps; they do not establish tick-perfect fills. The 10m PULSE script's 10m/20m HA plots are display-only. The new 1m Pine rider is experimental, has not been compiled in TradingView, and its native broker-emulator fills can differ from the conservative Python ledger.

## Research coverage

Over 3,000 configuration cells were screened across separate OHLC, cross-asset, and 1-minute Supertrend studies, with additional PULSE input and interaction sweeps. The grids differ in signal and cost assumptions; they do not exhaust every interaction among the 200+ PULSE inputs. Download the [1,298-cell OHLC grid](research/basic_ohlc_1298_candidate_screen.csv), [1,024-cell cross-asset grid](research/cross_asset_1024_screen_compact.csv), and [768-cell 1m rider grid](research/nq_1m_st_ride_768_grid_compact.csv). Full evidence and parity boundaries are in the dated handoffs below.

## Research layout

- `pine/`: runnable Pine candidates and experimental ports.
- `research/`: runners, parameter specs, and derived aggregate results. Raw user bars are not included.
- `handoffs/`: dated audits, ablations, provenance, and next steps.
- `docs/GOAL_SPEC.md`: evaluation contract.
- `docs/DATA_SOURCES.md`: data ranges, sources, and limitations.

Start with the [deep research handoff](handoffs/2026-12-22_deep_research_update.md), the [goal contract](docs/GOAL_SPEC.md), and the [data audit](docs/DATA_SOURCES.md).

## Latest 1-minute grid — 2026-12-22

The compact Free-plan 1-minute Supertrend candidate, 4,800-case base screen, and expanded 14,400-case Heikin-gate screen are documented in the [latest handoff](handoffs/2026-12-22_free_plan_1m_grid_update.md). The 18-trade, 83.33%-win, PF 1.568 result (training: 75% / PF 0.941) is the former 60m-standard baseline, not the current saved input preset. The expanded grid has 20 configurations that meet 92% wins, three trades per five sessions and PF 9 in aggregate, but none meet all three in both train and later slices. The saved Pine defaults now match its strongest pooled row: 20m Heikin Ashi gate, ATR 14/factor 3.5, TP20, risk cap80, and 360-minute spacing. On the 16-session tape it returned 15/16 wins and PF 16.93; training was 10/11 wins (90.91%) and the five-trade later slice was 5/5 with undefined PF. Observed ISO-week counts were 5/5/5/1; the final week is a single Monday because the tape ends 2026-09-21. The selected row was identified after screening, so these numbers are development evidence, not a fresh test or validated edge; it does not prove 92% in training or at least three trades in every week. The script has not yet been compiled in TradingView.


## Cross-asset breadth audit correction — 2026-12-22

The earlier 3-of-6/4-of-6 stock-breadth result that appeared to show a perfect short holdout and PF 10.66 has now been replayed from the pinned stock CSV members with completed-bar joins. It returns 14/17 wins (82.4%, PF 1.463) for 3-of-6; training is 9/12 (75.0%, PF 0.941), and the later slice is only 5/5. The 4-of-6 version returns 11/15 wins and PF 0.998. The original code/result artifact was not retained, so the earlier high-score figures are unverified. See the [reproducible audit](handoffs/2026-12-22_nq_1m_bats_breadth_audit.md).


## Independent recent-feed 1m stress update — 2026-12-22

The frozen 1m Supertrend(14, 3.5) / 20m-HA gate, TP20, risk-cap80 profile returned 5/6 wins (83.33%), PF 1.223, +$360, and $1,615 max trade-close drawdown on six separate Yahoo NQ=F RTH sessions. The predeclared Globex-direction gate retained 3/3 target winners but had complete 18:00–08:30 context on only three of six sessions; the next partial week had no trade. A 20-point risk cap lowered recent-sample drawdown to $415 and raised PF to 4.759, but the same fixed signals fell to 9/16 wins (56.25%) on the already-screened September NQ1! tape. No default changed. These short, different-source samples do not establish the requested long-run edge.

See the [frozen risk-cap and Globex handoff](handoffs/2026-12-22_frozen_risk_cap_and_globex_update.md), [fixed Yahoo replay](handoffs/2026-12-22_nq_yahoo_1m_fixed_replay.md), [Globex replay](handoffs/2026-12-22_nq_yahoo_1m_globex_filter.md), and the [risk-cap results](research/risk_cap_sensitivity_20261222.json). The Pine candidate remains uncompiled in TradingView.


## Cross-source risk and provenance follow-up — 2026-12-22

The frozen 1m 20m-HA candidate returned 5/6 wins, PF 1.223, +$360 and $1,615 max trade-close drawdown on the separate recent Yahoo NQ=F tape. On that short sample, reducing the initial risk cap from 80 to 20 points cut drawdown to $415 and raised PF to 4.759; the same 20-point cap returned 9/16 wins and PF 1.224 on the already-screened September tape. The best cap flips by source. Adding a 60m standard gate scored 11/11 on September but 3/4 and PF 0.734 on Yahoo. No default is promoted.

A two-year MNQ 5m PULSE stop-only sweep also failed to find a qualifying cap: 20/40/60/80/100-point stops returned 60.0/76.0/81.9/84.1/86.5% wins and PF 0.922/1.004/0.978/0.895/0.951. Every run lost or was near break-even, with $9,445–$17,900 drawdowns. The available tape lacks 2m context, so this is a stress replay rather than exact replication.

The owned-repository audit found that the 2,000-variant PULSE sweep uses synthetic tune/hold feeds, so those positive rows are not NQ evidence. The repository’s real PULSE-derived MNQ replays are marked rejected by their TUNE/HOLD gates. A one-session 1-second replay matched the 1m target outcome but cannot prove top-tick execution. See the [cross-source handoff](handoffs/2026-12-22_cross_source_1m_gate_risk_followup.md) for full results and limitations.

Sensitivity runners now live in research/nq_1m_20mha_cap_sensitivity.py and research/nq_1m_gate_sensitivity.py; both expect local raw CSVs, which remain outside this public repository.
The repository also contains the fixed MNQ PULSE stop-cap runner and sanitized aggregate output at research/mnq_pulse_stop_cap_sweep.py and research/mnq_pulse_stop_cap_sweep_20261222_summary.json. The runner requires the local MNQ CSV and Icarus-engine checkout.