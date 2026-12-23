# NQ 1m volatility-state gate screen — 2026-12-23

## Question and frozen profile

Test whether the screened NQ 1m lead improves when entries are limited to a predeclared low- or high-volatility state, with thresholds measured at the confirmed signal close.

- Supertrend(14, 3.0), confirmed 10m/20m HA and 60m standard gates
- TP13, maximum initial risk100, 480-minute cooldown, strict 09:30 boundary guard
- Two adverse ticks per market side, $2.50 commission per contract side, $20 per NQ point
- Volatility ratio: standard-OHLC Wilder ATR(14) at the signal bar close divided by the arithmetic mean of the prior 60 completed ATR(14) observations
- Low gates keep ratio `<= threshold`; high gates keep ratio `>= threshold`; thresholds are 0.8, 1.0, 1.2, and 1.4
- Every filtered signal map is fully replayed, so skipped entries change subsequent cooldown and signal eligibility

## Results

None of the eight volatility gates passed the joint win-rate, PF, pace, and every-full-week criteria in the 2025 full, training, or later split. None passed the pooled 2026 contract transfer.

For pooled disjoint windows, only calendar weeks with at least three observed RTH sessions are counted as full; weeks at data-window edges with zero or two observed sessions are excluded.

| 2025 gate | Trades / wins | Win rate (Wilson 95%) | PF | Net | Trades per 5 sessions | Full weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|
| Low, ratio ≤ 0.8 | 45 / 32 | 71.11% (56.63–82.27%) | 1.122 | +$890 | 0.90 | 49 |
| High, ratio ≥ 0.8 | 218 / 167 | 76.61% (70.56–81.73%) | 1.009 | +$375 | 4.38 | 0 |
| Low, ratio ≤ 1.0 | 176 / 118 | 67.05% (59.80–73.56%) | 0.707 | -$12,475 | 3.53 | 10 |
| High, ratio ≥ 1.0 | 182 / 136 | 74.73% (67.95–80.48%) | 0.997 | -$115 | 3.65 | 9 |
| Low, ratio ≤ 1.2 | 201 / 144 | 71.64% (65.05–77.42%) | 0.811 | -$8,530 | 4.04 | 4 |
| High, ratio ≥ 1.2 | 109 / 81 | 74.31% (65.38–81.59%) | 0.881 | -$2,770 | 2.19 | 32 |
| Low, ratio ≤ 1.4 | 208 / 154 | 74.04% (67.68–79.52%) | 0.936 | -$2,690 | 4.18 | 2 |
| High, ratio ≥ 1.4 | 76 / 57 | 75.00% (64.22–83.37%) | 0.772 | -$4,295 | 1.53 | 44 |

The 2025 baseline was 169/221 wins (76.47%, Wilson 95% 70.46–81.58%), PF1.003, +$135, and 4.44 trades per five sessions. High ratio ≥0.8 barely changed it. The threshold with the highest full-sample PF among the low/high gates was low ratio ≤0.8, but it averaged less than one trade per five sessions and missed the floor in 49 full weeks.

Three variants passed individually on NQZ6 Q4, the already-inspected selection window: the baseline, high ratio ≥0.8 (which reproduced the same 43 trades), and low ratio ≤1.4 (38/41 wins, 92.68%, PF2.577, 3.94 trades per five sessions, no full week below three). None transferred as a pass across the pooled 2026 windows; NQH6 Q1, NQM6 Q2, and NQU6 Q3 had no full-window passes.

The 2025 chronological split is first 174 sessions for training and the later 75 sessions for transfer. All full/training/later metrics, Wilson intervals, per-week counts, source hashes, and per-contract details are in the machine-readable artifact.

## Reproduction and limits

Run `python -B research/massive_nq_volatility_gate_screen.py` when the 2025/2026 Massive 1m exports exist under `/workspace/nq_validation_data`. It writes `research/massive_nq_volatility_gate_screen.json`. The ATR reference contains only prior completed observations, and the current signal bar is confirmed before the ratio is applied.

All windows were already inspected; the result is a screen, not an untouched holdout. No Pine source change was made. Python order simulation does not establish TradingView compilation or native broker-emulator parity.
