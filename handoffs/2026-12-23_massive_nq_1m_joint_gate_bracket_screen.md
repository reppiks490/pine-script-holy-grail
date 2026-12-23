# NQ 1-minute joint HTF/bracket screen — 2026-12-23

## Scope

Screen all eight HTF gate modes exposed by the Pine candidate against five targets, four initial risk caps, and three entry cooldowns. The 1m Supertrend(14, 3.5) signal and execution model stay fixed. Training-only rankings are reported; the later split is not used to choose settings.

## Data and execution

- Massive NQZ6 1m front-month data, `session_end_date` 2026-10-01 through 2026-12-11: 52 RTH sessions and 70,995 filtered bars.
- Raw combined export SHA-256: `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`.
- Chronological split: first 36 sessions for training, final 16 for transfer analysis.
- Gates: none, 10m HA, 20m HA, 10m+20m HA, 60m standard, 10m+60m, 20m+60m, and 10m+20m+60m.
- Targets: 13/15/20/25/30 points; risk caps: 40/60/80/100 points; cooldowns: 240/360/480 minutes.
- Costs: two ticks adverse slippage on market/stop fills, $2.50 commission per side, $20 per NQ point.

## Results

The 480-combination grid produced **zero full-window passes and zero training passes** for the combined 92% win rate, PF 2.1, and at least three trades per five sessions. Twenty-two settings met those numeric thresholds on the later 16-session split; that split was already exposed and cannot qualify a candidate.

The top training-PF row used 20m HA + 60m standard, TP20, risk cap 80, and 480-minute cooldown:

| Window | Trades / wins | Win rate | PF | Net | Trade-close DD |
|---|---:|---:|---:|---:|---:|
| Training | 33 / 29 | 87.88% | 2.273 | +$6,415 | $3,425 |
| Later split | 16 / 11 | 68.75% | 0.552 | -$3,520 | $5,065 |
| Full | 49 / 40 | 81.63% | 1.224 | +$2,895 | $5,065 |

This row had at least three trades in all 10 complete ET weeks. Its later split fails accuracy and PF, and its full result remains below both thresholds. The next training-ranked row (same gate/TP/cooldown, risk cap 100) scored 87.88% / PF2.239 in training and 75.00% / PF0.728 later. No default changed.

## Reproduction

Run `python -B research/massive_nq_1m_joint_gate_bracket_sensitivity.py` from the repository root when the local Massive export exists at `/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv`. The runner writes `research/massive_nq_1m_joint_gate_bracket_sensitivity_NQZ6_2026-10-01_to_2026-12-11.json`. Keep the raw export outside the repository.

This is cross-source development evidence, not an untouched final holdout. The calendar window overlaps earlier 5m research. HTF merge timing and fills still require TradingView verification.
