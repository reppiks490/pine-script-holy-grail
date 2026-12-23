# NQ 1m RTH Donchian breakout transfer — 2026-12-23

## Fixed rule

- Breakout: on a confirmed RTH 1m close, close above the highest high or below the lowest low of the prior 20 completed RTH 1m bars; the signal candle body must agree.
- Direction filter: confirmed 10m HA, 20m HA, and 60m standard Supertrends must all agree.
- Initial stop reference: opposite-side extreme of the prior 10 completed RTH 1m bars, capped at 100 NQ points; trail that structure while HTF directions remain aligned.
- Target13, 480-minute cooldown, strict RTH entries, two adverse ticks per market side, $2.50 commission per contract side, $20 per NQ point.
- RTH bars define the channel. HTF indicators use their confirmed extended-session data.

## Results

No joint pass cleared 92% wins, PF2.1, and the every-full-week frequency floor in the 2025 full/train/later splits or any 2026 contract window.

| Period | Sessions | Trades / wins | Win rate (Wilson 95%) | PF | Net | Trades per 5 sessions | Weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 full | 249 | 214 / 149 | 69.63% (63.16–75.40%) | 0.840 | -$7,230 | 4.30 | 1 |
| 2025 train | 174 | 148 / 102 | 68.92% (61.06–75.82%) | 0.830 | -$5,315 | 4.25 | 0 |
| 2025 later | 75 | 66 / 47 | 71.21% (59.36–80.73%) | 0.862 | -$1,915 | 4.40 | 1 |
| NQH6 Q1 2026 | 55 | 46 / 36 | 78.26% (64.43–87.74%) | 1.056 | +$490 | 4.18 | 1 |
| NQM6 Q2 2026 | 55 | 47 / 41 | 87.23% (74.83–94.02%) | 1.403 | +$3,005 | 4.27 | 1 |
| NQU6 Q3 2026 | 63 | 48 / 33 | 68.75% (54.67–80.05%) | 0.551 | -$6,845 | 3.81 | 2 |
| NQZ6 Q4 2026 | 52 | 42 / 37 | 88.10% (75.00–94.81%) | 1.703 | +$3,895 | 4.04 | 0 |
| 2026 pooled, disjoint windows | 225 | 183 / 147 | 80.33% (73.97–85.44%) | 1.015 | +$545 | 4.07 | 8 |

The 2026 Q4 result is below both the accuracy and PF targets even though its weekly floor holds. The 2026 Q3 transfer is distinctly weak. No threshold or stop setting was tuned on these periods.

## Reproduction and limits

Run `python -B research/massive_nq_donchian_breakout_screen.py` with the standardized Massive 1m contract files under `/workspace/nq_validation_data`. It writes `research/massive_nq_donchian_breakout_screen.json` with per-contract metrics, weekly counts, costs, and source provenance. Raw bars remain outside the repository.

The 2025 and 2026 periods were already inspected and are not untouched holdouts. Python OHLC order replay does not establish TradingView compilation or native broker-emulator parity. No Pine source change was made.
