# NQZ6 ORB target-size sensitivity — 2026-12-23

## Scope

Test larger target sizes on the fixed 15-minute opening-range breakout family. The first-break rule, stop choices, gate options, costs, and chronological split are held fixed. The later split is reported for transfer analysis and is not used to rank settings.

## Data and grid

- Massive NQZ6 1m data, 2026-10-01 through 2026-12-11, 52 RTH sessions and 70,995 filtered bars.
- Combined export SHA-256 `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`.
- Split: first 36 RTH sessions for training; later 16 sessions for transfer analysis.
- 84 combinations: targets 13/15/20/25/30/40/50 points; stops at the opposite edge, midpoint, 40-point cap, or 80-point cap; no gate, 20m HA, or 10m+20m HA gate.
- Costs: two ticks adverse slippage per market/stop fill, $2.50 commission per side, $20 per NQ point.

## Results

The 84 combinations produced **zero full-window and zero training passes** for 92% wins, PF2.1, and at least three trades per five RTH sessions. Seven combinations passed those numeric thresholds only on the already-seen later split.

The best full-sample and training-PF row was the 15m ORB with no HTF gate and a stop at the opposite range edge:

| Window | Trades / wins | Win rate | PF | Net | Median initial stop risk |
|---|---:|---:|---:|---:|---:|
| Full | 51 / 47 | 92.16% | 1.557 | +$4,960 | 191.5 points |
| Training | 36 / 33 | 91.67% | 1.396 | +$2,760 | 175.25 points |
| Later split | 15 / 14 | 93.33% | 2.140 | +$2,200 | 212 points |

This is a high hit rate with a large stop distance and insufficient full/train PF. The later split is already seen and cannot qualify the configuration. No Pine default changed.

## Reproduction

Run `python -B research/massive_nqz6_orb_target_sensitivity.py` from the repository root when the combined Massive export is present at `/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv`. The runner filters NQZ6 before testing and writes `research/massive_nqz6_orb_target_sensitivity_2026-10-01_to_2026-12-11.json`. Raw bars stay outside the repository.
