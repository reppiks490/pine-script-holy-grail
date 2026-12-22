# Causal Mobius zone gate follow-up

Bounded, same-sample zone-gate ablation with the frozen Free Pine candidate. No parameter search was performed.

## Frozen setup

The baseline is the current Free Pine candidate profile, reproduced with the existing NQ 1m OHLC research runner and execution engine:

- 1m Supertrend ATR 14, factor 3.5; confirmed 20m Heikin Ashi direction gate
- Fixed 20 point target; max initial risk 80 points; completed-bar Supertrend trailing
- 360 minute entry spacing; next 1m open; RTH entries and end-of-RTH flatten
- 2 ticks slippage per market fill, $2.50 commission per side, $20/point NQ value

The zone filter uses the pasted Mobius defaults: 5-bar trend period, risk multiplier 0.7, and 0.25 proximity multiplier. Supply/demand boundaries follow the source's rolling-extreme logic. The source's “currentATR” for tolerance is a rounded 5-bar SMA of true range (not Wilder ATR). For the candidate's non-pivot Supertrend event, the signal-bar **low** for long flips and **high** for short flips is used as the zone anchor, matching the original pivot-low/pivot-high anchor as closely as possible. The candidate still enters next bar.

Confirmation-state test updates zones using the confirmed signal bar before applying the filter, matching the pasted script's update-before-signal order. The timing control uses prior-bar zone boundaries and the prior bar's rounded SMA-TR, with the same signal-bar wick anchor. Both are causal.

## Replay result

| Ledger | Trades | Wins | Win rate | Profit factor | Net | Max close-to-close DD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Frozen baseline | 16 | 15 | 93.75% | 16.93 | $5,575 | $350 |
| Updated confirmation-bar zone gate | 1 | 1 | 100% (n=1) | N/A | $395 | $0 |
| Previous-bar zone snapshot | 1 | 1 | 100% (n=1) | N/A | $395 | $0 |

Profit factor is undefined for each gated run because it has no losing trade. The one retained trade is the baseline's 2026-09-08 short (+$395). The gate removes 15 of 16 baseline trades: fourteen winners and the one loss. The $0 drawdown and 100% result at n=1 are not meaningful accuracy/risk evidence.

Weekly entry counts (ET ISO weeks):

| Week | Baseline | Confirmation-state gate | Previous-bar gate |
| --- | ---: | ---: | ---: |
| 2026-W36 | 5 | 0 | 0 |
| 2026-W37 | 5 | 1 | 1 |
| 2026-W38 | 5 | 0 | 0 |
| 2026-W39 | 1 | 0 | 0 |

The zone pass was very restrictive: 451 total 1m flip signals, 219 matching the 20m HA direction, 8 passing the updated-zone proximity rule, 5 passing the previous-bar snapshot; only 2 and 1 respectively also matched the 20m gate. The second confirmation-state/20m pass was at 18:00 ET on 2026-09-15, outside the candidate's RTH entry window. The one RTH opportunity passed both snapshots, so the lagged-zone timing sensitivity did not change the actual trade ledger on this sample.

## What this does and does not show

This exact 0.25 zone gate does not improve the frozen ledger's practical profile on this tape: it reduces 16 trades across 16 sessions to one, below the requested weekly activity. Although it screens out the baseline loss, it also removes almost all baseline winners and most of the baseline net. The one-trade 100% figure is not a reliable accuracy estimate.

The comparison is on the same short sample used to select the candidate profile. It is descriptive and same-sample, not independent out-of-sample validation, not a performance claim, and not TradingView/Pine emulator parity. No parameter or threshold search was performed. The anchor mapping is an explicit proxy because the candidate signal is a Supertrend flip rather than a confirmed pivot. Tick/queue fills and intrabar sequencing are not validated.

## Reproducibility / provenance

Run from the repository root: `python -B research/nq_1m_mobius_zone_gate_followup.py`.

- Runner: `research/nq_1m_mobius_zone_gate_followup.py`, SHA-256 `2a81ebc27e231cc3a3258f8dc074af0fecd66d3aafd3efb48cefd5b5da783937`
- Machine-readable metrics and qualifying signal details: `research/nq_1m_mobius_zone_gate_followup_2026-12-22.json`, SHA-256 `d8f793b89186e29fc96dbb264d853c35a597c4630a2b63a51d50c8bef71625a3`
- Current candidate: `pine/icarus_free_1m_supertrend_candidate.pine`, SHA-256 `5269fbd2de0d12ef8121fc7da9d8ca6ba3afb3ed7699f63ae9001148d110c0d1`
- Existing profile runner: `research/icarus_1m_st_mtf_grid.py`, SHA-256 `2775d04edf7d405f1888c17f6a4c16d804934ec6647ffd990c8e0e6644901bf4`
- Existing execution engine: `research/nq_1m_supertrend_ride_research.py`, SHA-256 `e6b7bf5b0c0cffc7986cf94a58f7bf320bff42e31774f78c9c43c562189c3249`
- 1m standard tape (outside the public repository): SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d` (22,068 bars; 2026-08-30 22:00 UTC to 2026-09-22 01:47 UTC; 16 RTH dates)
- Native 20m HA input SHA-256 `791b48fbe0c50397537d39c25a91fd509093fb722ba4835cc3abc739c8f6817c`; native 60m standard input SHA-256 `0d78edafee6ed71b5ecb8b6b72179531deb4447755f15cb3d77ad9631c9326e5`.
