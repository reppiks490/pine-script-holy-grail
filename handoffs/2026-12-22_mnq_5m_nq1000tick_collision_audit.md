# Five disputed MNQ 5-minute exits checked against NQ 1,000-tick bars

**2 of 5** cases have a sequence in fully contained NQ bars. The other 3 predate the export. No case has verified MNQ first-touch order. The conditional comparison changes only July 23. Both full-period results remain negative under the modeled NQ-equivalent costs.

| Scenario | Wins/trades | Win rate | PF | Net | Max closed-trade DD |
|---|---:|---:|---:|---:|---:|
| Original MNQ stop first | 196/259 | 75.68% | 0.928 | −$5,970 | $13,535 |
| Conditional NQ sequence | 197/259 | 76.06% | 0.952 | −$3,960 | $13,535 |

## What the contained bars show

The stop and target columns give the number of the first fully contained NQ bar to reach each MNQ level, counting from one within the 5-minute interval.

| Entry time ET | Contained | Stop | Target | Conditional exit |
|---|---:|---:|---:|---|
| 2025-04-07 10:00 | 0 | — | — | stop |
| 2026-03-16 15:10 | 0 | — | — | stop |
| 2026-06-11 09:55 | 0 | — | — | stop |
| 2026-07-07 09:30 | 14 | 4 | 10 | stop |
| 2026-07-23 10:35 | 6 | 4 | 1 | target |

- On July 7, the first contained bar starts 2.26 seconds after entry. The excluded bar crossing the open spans the target price, which could have been reached before or after entry. The first contained hit is the stop.
- On July 23, the first contained bar starts 14.30 seconds after entry and reaches the target. Its NQ low extends one tick below the MNQ low. The conditional change from a $1,615 loss to a $395 win adds $2,010.

NQ and MNQ trade separately. Across overlapping regular hours, 1,614 of 13,091 contained NQ bars exceeded their MNQ parent's range. The NQ export contains aggregated OHLC bars and cannot establish individual trades or order fills.

Only bars whose own and next start timestamps both lie inside the 5-minute interval qualify. Missing evidence and simultaneous first touches retain the original stop-first score. There were 0 first touches hitting both levels in one contained bar. Entries, levels, costs and the other trades stay fixed. Run `python -B mnq_5m_nq1000tick_collision_audit.py` to reproduce all periods and hashes.
