# NQ 1m prior-session level reclaim — 2026-12-23

## Fixed rule

For each RTH session, use only the immediately preceding observed RTH session's high and low. A long requires a wick below the prior-session high, a confirmed close back above it with a bullish body, and aligned 10m HA, 20m HA, and 60m standard Supertrends. The short condition is symmetric around the prior-session low. Fill at the next 1m open. Stop at the signal bar's sweep wick, capped at 100 points, then trail using the prior10 RTH opposite-side structure while HTFs remain aligned. Target13, 480-minute cooldown, two adverse ticks per market side, $2.50 commission per side, $20 per NQ point.

## Results

| Period | Sessions | Trades / wins | Win rate (Wilson 95%) | PF | Net | Trades per 5 sessions | Weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 full | 249 | 112 / 67 | 59.82% (50.56–68.43%) | 1.138 | +$2,045 | 2.25 | 33 |
| 2025 train | 174 | 79 / 50 | 63.29% (52.28–73.07%) | 1.453 | +$3,975 | 2.27 | 23 |
| 2025 later | 75 | 33 / 17 | 51.52% (35.22–67.50%) | 0.680 | -$1,930 | 2.20 | 10 |
| NQH6 Q1 2026 | 55 | 32 / 18 | 56.25% (39.33–71.83%) | 0.574 | -$3,405 | 2.91 | 5 |
| NQM6 Q2 2026 | 55 | 28 / 16 | 57.14% (39.07–73.49%) | 0.748 | -$1,375 | 2.55 | 5 |
| NQU6 Q3 2026 | 63 | 27 / 17 | 62.96% (44.23–78.47%) | 0.816 | -$980 | 2.14 | 5 |
| NQZ6 Q4 2026 | 52 | 18 / 12 | 66.67% (43.75–83.72%) | 0.867 | -$470 | 1.73 | 9 |
| 2026 pooled, disjoint windows | 225 | 105 / 63 | 60.00% (50.44–68.86%) | 0.721 | -$6,230 | 2.33 | 26 |

No full/train/later or pooled window passed the joint accuracy, PF, and weekly-frequency requirements. The setup also fell below three trades per five sessions on average in the later and 2026 windows.

The pooled 2026 weekly count excludes calendar weeks with fewer than three observed RTH sessions at data-window edges.

## Reproduction and limits

Run `python -B research/massive_nq_prior_session_reclaim_screen.py` with the standardized Massive 1m contract files under `/workspace/nq_validation_data`. The JSON records costs, source provenance, weekly counts, and per-contract metrics. Raw bars remain outside the repository.

The tested periods were already inspected and are not untouched holdouts. No Pine source change was made. Python OHLC replay does not establish TradingView compilation or native broker-emulator parity.
