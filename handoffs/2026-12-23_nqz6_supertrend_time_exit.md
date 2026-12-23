# NQZ6 Supertrend time-exit screen — 2026-12-23

## Scope

Apply the existing maximum-hold exit model to the frozen 1m Supertrend candidate on the longer NQZ6 stress tape. The signal, 20m HA gate, target, risk cap, cooldown, costs, and chronological split remain fixed. Only the maximum holding time changes.

## Data and model

- Massive NQZ6 1m, 2026-10-01 through 2026-12-11: 52 RTH sessions, 70,995 filtered bars; raw combined export SHA-256 `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`.
- Frozen profile: Supertrend(14, 3.5), prior-completed 20m HA gate, TP20, initial risk cap80, 360-minute cooldown.
- Costs: two ticks adverse slippage, $2.50 commission per side, $20 per NQ point.
- Split: first 36 sessions for training, last 16 for later transfer analysis.
- Time exit: close at the first available RTH 1m open at or after the hold limit. Stop/target gaps at that open are checked first; otherwise apply adverse market slippage.

## Results

No maximum-hold setting cleared the joint 92% win rate, PF2.1, and three-trades-per-five-sessions screen in the full, training, or later split. The 15-minute setting had the best full PF, but its later split remained negative.

| Max hold | Full WR / PF / net | Train WR / PF / net | Later WR / PF / net |
|---:|---|---|---|
| Bracket only | 81.03% / 1.151 / +$2,430 | 84.62% / 1.576 / +$4,765 | 73.68% / 0.703 / -$2,335 |
| 5m | 68.97% / 1.150 / +$1,980 | 71.79% / 1.308 / +$2,455 | 63.16% / 0.909 / -$475 |
| 10m | 75.86% / 1.224 / +$3,110 | 79.49% / 1.726 / +$4,995 | 68.42% / 0.731 / -$1,885 |
| 15m | 81.03% / 1.345 / +$4,680 | 84.62% / 1.943 / +$6,260 | 73.68% / 0.772 / -$1,580 |
| 20m | 81.03% / 1.246 / +$3,665 | 84.62% / 1.853 / +$6,000 | 73.68% / 0.703 / -$2,335 |
| 30m | 81.03% / 1.248 / +$3,690 | 84.62% / 1.859 / +$6,025 | 73.68% / 0.703 / -$2,335 |
| 45m | 81.03% / 1.183 / +$2,870 | 84.62% / 1.665 / +$5,205 | 73.68% / 0.703 / -$2,335 |
| 60/90/120m | Same as bracket-only | Same as bracket-only | Same as bracket-only |

The earlier 16-session development screen selected a 45-minute hold after checking several durations. On the longer NQZ6 sample, 45 minutes returns to the bracket-only result. No Pine hold-time input was added.

## Reproduction

Run `python -B research/massive_nqz6_supertrend_time_exit.py` when the local Massive export is present at `/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv`. The runner writes `research/massive_nqz6_supertrend_time_exit_2026-10-01_to_2026-12-11.json`.

This is development/stress evidence on a period overlapping earlier 5m research. HTF aggregation, session-gap handling, and time-exit fills still need native TradingView verification. The raw export remains outside the repository.
