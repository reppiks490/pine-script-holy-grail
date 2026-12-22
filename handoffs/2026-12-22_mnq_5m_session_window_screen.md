# Chronological RTH session-window variant screen

This is a bounded sensitivity screen on the existing fixed 5m MNQ proxy. The reference row reconciles the fixed baseline; the three extra rows change only entry-time eligibility. Indicator and bracket settings do not change.

## Result

None of the three new session gates meets the requested operating profile. Training P&L is negative for every gate; the best later-split win rate is 83.54% (core 10:00–15:00) and the best later PF is 1.273 (morning/afternoon blocks), with only 1.57–1.79 trades/week and every new gate below the 3/week pace. They are not candidates for promotion. The later gains do not survive the earlier split and later data is not a fresh holdout.

## What is new

The only new experiments are three predeclared entry-time eligibility filters: delay new entries until 09:45 ET; permit entries from 10:00 to 15:00 ET; or permit 09:45–11:30 and 13:00–15:30 ET. The fixed reference is repeated as a parity control. This does not repeat the previous 14,400-case 1m grid or the 240-case 5m target/risk/cooldown grid.

Data: 140,609 bars; 514 observed RTH sessions; 2024-09-20T04:00:00+00:00 through 2026-09-18T21:00:00+00:00. Split: 2025-10-01T00:00:00+00:00.

**Instrument limit:** 5m MNQ OHLC drives signals/exits, with NQ $20/point economics for comparison. It is not NQ 1m performance. Later data was previously examined and is not a fresh holdout.

| Variant | Window ET | Split | Win % | Trades | /week | PF | Net ($) | Daily close DD ($) | Sortino | Calmar | <3 trades/week |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| reference_full_rth | 09:30-16:00 | train | 75.20% | 125 | 2.33 | 0.956 | -1,710 | 13,535 | -0.223 | -0.123 | 32/55 |
| reference_full_rth | 09:30-16:00 | later | 76.12% | 134 | 2.66 | 0.904 | -4,260 | 12,175 | -0.512 | -0.362 | 25/51 |
| reference_full_rth | 09:30-16:00 | full | 75.68% | 259 | 2.49 | 0.928 | -5,970 | 13,535 | -0.372 | -0.221 | 55/105 |
| delay_open_15m | 09:45-16:00 | train | 71.30% | 108 | 2.01 | 0.771 | -9,015 | 16,695 | -1.157 | -0.525 | 40/55 |
| delay_open_15m | 09:45-16:00 | later | 78.18% | 110 | 2.18 | 1.074 | +2,340 | 8,955 | 0.335 | 0.270 | 35/51 |
| delay_open_15m | 09:45-16:00 | full | 74.77% | 218 | 2.09 | 0.906 | -6,675 | 16,695 | -0.452 | -0.200 | 73/105 |
| core_10_to_15 | 10:00-15:00 | train | 70.59% | 85 | 1.58 | 0.719 | -9,280 | 14,125 | -1.297 | -0.638 | 47/55 |
| core_10_to_15 | 10:00-15:00 | later | 83.54% | 79 | 1.57 | 1.242 | +5,075 | 4,985 | 0.868 | 1.054 | 44/51 |
| core_10_to_15 | 10:00-15:00 | full | 76.83% | 164 | 1.58 | 0.922 | -4,205 | 14,125 | -0.323 | -0.149 | 89/105 |
| morning_afternoon_blocks | 09:45-11:30, 13:00-15:30 | train | 71.11% | 90 | 1.68 | 0.711 | -10,260 | 15,965 | -1.369 | -0.625 | 46/55 |
| morning_afternoon_blocks | 09:45-11:30, 13:00-15:30 | later | 83.33% | 90 | 1.79 | 1.273 | +6,360 | 5,245 | 1.042 | 1.255 | 40/51 |
| morning_afternoon_blocks | 09:45-11:30, 13:00-15:30 | full | 77.22% | 180 | 1.73 | 0.934 | -3,900 | 15,965 | -0.286 | -0.122 | 84/105 |

## Method

A signal is the fixed 5m Supertrend flip with prior completed 20m extended-hours Heikin-Ashi Supertrend agreement. Eligible scheduled next-bar opens are restricted by the row's fixed New York time window. Existing same-day exits, stops, target, cooldown, RTH flattening, adverse market slippage and commission remain fixed. If an opposite flip occurs while a position is open, the position still closes on the next available open; a reverse entry occurs only if its scheduled entry open is inside the row window.

Train/later metrics are split by entry timestamp at 2025-10-01 UTC; continuous indicator history is retained. Bars and OHLC fills do not resolve intrabar ordering, and stop-first is used on bracket dual touches. Results are diagnostic and no row was promoted.

## Reproduce

`python -B research/mnq_5m_session_window_screen.py`

Output JSON contains full/train/later weekly counts, win-rate Wilson bounds, daily close drawdown, trade drawdown, Sharpe, Sortino, Calmar and execution diagnostics. Source SHA-256 values are recorded in the JSON.
