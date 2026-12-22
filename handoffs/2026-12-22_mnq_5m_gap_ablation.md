# MNQ 5m entry-gap ablation

Run date: 2026-12-22 UTC

## Replay inputs

- Tape: `/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv` (140,609 standard OHLC bars; 2024-09-20T04:05:00+00:00 to 2026-09-18T21:05:00+00:00).
- Frozen split: 2025-10-01T00:00:00+00:00 UTC; trades are assigned by entry timestamp.
- One MNQ contract, Standard signal source, Evolved mode, TP1 13 points, TP2 39 points, stop 100 points, Fixed Points.
- Conf minimum votes 5, session bias off, cycle off; TIDE off. The full effective settings are in JSON.
- Costs: $2.50/side plus 2 ticks/side; MNQ $2/point and $0.25 tick, $7 modeled round trip.
- Drawdown and return metrics use $100,000 initial capital.
- Current engine source: `/workspace/icarus-engine/icarus_engine/strategy/pulse.py`; SHA-256 `b19dccaa9443585a31668cfbd8190ce0b49107391f54365be23b4c2c625a77a5`; Git HEAD `83808a80d83de484ba08be4ac3de8c64cf1933ca`.

## Results

| Gap | Segment | Trades | Win % | PF | Net USD | Max DD USD | Trades/year | Trades/week |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 180m | train | 194 | 85.57% | 0.783 | -964.50 | 1481.00 | 188.54 | 3.61 |
| 180m | holdout | 208 | 87.98% | 0.933 | -276.00 | 1213.00 | 215.29 | 4.13 |
| 180m | all | 402 | 86.82% | 0.855 | -1240.50 | 2463.00 | 201.49 | 3.86 |
| 240m | train | 202 | 87.13% | 0.976 | -92.00 | 1122.50 | 196.31 | 3.76 |
| 240m | holdout | 208 | 88.94% | 0.969 | -125.00 | 985.50 | 215.29 | 4.13 |
| 240m | all | 410 | 88.05% | 0.972 | -217.00 | 1919.00 | 205.50 | 3.94 |

Win rate is positive net trade-group rate after modeled fees/slippage. This is a backtest replay, not live routing.

Machine-readable results: `mnq_5m_gap180_vs240_current_engine_2026-12-22.json`.
