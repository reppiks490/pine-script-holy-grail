# Chronological constraint audit — 2026-12-22

## Result

Recounted all 14,400 rows in the existing NQ 1-minute Supertrend/HTF-gate grid. A row passes only when each chronological split independently meets the requested accuracy floor, PF 2.1, and a pace of at least three trades per five observed RTH sessions.

| Minimum win rate in both splits | Settings passing PF ≥ 2.1 and pace ≥ 3/5 sessions in both |
| ---: | ---: |
| 80% | 41 |
| 85% | 5 |
| 90% | 0 |
| 92% | 0 |
| 95% | 0 |

Of all 14,400 settings, 13,720 meet the normalized pace floor in both splits and 1,447 of those also have PF above 1 in both. The joint 90% / PF 2.1 / pace screen has no pass. This directly rules out promoting a pooled or training-only winner from this grid as meeting the stated minimum.

## Near misses

The five rows reaching at least 85% in both splits are highly clustered:

| Supertrend / gate | Target / risk cap | Train wins / trades; PF | Later wins / trades; PF | Full-sample trade-close DD |
| --- | ---: | ---: | ---: | ---: |
| ATR 10, factor 3.5, none | 15 / 80 | 18/20 (90.0%); 7.64 | 7/8 (87.5%); 2.18 | $910 |
| ATR 10, factor 3.5, none | 15 / 100 | 18/20 (90.0%); 7.64 | 7/8 (87.5%); 2.18 | $910 |
| ATR 10, factor 3.5, none | 15 / 60 | 17/20 (85.0%); 2.63 | 7/8 (87.5%); 2.18 | $1,580 |
| ATR 14, factor 4.0, none | 20 / 80 | 17/20 (85.0%); 2.57 | 6/7 (85.7%); 2.12 | $1,615 |
| ATR 14, factor 4.0, none | 20 / 100 | 17/20 (85.0%); 2.23 | 6/7 (85.7%); 2.12 | $2,015 |

The risk-80 and risk-100 ATR-10 rows have identical ledgers in this sample. Their best later-split win rate is 87.5%, below the 90% minimum, and later PF is about 2.18, far below the 9:1 stretch goal. The nominal accuracy is based on only seven wins out of eight later trades. Wilson 95% lower bounds are about 52.9% for 7/8, 48.7% for 6/7, and 69.9% for 18/20; these are too wide to establish a long-run 90% rate.

## Limits

- The source grid covers 16 NQ RTH sessions, split into 11 training and five later sessions.
- The later split was already used during earlier parameter screening. This audit is a reproducible recount, not fresh out-of-sample validation.
- “Three per five sessions” is normalized pace, not a guarantee of at least three trades in every calendar week.
- These rows do not establish live fills, top/bottom tick precision, positive returns on new market periods, or a 9:1 profit factor.
- This audit diagnoses the exact tested 14,400 combinations; it does not test every possible Pine input interaction or every market.

## Reproduction

Run `python -B research/chronological_constraint_audit.py`. The script reads the compressed grid, checks its 14,400-row shape, and writes `research/chronological_constraint_audit_2026-12-22.json`. The JSON records the input and summary hashes, split criteria, joint counts, and each 85% near miss. Grid source: `research/icarus_1m_st_mtf_grid_14400.csv.gz`.
