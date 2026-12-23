# NQ time-of-day gate screen — 2026-12-23

## Question

Does restricting the screened 1m Supertrend lead to fixed ET entry windows improve accuracy and profit factor without breaking the every-full-week trade floor?

## Frozen profile and method

- Supertrend(14, 3.0), confirmed 10m/20m HA and 60m standard gates
- TP13, maximum initial risk100, 480-minute cooldown, strict 09:30 boundary guard
- Two adverse ticks per market side, $2.50 commission per contract side, $20 per NQ point
- Filter on the next 1m entry bar's ET open; include the start and exclude the end
- Fully replay each filtered signal map so skipped signals can change cooldown and later eligibility
- 22 windows were declared before replay: 13 successive 30-minute RTH bins plus nine broad RTH/morning/afternoon windows
- Rank on the first 70% of 2025 sessions (174 sessions); report the later 75 sessions separately

## Results

No window passed the joint 92% win rate, PF2.1, pace, and every-full-week criteria in 2025 full, train, or later splits. No window passed the pooled criteria across the four 2026 contract periods.

For pooled disjoint windows, a full ET week is counted when at least three RTH sessions are observed. This excludes weeks partly outside data windows with zero or two sessions while retaining holiday-shortened weeks with at least three.

| 2025 window | Trades / wins | Win rate (Wilson 95%) | PF | Net | Trades per 5 sessions | Full weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|
| Full RTH, baseline | 221 / 169 | 76.47% (70.46–81.58%) | 1.003 | +$135 | 4.44 | 0 |
| Open to 13:00, best full PF among windows averaging 3+ trades per 5 sessions | 177 / 142 | 80.23% (73.74–85.42%) | 1.189 | +$5,765 | 3.55 | 9 |
| 09:30–10:00, top training-PF rank | 73 / 63 | 86.30% (76.59–92.39%) | 1.581 | +$5,905 | 1.47 | 46 |

The 09:30–10:00 window's first 174 sessions returned 41/46 wins (89.13%, Wilson 95% 76.96–95.27%), PF1.842, and 1.32 trades per five sessions. Its later 75 sessions returned 22/27 wins (81.48%, Wilson 95% 63.30–91.82%), PF1.251, and 1.80 trades per five sessions. It improves accuracy relative to baseline but fails the weekly pace in most full weeks.

Four windows passed individually on NQZ6 Q4, the already-inspected period used to select this lead: full RTH, open to 13:00, open to 14:00, and 10:00 to close. None passed the pooled four-window 2026 transfer. The 10:00-to-close window returned 37/40 wins (92.50%, Wilson 95% 80.14–97.42%), PF2.341, and 3.85 trades per five sessions; this isolated Q4 result does not transfer to the 2025 development splits.

The 2026 source accounting matches the cross-quarter transfer's 225 session total after preserving the contract loader's session calendar. The first run clipped the already-filtered NQU6 RTH calendar a second time; that was corrected before the final artifact was generated.

## Reproduction and limits

Run `python -B research/massive_nq_time_of_day_screen.py` when the documented 2025/2026 Massive exports exist under `/workspace/nq_validation_data`. The runner writes `research/massive_nq_time_of_day_screen.json` with all window, split, contract, cost, weekly, and source-hash details. Raw bars remain outside the repository.

This is a post-selection screen on previously inspected data, not an untouched holdout. It does not change the Pine source. Python order simulation does not verify TradingView compilation or broker-emulator fills.
