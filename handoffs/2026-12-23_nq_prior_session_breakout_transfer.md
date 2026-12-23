# NQ 1m prior-session level breakout — 2026-12-23

## Fixed rule

Enter on a confirmed RTH 1m close above the immediately preceding observed RTH session high or below its low, with an agreeing candle body and aligned confirmed 10m HA, 20m HA, and 60m standard Supertrends. The prior-session levels do not include any current-session bars. Use the prior ten RTH bars' opposite-side extreme as the initial/trailing stop, capped at 100 points. Target13, 480-minute cooldown, two adverse ticks per market side, $2.50 commission per side, $20 per NQ point.

## Results

| Period | Sessions | Trades / wins | Win rate (Wilson 95%) | PF | Net | Trades per 5 sessions | Weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 full | 249 | 185 / 121 | 65.41% (58.30–71.88%) | 0.867 | -$4,700 | 3.71 | 6 |
| 2025 train | 174 | 131 / 86 | 65.65% (57.18–73.23%) | 0.936 | -$1,500 | 3.76 | 5 |
| 2025 later | 75 | 54 / 35 | 64.81% (51.48–76.18%) | 0.731 | -$3,200 | 3.60 | 1 |
| NQH6 Q1 2026 | 55 | 44 / 31 | 70.45% (55.78–81.84%) | 1.029 | +$225 | 4.00 | 0 |
| NQM6 Q2 2026 | 55 | 43 / 29 | 67.44% (52.52–79.51%) | 0.844 | -$1,365 | 3.91 | 1 |
| NQU6 Q3 2026 | 63 | 44 / 40 | 90.91% (78.84–96.41%) | 2.414 | +$5,975 | 3.49 | 3 |
| NQZ6 Q4 2026 | 52 | 37 / 29 | 78.38% (62.80–88.61%) | 1.110 | +$735 | 3.56 | 0 |
| 2026 pooled, disjoint windows | 225 | 168 / 129 | 76.79% (69.85–82.53%) | 1.204 | +$5,570 | 3.73 | 5 |

No full/train/later or pooled period passed the joint requirements. NQU6 Q3 approached the hit-rate/PF thresholds but had three full weeks below the frequency floor and was still below 92% accuracy.

The pooled 2026 weekly count excludes calendar weeks with fewer than three observed RTH sessions at data-window edges.

## Reproduction and limits

Run `python -B research/massive_nq_prior_session_breakout_screen.py` with the standardized Massive 1m contract files under `/workspace/nq_validation_data`. The JSON stores per-contract trades, weekly counts, costs, and source hashes. Raw bars remain outside the repository.

The data windows were already inspected; this is not an untouched holdout. Python OHLC replay does not establish TradingView compilation or native broker-emulator parity. No Pine source change was made.
