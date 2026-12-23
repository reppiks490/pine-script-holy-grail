# NQ 1-minute HTF gate sensitivity — 2026-12-23

## Scope

Compare the eight confirmed HTF gate modes already exposed by the Pine candidate while holding the 1-minute Supertrend(14, 3.5) signal fixed. Brackets are fixed at the saved default and at the prior train-ranked TP13/risk40/480-minute profile. The later split is reported for transfer analysis; it is not used to select a gate.

## Data and model

- Source: Massive NQZ6 1-minute front-month aggregates, `session_end_date` 2026-10-01 through 2026-12-11, 52 RTH sessions, 70,995 bars; SHA-256 `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`.
- Chronological split: first 36 RTH sessions for training; later 16 sessions for transfer analysis.
- 10m Heikin Ashi, 20m Heikin Ashi, and 60m standard context were reconstructed from the same 1m feed and mapped from the previous completed HTF interval.
- Costs: two ticks adverse slippage on market/stop fills, $2.50 commission per side, $20 per NQ point.
- This is development/stress evidence. Its calendar window overlaps earlier 5m research and is not an untouched final holdout.

## Results

Each cell is `trades / win rate / PF`.

| HTF gate | Default full | Default train | Default later | TP13/risk40/480 full | TP13/risk40/480 train | TP13/risk40/480 later |
|---|---:|---:|---:|---:|---:|---:|
| None | 77 / 75.32% / 1.049 | 52 / 67.31% / 0.737 | 25 / 92.00% / 2.931 | 52 / 75.00% / 0.939 | 36 / 66.67% / 0.626 | 16 / 93.75% / 4.693 |
| 10m HA | 57 / 82.46% / 1.279 | 37 / 83.78% / 1.481 | 20 / 80.00% / 1.011 | 52 / 84.62% / 1.721 | 36 / 86.11% / 1.940 | 16 / 81.25% / 1.356 |
| 20m HA | 58 / 81.03% / 1.151 | 39 / 84.62% / 1.576 | 19 / 73.68% / 0.703 | 52 / 82.69% / 1.495 | 36 / 86.11% / 1.940 | 16 / 75.00% / 0.939 |
| 10m + 20m HA | 52 / 78.85% / 1.145 | 35 / 82.86% / 1.611 | 17 / 70.59% / 0.674 | 48 / 83.33% / 1.564 | 34 / 85.29% / 1.815 | 14 / 78.57% / 1.147 |
| 60m standard | 55 / 80.00% / 1.077 | 38 / 84.21% / 1.528 | 17 / 70.59% / 0.603 | 52 / 78.85% / 1.166 | 36 / 83.33% / 1.564 | 16 / 68.75% / 0.688 |
| 10m HA + 60m standard | 45 / 77.78% / 1.103 | 30 / 83.33% / 1.797 | 15 / 66.67% / 0.561 | 44 / 79.55% / 1.217 | 30 / 83.33% / 1.564 | 14 / 71.43% / 0.782 |
| 20m HA + 60m standard | 52 / 80.77% / 1.143 | 35 / 85.71% / 1.781 | 17 / 70.59% / 0.603 | 49 / 79.59% / 1.220 | 33 / 84.85% / 1.752 | 16 / 68.75% / 0.688 |
| 10m + 20m HA + 60m standard | 45 / 77.78% / 1.103 | 30 / 83.33% / 1.797 | 15 / 66.67% / 0.561 | 44 / 77.27% / 1.064 | 30 / 80.00% / 1.252 | 14 / 71.43% / 0.782 |

All gate/profile combinations recorded at least three trades in each of the 10 full ET weeks. None met the 92% accuracy and PF2.1 thresholds over the full window. The default no-gate later split returned 23/25 wins and PF2.931, while its train split lost $4,925 at PF0.737. The prior TP13/risk40/480 no-gate later split returned 15/16 wins and PF4.693, while its train split lost $3,660 at PF0.626. These are split reversals on an already seen sample and do not support changing the Pine default.

The average trade pace across these rows is above the 160–200 per-year working target when annualized. Local 1m OHLC cannot resolve every same-bar order, and TradingView merge/fill parity remains unverified.

## Reproduction

Run `python -B research/massive_nq_1m_htf_gate_sensitivity.py` from the repository root when the local Massive CSV is present at `/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv`. The runner writes `research/massive_nq_1m_htf_gate_sensitivity_NQZ6_2026-10-01_to_2026-12-11.json`. The raw CSV is not included in the repository.
