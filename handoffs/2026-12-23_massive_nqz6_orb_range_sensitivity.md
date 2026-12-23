# NQZ6 ORB range-length sensitivity — 2026-12-23

## Scope

Test the 5/15/30/60-minute opening ranges documented by the pinned ORB source, with fixed 13-point target, five stop modes, and three predeclared HTF gate modes. NQZ6 is filtered from the combined Massive export before replay.

## Data and method

- NQZ6 1-minute Massive aggregates, 2026-10-01 through 2026-12-11, 52 RTH sessions; combined export SHA-256 `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`.
- Chronological split: 36 training sessions; later 16 sessions begin Nov 20.
- 60 combinations: four ranges × five stop modes (opposite edge, midpoint, 20/40/80-point cap) × three gates (none, 20m HA, 10m+20m HA).
- Costs: two ticks adverse slippage per market/stop fill, $2.50 commission per side, $20 per point.

## Results

Pass counts for 92% wins, PF2.1, and at least three trades per five sessions were **zero full-window, one training, one later-split**. The full-window pass also required no full ET week below three trades.

The lone training pass was 30m range, no HTF gate, opposite-edge stop:

| Window | Trades / wins | Win rate | PF | Net | Median / max initial risk |
|---|---:|---:|---:|---:|---:|
| Train | 33 / 32 | 96.97% | 19.429 | +$7,740 | 195 / 812.25 points |
| Later split | 14 / 11 | 78.57% | 0.230 | -$9,380 | 312.25 / 466.5 points |
| Full | 47 / 43 | 91.49% | 0.870 | -$1,640 | 238 / 812.25 points |

The ten full ET weeks each had at least three trades. The training hit rate and PF collapse in the later split, and the oversized stop tail drives the full result negative. This is a clear overfit and is not a candidate for Pine deployment.

The lone later-split pass was 15m range, midpoint stop, no gate: later 14/15 (93.33%, PF3.543), but training 30/36 (83.33%, PF0.916) and full 44/51 (86.27%, PF1.199). It is not a transferable result.

## Reproduction

Run `python -B research/massive_nqz6_orb_range_sensitivity.py` when `/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv` exists. The runner filters to NQZ6 and writes `research/massive_nqz6_orb_range_sensitivity_2026-10-01_to_2026-12-11.json`. Raw data stays outside the repository.

This window overlaps prior NQ research and is not an untouched holdout. The ORB runner's last-observed-RTH-bar exit also needs native session-close parity testing.
