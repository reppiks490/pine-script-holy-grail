# NQZ6 opening-range breakout alternative — 2026-12-23

## Scope

Test the previously reviewed opening-range breakout mechanism on the NQZ6 1-minute stress tape, after filtering the combined Massive export to NQZ6 only. This is a separate entry family from the Supertrend-flip candidate.

## Rule and data

- Range: first 5 or 15 RTH minutes; first 1m close outside the range is the only signal for that day; no entry at or after noon ET.
- Target: 13 NQ points. Stop modes: opposite range edge, range midpoint, or 20/40/80-point cap on outer-edge risk.
- Gates: none, 20m HA Supertrend, or 10m+20m HA Supertrend (14, 3.5), using the latest confirmed direction.
- Entries: next 1m open with two ticks adverse slippage; stop-first same-bar ordering; $2.50 commission per side; $20 per point.
- Data: Massive NQZ6 1m, 2026-10-01 through 2026-12-11, 52 RTH dates. Combined export SHA-256 `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`; the NQZ6-only temporary standard-bar view SHA-256 `aedad04320bc077a142dd4dc2d0b511e10234c85c029b6f7660c018be584c2f3`.
- Chronological split: 36 training sessions through Nov 19; later 16 sessions begin Nov 20.

## Results

The 30 fixed ORB combinations produced **zero full-window passes and zero training passes** for 92% win rate, PF2.1, and at least three trades per five sessions. One later-split row passed those numeric thresholds, but the dates were already examined in the earlier NQZ6 gate/bracket screens.

The best full-window hit rate used the 15m range, opposite-edge stop, and no HTF gate:

| Window | Trades / wins | Win rate | PF | Net | Median initial stop distance | Max initial stop distance |
|---|---:|---:|---:|---:|---:|---:|
| Full | 51 / 47 | 92.16% | 1.346 | +$3,080 | 191.5 points | 598.5 points |
| Train | 36 / 33 | 91.67% | 1.206 | +$1,440 | 175.25 points | 598.5 points |
| Later split | 15 / 14 | 93.33% | 1.850 | +$1,640 | 212 points | 464.5 points |

This row meets the frequency floor in the 10 complete ET weeks, but the loss size makes PF miss. The only later-split numeric pass used the 15m range with midpoint stop and no gate: full 44/51 (86.27%, PF1.199), training 30/36 (83.33%, PF0.916), and later 14/15 (93.33%, PF3.543). The later result does not transfer back to training and is not a qualification result.

The ORB runner exits on the last observed RTH bar. Its handling of a missing final bar does not match the current Pine deadline catch-up logic, so the replay is a fixed-rule screen, not deployment parity.

## Reproduction

Run `python -B research/massive_nqz6_orb_stress.py` when the combined Massive export is present at `/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv`. The runner filters NQZ6 before creating its temporary input and writes `research/massive_nqz6_orb_stress_2026-10-01_to_2026-12-11.json`. Raw bars stay outside the repository.
