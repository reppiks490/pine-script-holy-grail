# NQH6 Q1 transfer screen for the screened lead — 2026-12-23

## Purpose

Test whether a 1-minute NQ parameter search on the Q1 2026 NQH6 contract transfers to the later NQZ6 stress period. Both periods use Massive 1-minute aggregates. The strict 09:30 boundary guard is applied to match the screened Pine lead.

## Data

- NQH6 Q1 source file: `/workspace/nq_validation_data/nqh6_q1_2026_1m_v2.csv`, 75,238 eligible bars, session_end_date 2026-01-02 through 2026-03-19, 55 RTH sessions; source file SHA-256 `b648edff94e17887434415372886019d46ee910acc362aa6e8ad589f9ba9fc13`.
- NQZ6 transfer: 52 RTH sessions, 2026-10-01 through 2026-12-11; raw export SHA-256 `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`.
- The NQZ6 export has no 1m bars from 15:00 to 16:00 ET on 2026-11-11, although CME's official calendar lists normal Veterans Day trading. The screened lead's NQZ6 11/11 trade exited at 11:26, but grid rows with open positions across that hour are not fully verifiable.
- The NQH6 period overlaps older broad 5m NQ-equivalent research; this is a cross-contract transfer check, not an untouched final holdout.

## Grid and results

The 3,456-row grid varied four Supertrend lengths, four factors, all eight Pine HTF gate modes, three targets, three risk caps, and three cooldowns. NQH6 rankings used its first 70% of RTH sessions only; NQH6 later-split and NQZ6 transfer metrics did not rank candidates.

| NQH6 Q1 screen | Count |
|---|---:|
| Full-window passes | 1 |
| Training passes | 2 |
| Later-split numeric passes | 35 |

The only full-window pass was length20/factor3.5, no HTF gate, TP13, risk100, and 480-minute cooldown. It returned 51/55 wins (92.73%) and PF2.358 full, but training was 34/38 (89.47%) at PF1.572. It therefore does not clear train and full together.

That NQH6 full-pass configuration transferred poorly to NQZ6: 44/52 wins (84.62%), PF0.864, and -$1,765 full; training was 30/36, PF0.854. The screened NQZ6 lead (14/3.0, 10m+20m+60m, TP13/risk100/480m) also failed on NQH6 Q1: 42/49 wins (85.71%), PF1.502, with later 14/17 at PF0.778.

## Conclusion

The current screened lead is contract-sensitive. The NQH6 grid produced isolated full or train winners, but no configuration passed both Q1 splits and transferred to NQZ6. The 35 later-split numeric passes are a repeated-search result and do not support promotion.

## Reproduction

Run `python -B research/massive_nqh6_transfer_screen.py` when both Q1 NQH6 and Q4 NQZ6 exports are available at the paths recorded in the script. It saves the training-ranked candidates, all passing rows, and transfer results in `research/massive_nqh6_transfer_screen_2026q1_to_nqz6_2026q4.json`. Raw futures bars stay outside the repository.
