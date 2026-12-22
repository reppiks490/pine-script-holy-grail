# Cross-source 1m candidate and provenance follow-up — 2026-12-22

> **PULSE stop-cap correction:** the manual stop-cap table later in this file is superseded. That runner did not enforce the stated four-hour entry gap and used EMA/PERCENTRANK context instead of PULSE Supertrend/DMI context. The corrected timestamp-shifted and gap-enforced results are in the [PULSE correction handoff](2026-12-22_pulse_timestamp_gap_correction.md).

## Frozen compact candidate

The current lean Pine lead uses confirmed 1-minute Supertrend flips on regular OHLC, a confirmed 20-minute Heikin Ashi direction gate, a 20-point target, an 80-point initial risk cap, and a 360-minute minimum entry gap. The chart is limited to RTH entries and flattens at the RTH close. Replay costs are one NQ contract, $2.50 per side, and two ticks of adverse market/stop slippage.

This is the selected row from a 14,400-setting development screen, not an independently qualified system. The screen reused its five-session later slice.

## Cross-source replay

| Tape/window | Trades | Wins | Win rate | PF | Net | Max closed-trade DD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| User NQ1!, all 16 RTH sessions | 16 | 15 | 93.75% | 16.93 | +$5,575 | $350 |
| User NQ1!, first 11 sessions | 11 | 10 | 90.91% | 11.29 | +$3,600 | $350 |
| User NQ1!, later five sessions | 5 | 5 | 100% | Undefined | +$1,975 | $0 |
| Separate Yahoo NQ=F, six completed RTH sessions | 6 | 5 | 83.33% | 1.223 | +$360 | $1,615 |

The User NQ1! confidence interval is wide (15/16 Wilson 95%: 71.67–98.89%). Its observed ISO-week counts were 5, 5, 5, and 1; the last week is a single Monday because the tape ends September 21. The six-session Yahoo feed returns 5/6 wins, with a 43.65–96.99% Wilson 95% interval. The new source materially weakens the apparent edge.

## Risk-cap sensitivity

All rows keep ST(14, 3.5), the 20m HA gate, TP20, and 360-minute spacing. The only change is the initial risk cap.

| Risk cap | User tape: wins / trades, PF, net, DD | Yahoo tape: wins / trades, PF, net, DD |
| ---: | --- | --- |
| 20 points | 9/16, 1.224, +$650, $910 | 5/6, 4.759, +$1,560, $415 |
| 40 points | 12/16, 1.696, +$1,945, $1,165 | 5/6, 2.423, +$1,160, $815 |
| 60 points | 14/16, 3.534, +$3,965, $1,215 | 5/6, 1.626, +$760, $1,215 |
| 80 points | 15/16, 16.929, +$5,575, $350 | 5/6, 1.223, +$360, $1,615 |

The lowest cap reduces drawdown on the recent feed and badly reduces win rate on the September tape. The 80-point cap ranks best only on the already-screened sample. No universal stop setting is supported.

## Higher-timeframe gate sensitivity

At TP20 / risk cap80, adding a 60-minute standard-candle gate changed the September tape to 11/11 winners and +$4,345, with PF undefined because it had no losing trades. On the separate Yahoo tape it produced 3/4 wins, PF 0.734 and -$430. Combining 10m and 20m HA gates plus 60m standard yielded 9/9 wins on the September tape but only three trades per five sessions; the same combined gate returned 3/4 wins and -$430 on Yahoo. These small samples do not establish a stable filter.

The separate 10m PULSE Evolved / Standard-OHLC lead was also replayed on the two-year MNQ 5m tape, with only the stop input varied. This feed has no 2m bars, so it uses neutral 2m context and is a stress test rather than an exact reproduction of the reported 10m run.

| Stop | Trades | Win rate | PF | Net | Max DD | Late-half win rate / PF / net |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 20 points | 425 | 60.00% | 0.922 | -$5,525 | $10,915 | 60.40% / 0.937 / -$2,090 |
| 40 points | 479 | 75.99% | 1.004 | +$385 | $9,445 | 74.79% / 0.939 / -$2,905 |
| 60 points | 486 | 81.89% | 0.978 | -$2,245 | $11,790 | 82.16% / 0.990 / -$485 |
| 80 points | 490 | 84.08% | 0.895 | -$12,295 | $16,805 | 83.82% / 0.855 / -$8,735 |
| 100 points | 488 | 86.48% | 0.951 | -$5,585 | $17,900 | 85.42% / 0.872 / -$7,645 |

None of these stop caps met the requested accuracy and profitability together. The 40-point cap was nearly break-even overall. Wider caps increased win rate while keeping PF below one and producing large drawdowns.

Across the five caps, 9–15 active ISO weeks had fewer than three trades; zero-trade weeks are excluded from that count. The long replay does not establish a true three-trade weekly minimum.

## Higher-resolution check

The local 1-second NQ OHLC export covers one complete RTH session. The frozen candidate made one trade; the 1-second replay confirmed the same 20-point target and +$395 net as the 1-minute replay, with a more precise exit timestamp. The file contains 51,828 bars and only 44–60 one-second bars per minute. It is sparse OHLC, not a continuous transaction feed. The individual-tick export covers about five minutes outside RTH. Neither source proves a top/bottom tick fill or queue priority.

## GitHub research provenance

- [Icarus-engine/tools/run_sweep_pulse.py](https://github.com/reppiks490/Icarus-engine/blob/main/tools/run_sweep_pulse.py) builds both the 2,000-row PULSE sweep's tune and hold inputs from seeded synthetic tapes. Its positive held-out rows are synthetic mechanism checks, not NQ backtest results.
- [Icarus-engine/docs/CL_LAB.md](https://github.com/reppiks490/Icarus-engine/blob/main/docs/CL_LAB.md) and [docs/CL_PREREG_R2.md](https://github.com/reppiks490/Icarus-engine/blob/main/docs/CL_PREREG_R2.md) record real 10-minute PULSE-derived MNQ replays across 2024–2026. Both documents mark HA and standard-candle variants REJECTED by their TUNE/HOLD gates. HA-fill scores are labeled artifacts.
- [icarus-oracle-blackbox/docs/PHASE22.md](https://github.com/reppiks490/icarus-oracle-blackbox/blob/main/docs/PHASE22.md) reports an eight-date retrospective level test with 0/16 exact extrema and 0/16 within four points across tested models. The document does not establish a predictive formula.
- A scan of the other owned trading/data repositories found no longer NQ 1-minute or tick tape. CME parser and order-book repositories have non-NQ sample material.
- Private f4de Discord content was not available through the connected tools. The supplied alpha attachments remain research leads; they do not provide enough filled trades for the stated annual frequency.

## Decision

No setting in this follow-up supports a long-run claim of 92% accuracy, at least three trades every week, PF 9, or 9:1 profit-to-loss quality. The compact candidate remains experimental and has not been compiled or run in TradingView. No Pine default is changed from these short, conflicting samples.

For the TP20/risk-cap80 bracket, a target win nets about $395 after the modeled commissions; a full 80.5-point adverse stop nets about -$1,615 after slippage and commissions. That payoff requires about 97.35% winners to reach PF9. At 92% wins it implies PF about 2.81. A 20-point cap would reduce a full-stop loss to about $415 and lower the required win rate for PF9, but the tested win rate fell to 83.33% on Yahoo and 56.25% on September. Both the hit rate and the loss tail have to hold together.

Reproducible runners are research/nq_1m_20mha_cap_sensitivity.py and research/nq_1m_gate_sensitivity.py in this repository. The MNQ stress runner is research/mnq_pulse_stop_cap_sweep.py; its aggregate output is research/mnq_pulse_stop_cap_sweep_20261222_summary.json. These scripts require their documented local CSVs and, for the PULSE run, the Icarus-engine checkout. Raw user bars remain outside this public repository. The local one-second detail is in /workspace/nq_1m_candidate_1s_overlap_replay.json.
