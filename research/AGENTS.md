<!-- Parent: ../AGENTS.md -->
<!-- Generated: 2026-12-22 | Updated: 2026-12-22 -->

# research

## Purpose

This directory contains Python research runners, frozen specifications, derived metrics, and local regression tests.

## Key Files

| File | Description |
|------|-------------|
| `icarus_free_1m_candidate_replay.py` | 1-minute candidate replay entry point |
| `icarus_1m_st_mtf_grid.py` | 14,400-setting 1-minute screen |
| `nq_1m_supertrend_ride_research.py` | Shared 1-minute Supertrend replay logic |
| `massive_nq_1m_bracket_sensitivity.py` | 60-case target/risk/cooldown stress sensitivity |
| `massive_nq_1m_bracket_sensitivity_2026-10-01_to-2026-12-11.json` | Derived sensitivity summary; no raw bars |
| `massive_nq_front_month_1m_stress.py` | Frozen ICARUS replay for an external Massive NQ 1m feed |
| `massive_nq_1m_stress_NQZ6_2026-10-01_to_2026-12-11.json` | Derived cross-source stress summary; no raw bars |
| `nq_1m_daily_risk_ratio_diagnostic.py` | Daily risk-ratio summary calculations |
| `test_free_pine_candidate_static.py` | Static Pine source assertions |
| `test_nq_1m_break_even_exit.py` | Break-even stop activation and next-bar fill regression |
| `test_nq_1m_time_exit.py` | First available RTH open time-exit regression |
| `test_nq_2025_rsi2_screen.py` | Wilder RSI initialization regression for the exploratory RSI(2) screen |
| `massive_nq_time_of_day_screen.py` | Fully replayed time-of-day gate screen across 2025 and 2026 front-month NQ |
| `test_nq_2025_time_of_day_screen.py` | ET entry-window, period-pass, and session-calendar regression checks |
| `massive_nq_volatility_gate_screen.py` | Causal ATR(14) state-gate screen across 2025 and 2026 front-month NQ |
| `test_nq_volatility_gate_screen.py` | Causal ATR ratio, future-data exclusion, and gate-boundary regression checks |
| `massive_nq_ema_reclaim_screen.py` | Fixed 1m EMA20 reclaim entry and two stop references across 2025/2026 NQ |
| `test_nq_ema_reclaim_screen.py` | Causal EMA, aligned reclaim, and five-bar stop regression checks |
| `massive_nq_volume_participation_screen.py` | Causal relative-volume gates on the frozen 1m NQ lead |
| `test_nq_volume_participation_screen.py` | Causal volume ratio, future-data exclusion, and gate-boundary regression checks |
| `massive_nq_donchian_breakout_screen.py` | RTH Donchian breakout with initial risk-cap sensitivity across 2025/2026 NQ |
| `test_nq_donchian_breakout_screen.py` | Prior-only channel and confirmed HTF breakout regression checks |
| `test_nq_time_screen_risk_override.py` | Risk-cap override check for fully replayed transfer screens |
| `massive_nq_failed_break_reversal_screen.py` | Fixed RTH failed-break/reclaim reversal across 2025 and 2026 NQ |
| `test_nq_failed_break_reversal_screen.py` | Sweep, close-back-inside, body direction, and HTF alignment checks |
| `massive_nq_prior_session_reclaim_screen.py` | Prior RTH session high/low reclaim transfer across 2025/2026 NQ |
| `test_nq_prior_session_reclaim_screen.py` | Prior-session level, sweep/reclaim, and HTF alignment regression checks |
| `massive_nq_prior_session_breakout_screen.py` | Close breakout beyond prior RTH session high/low across 2025/2026 NQ |
| `test_nq_prior_session_breakout_screen.py` | Prior-session close breakout and HTF alignment regression checks |
| `test_nq_1m_daily_risk_ratio_diagnostic.py` | Drawdown percentage regression case |

## For AI Agents

- Keep source data outside the public repository and record file hashes, date ranges, sessions, point values, and costs.
- Preserve the difference between NQ 1-minute execution evidence and MNQ 5-minute proxy evidence.
- Do not call a reused holdout an untouched test.
- Keep external workspace dependencies lazy where pure helper tests can run without them.
- A missing external CSV should be surfaced as an explicit skip or blocker, not replaced with fabricated bars.

## Testing Requirements

- Run `python -B -m unittest discover -s research -p 'test_*.py'`.
- Full replay scripts may require user-owned market data and an external `trading_research` module.

## Dependencies

### Internal

- Pine source lives in `../pine/`.
- Acceptance rules live in `../docs/GOAL_SPEC.md`.

<!-- MANUAL: Add new runner contracts below this line. -->

The 2025 front-month transfer uses `massive_nq_2025_lead_transfer.py`, `massive_nq_2025_top_profile_transfer.py`, `massive_nq_2025_orb_transfer.py`, `massive_nq_2025_gap_fade_screen.py`, `massive_nq_2025_rsi2_screen.py`, `massive_nq_2025_vwap_reclaim_screen.py`, and `massive_nq_2025_overnight_range_screen.py`; they require standardized Massive 1m files outside the repo under `/workspace/nq_validation_data` and write aggregate JSON only. The lead runner includes fixed-signal bracket, overnight direction, side, break-even, and time-exit ablations.

`massive_nq_time_of_day_screen.py` requires the same 2025/2026 standardized Massive 1m files outside the repo and fully replays each predeclared ET entry window; its aggregate JSON contains no raw trades or proprietary bars.

`massive_nq_volatility_gate_screen.py` uses the same files and replay runner with ATR ratios computed at signal close from standard OHLC. It writes only aggregate metrics, weekly counts, and source provenance.

`massive_nq_ema_reclaim_screen.py` compares the fixed 1m EMA20 reclaim with EMA and 5-bar swing stops under the same standard-OHLC HTF gate, costs, risk cap, and cooldown.

`massive_nq_volume_participation_screen.py` reads observed Massive 1m volume only. If an input file has no volume column, the corresponding period is explicitly skipped rather than filled with estimates.

`massive_nq_donchian_breakout_screen.py` uses prior RTH OHLC bars only for its breakout channel and structure stop, with confirmed extended-session HTF context.

`massive_nq_failed_break_reversal_screen.py` uses the same prior RTH channel and HTF context, but triggers when a sweep closes back inside the channel.

`massive_nq_prior_session_reclaim_screen.py` builds each day's levels only from the preceding observed RTH session and fully replays the resulting signal map.
