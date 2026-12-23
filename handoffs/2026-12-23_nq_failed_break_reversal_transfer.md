# NQ 1m failed-break/reclaim reversal — 2026-12-23

## Fixed rule

On an RTH 1m bar, use the prior 20 completed RTH bars' high/low. A long signal requires the current candle to wick below the prior low, close back above it with a bullish body, and agree with the confirmed 10m HA, 20m HA, and 60m standard Supertrends. The short rule is symmetric. Entry is the next 1m open. Initial stop is the sweep candle's wick, capped at 100 points; the prior 10 RTH bar structure trails while HTF directions remain aligned. TP13, 480-minute cooldown, two adverse ticks per market side, $2.50 commission per contract side, $20 per NQ point.

## Results

| Period | Sessions | Trades / wins | Win rate (Wilson 95%) | PF | Net | Trades per 5 sessions | Weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 full | 249 | 226 / 98 | 43.36% (37.07–49.88%) | 0.733 | -$9,080 | 4.54 | 1 |
| 2025 train | 174 | 157 / 64 | 40.76% (33.39–48.58%) | 0.682 | -$7,615 | 4.51 | 0 |
| 2025 later | 75 | 69 / 34 | 49.28% (37.83–60.79%) | 0.854 | -$1,465 | 4.60 | 1 |
| NQH6 Q1 2026 | 55 | 52 / 26 | 50.00% (36.89–63.11%) | 0.786 | -$1,810 | 4.73 | 0 |
| NQM6 Q2 2026 | 55 | 50 / 28 | 56.00% (42.31–68.84%) | 1.071 | +$475 | 4.55 | 0 |
| NQU6 Q3 2026 | 63 | 52 / 28 | 53.85% (40.50–66.66%) | 0.785 | -$1,950 | 4.13 | 1 |
| NQZ6 Q4 2026 | 52 | 44 / 20 | 45.45% (31.71–59.93%) | 0.384 | -$8,170 | 4.23 | 0 |
| 2026 pooled, disjoint windows | 225 | 198 / 102 | 51.52% (44.59–58.38%) | 0.694 | -$11,455 | 4.40 | 1 |

The weekly pace is near the goal on average, but accuracy and PF are far below target in all splits and contracts. No joint pass occurred.

For pooled disjoint windows, the weekly floor counts only calendar weeks with at least three observed RTH sessions; data-window edge weeks with fewer sessions are excluded.

## Reproduction and limits

Run `python -B research/massive_nq_failed_break_reversal_screen.py` with the standardized Massive 1m contract files under `/workspace/nq_validation_data`. The aggregate JSON contains source hashes, costs, weekly counts, and per-contract details. Raw bars remain outside the repository.

The tested 2025 and 2026 periods were already inspected and are not untouched holdouts. No Pine source change was made. Python OHLC replay does not establish TradingView compilation or native broker-emulator parity.
