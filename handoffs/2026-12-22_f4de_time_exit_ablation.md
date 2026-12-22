# F4DE-inspired maximum-hold ablation — 2026-12-22

## Question

The public Ka1zen material emphasizes time-based trade management. Since the official F4DE YouTube channel is currently inaccessible to playback and has no available caption tracks, this is a narrow, independently specified timed-exit experiment. It is **not** a replication of an F4DE rule.

## Frozen test

The entry profile was held fixed: standard NQ 1-minute OHLC, Supertrend(14, 3.5), confirmed 20-minute Heikin Ashi direction gate, 20-point target, 80-point initial risk cap, and 360-minute minimum entry spacing. Commission was $2.50 per side and slippage two ticks per side. No entry inputs were retuned.

Variants were bracket-only and maximum holds of 5, 10, 15, 20, 30, 45, 60, 90, and 120 minutes. A time exit occurs at the first bar open at or after the holding limit. A gap through the stop uses the worse open; a gap through the target fills at the target; otherwise exit at the open with adverse slippage. Subsequent intrabar highs/lows are ignored after the time exit. This defines an executable, causal timing rule for the sampled 1-minute bars.

The source is the 16-session NQ tape already used during development, split into 11 training sessions and five later sessions. The later slice is not an untouched holdout.

## Results

| Max hold | Full wins | Win rate | PF | Net | Close DD | Train wins | Later wins |
|---:|---:|---:|---:|---:|---:|---:|---:|
| Bracket only | 15/16 | 93.75% | 16.93 | $5,575 | $350 | 10/11 | 5/5 |
| 5 min | 11/16 | 68.75% | 5.22 | $3,270 | $415 | 7/11 | 4/5 |
| 10 min | 13/16 | 81.25% | 3.71 | $3,465 | $660 | 9/11 | 4/5 |
| 15 min | 15/16 | 93.75% | 14.45 | $5,515 | $410 | 10/11 | 5/5 |
| 20 min | 15/16 | 93.75% | 17.17 | $5,580 | $345 | 10/11 | 5/5 |
| 30 min | 15/16 | 93.75% | 24.69 | $5,685 | $240 | 10/11 | 5/5 |
| 45 min | 15/16 | 93.75% | 98.75 | $5,865 | $60 | 10/11 | 5/5 |
| 60 min | 15/16 | 93.75% | 51.52 | $5,810 | $115 | 10/11 | 5/5 |
| 90 min | 15/16 | 93.75% | 16.93 | $5,575 | $350 | 10/11 | 5/5 |
| 120 min | 15/16 | 93.75% | 16.93 | $5,575 | $350 | 10/11 | 5/5 |

The 45-minute version changes only one trade: a short that lost $350 under the original stop exits after 45 minutes for a $60 loss. It leaves the 15 winning trades unchanged. The 98.75 PF is therefore a one-loss denominator effect, not evidence of a stable 45-minute edge. The 45-minute cutoff was selected after screening nine cutoffs on this same short tape, which further increases overfit risk.

No variant clears the requested long-run evidence standard. The selected cutoff remains below 95% accuracy (15/16), training is 10/11, and observed week counts remain 5/5/5/1; the partial final week still misses the three-trade minimum. No Pine default changed.

## Reproduction

- Runner: [`research/nq_1m_timed_exit_replay.py`](../research/nq_1m_timed_exit_replay.py)
- Result JSON: [`research/nq_1m_timed_exit_replay.json`](../research/nq_1m_timed_exit_replay.json)
- Trade ledger: [`research/nq_1m_timed_exit_trade_ledger.csv`](../research/nq_1m_timed_exit_trade_ledger.csv)
- Development tape: `/workspace/user_nq_chart_exports/NQ1!_1_3.csv`, SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`.
- Regression tests: `python -B -m unittest discover -s research -p 'test_*.py' -v` (20 passed on 2026-12-22)

| Artifact | SHA-256 |
|---|---|
| Runner | `af66389ab914b649b833bf38d553be58ce2d9356f81d9c0cf95380801701879e` |
| Results | `16f350c98192c961521d01842ca9112d7b03ca8ee926897b4708e504e719d2c3` |
| Trade ledger | `63428efaf900899406a1e63a5eb85634d1ec81e1770105fb5365364ecb14807b` |
