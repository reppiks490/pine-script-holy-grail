# Corrected 10m PULSE replay and stop sensitivity — 2026-12-22

## Why this supersedes the earlier stop sweep

A code-path audit found that `/workspace/mnq_pulse_stop_cap_sweep.py` did not apply its advertised four-hour entry spacing: `PulseStrategy.paused` stayed false because the runner never updated it. It also fed the strategy EMA/PERCENTRANK context instead of the PULSE Supertrend/DMI context built by the standard replay harness. The earlier 425–490 trade stop-cap table is not valid evidence for a four-hour-gap PULSE strategy. Keep it only as a historical audit artifact.

The replacement runner is `/workspace/pulse_stop_cap_current_engine_replay.py`. It uses `/workspace/trading_research.py` and the current `/workspace/icarus-engine` PULSE port, whose simulator gates entries at 240 minutes, rebuilds causal PULSE context, and uses source 5m bars to magnify the 10m brackets. The MNQ export timestamps confirmed 5m bars at their close; the runner shifts each timestamp back 300 seconds to bar open before resampling.

## Frozen profile and source

- 10m chart from the 2024-09-20 to 2026-09-18 MNQ 5m standard-OHLC tape (140,609 rows; SHA-256 `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486`).
- PULSE Evolved, standard OHLC, TP1 13 / TP2 39, one NQ-equivalent contract at $20 per point, five-vote gate, 0.5 ATR chase limit, TIDE/adaptive threshold off, 240-minute entry gap, session/entry window/EOD enabled.
- Only initial stop cap changes. Costs: $2.50 commission per side and two ticks slippage per side. No intrabar data is fabricated: source 5m OHLC magnifies 10m bracket fills.
- Chronological split at 2025-10-01 UTC. P&L is reported in NQ-equivalent USD.

## Corrected stop-cap results

| Stop cap | Full trades / win rate | Full PF / net / max DD | Train win rate / PF / net | Later win rate / PF / net | Full Sharpe / Sortino / Calmar |
| ---: | --- | --- | --- | --- | --- |
| 20 | 328 / 60.06% | 0.924 / -$4,130 / $8,840 | 64.64% / 1.123 / +$3,275 | 54.42% / 0.734 / -$7,405 | -0.487 / -0.613 / -0.234 |
| 40 | 331 / 74.62% | 0.944 / -$3,750 / $6,935 | 75.71% / 0.996 / -$140 | 73.38% / 0.889 / -$3,610 | -0.312 / -0.361 / -0.271 |
| 60 | 334 / 81.44% | 0.983 / -$1,190 / $10,220 | 83.71% / 1.146 / +$4,850 | 78.85% / 0.839 / -$6,040 | -0.083 / -0.093 / -0.058 |
| 80 | 341 / 83.28% | 0.881 / -$9,820 / $15,650 | 84.15% / 0.940 / -$2,490 | 82.28% / 0.819 / -$7,330 | -0.572 / -0.617 / -0.315 |
| 100 | 344 / 85.76% | 0.951 / -$3,850 / $13,270 | 86.96% / 1.067 / +$2,550 | 84.38% / 0.843 / -$6,400 | -0.208 / -0.223 / -0.145 |

All five caps average 3.15–3.30 trades/week over the full span, but 28–35 observed weeks have fewer than three trades. None is profitable across the full period or later split; none reaches 92% accuracy or PF 2.1. The 100-point cap has the most winners, but its full-sample 95% Wilson interval is 81.67–89.05% and it loses $3,850 after the modeled costs.

## Overnight cutoff check

For the 13/39 target, 100-point stop, five-vote, 0.5 ATR-chase profile with session bias enabled, changing the overnight context cutoff from 09:30 ET to 08:30 ET changed full-sample results from 344 trades / 85.76% / PF 0.951 / -$3,850 / $13,270 DD to 345 trades / 85.80% / PF 0.955 / -$3,595 / $13,270 DD. The 08:30 setting made only a small difference; both later periods remained negative. This does not establish an overnight edge.

## Later NQ feed check

The frozen 10m PULSE finalist (TP13, stop100, five-vote gate, chase limit 0.5 ATR) was also replayed on 5m Yahoo NQ=F bars from 2026-10-12 through 2026-12-22, with the same costs and current engine. It returned 27 trades, 92.59% winners (Wilson 95% interval 76.63–97.94%), PF 1.983, +$3,160, and $2,015 max drawdown over 11 weeks: 2.67 trades/week, with four weeks below three. That is a small later sample and misses both the pace and PF 2.1 goals.

## Confirmed higher-timeframe gate check

Using the same frozen TP13/stop100 PULSE profile, the replay required 0, 1, 2, or 3 of its five confirmed Supertrend HTFs (15m, 30m, 60m, 240m, and daily) to agree with the entry. The gap, costs, timestamp correction, engine, and data were unchanged.

| Minimum HTFs agreeing | Full trades / win rate | Full PF / net / max DD | Avg trades/week / weeks below 3 | Later-split win rate / PF / net |
| ---: | --- | --- | --- | --- |
| 0 | 344 / 85.76% | 0.951 / -$3,850 / $13,270 | 3.30 / 28 | 84.38% / 0.843 / -$6,400 |
| 1 | 301 / 85.38% | 0.922 / -$5,570 / $12,820 | 2.89 / 42 | 84.67% / 0.844 / -$5,455 |
| 2 | 243 / 86.01% | 0.935 / -$3,720 / $10,340 | 2.33 / 63 | 82.73% / 0.748 / -$7,800 |
| 3 | 162 / 84.57% | 0.849 / -$6,190 / $8,820 | 1.56 / 89 | 82.19% / 0.775 / -$4,450 |

None improves the win rate enough to compensate for reduced pace and negative expectancy. The later split remains negative for every gate. No new HTF gate is promoted.

## Decision

Do not promote a PULSE stop setting from this sweep. It is useful as a correct costed stress result, not as a profitable candidate. The compact [1m Supertrend Pine candidate](../pine/icarus_free_1m_supertrend_candidate.pine) is the closer fit to the requested 1m / confirmed 10m–20m HA setup, but its NQ samples are short and source-sensitive. Neither candidate has reached the requested long-run accuracy, payoff, drawdown, or risk-ratio targets. No TradingView compilation or broker fill certification is claimed.

## Reproduction and provenance

- Runner: `/workspace/pulse_stop_cap_current_engine_replay.py`
- Full aggregate results: `/workspace/pulse_stop_cap_current_engine_replay_2026-12-22.json`
- Overnight cutoff results: `/workspace/pulse_overnight_cutoff_ablation_2026-12-22.json`
- Later-feed finalists: `/workspace/pulse_finalists_yahoo_recent_replay.py` and `/workspace/pulse_finalists_yahoo_recent_2026-12-22.json`
- The replay output records hashes for `inputs.py`, `pulse.py`, and `trading_research.py`.
- HTF alignment runner: `research/pulse_htf_alignment_current_engine_replay.py`; aggregate: `research/pulse_htf_alignment_current_engine_replay_2026-12-22_summary.json`.
- Raw user bars remain outside GitHub. The public research repository contains only runner code and aggregate metrics.
