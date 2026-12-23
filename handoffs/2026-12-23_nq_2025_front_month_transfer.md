# 2025 NQ 1m front-month transfer — 2026-12-23

## Scope and data handling

Replay the screened NQ 1m Supertrend lead across the 2025 front-month chain. Each contract has its own indicator warmup; signals are allowed only inside that contract's active-front-month date window. Raw Massive bars stay outside the repository.

| Contract | Active front-month window ET | Standardized bars | SHA-256 |
|---|---|---:|---|
| NQH5 | 2025-01-01–2025-03-20 | 74,062 | `1d5bb207ebd3d1ae734851c8dc530eb34e72f0989e8086aa34dbebc98852cdec` |
| NQM5 | 2025-03-21–2025-06-19 | 99,702 | `cef2d8eb4e8d59cc05e360b4cff22f22986eb6178be023a96be7e757020fa4a3` |
| NQU5 | 2025-06-20–2025-09-18 | 97,754 | `f9920759e39e8c47dedb25db78bb3800aafc919c1ec8334ab4a7541e8fc80077` |
| NQZ5 | 2025-09-19–2025-12-18 | 97,501 | `f62b95b84391fc8378faddc0be2925ac6bec38fe336d03f9ca68ee0f40b4cc87` |
| NQH6 | 2025-12-19–2025-12-31 | 21,999 | `9bfdc620703a1cbba86aab97b5f3db05276dd8bb908e60346fbaeacca5bbaecc` |

The 2025 period includes 249 observed RTH sessions. Source file hashes, time ranges, and per-contract diagnostics are recorded in `research/massive_nq_2025_lead_transfer.json`.

An attempt to extend training with NQH4 January 2024 and NQZ4 December 2024 Massive 1m aggregates returned zero records for both queries. No 2024 1m result is included; this does not imply a provider-wide retention limit.

The RTH-only ORB input is `/workspace/nq_validation_data/nq_2025_front_month_rth_1m.csv`: 95,253 standard 1m rows, SHA-256 `b72f76d92d0ef7e8d758f4c87ba352e83e5a26bc5cd72cbf461ee63a6c7b9167`.

## Fixed lead result

Frozen profile: Supertrend(14, 3.0), confirmed 10m+20m HA and 60m standard directions, TP13, risk cap100, 480-minute cooldown, and the strict 09:30 boundary guard. The order model applies two adverse ticks per market side, $2.50 commission per side, and $20 per NQ point.

| Window | Sessions | Trades / wins | Win rate | PF | Net | Trade-close DD | Trades / 5 sessions |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 full front-month chain | 249 | 221 / 169 | 76.47% | 1.003 | +$135 | $8,460 | 4.44 |
| First 70% (train) | 174 | 151 / 115 | 76.16% | 1.055 | +$1,530 | $7,100 | 4.34 |
| Later 30% | 75 | 70 / 54 | 77.14% | 0.908 | -$1,395 | $6,230 | 4.67 |

The full-sample Wilson 95% interval is 70.46–81.58%. Mean win was $253.85 and mean loss was $822.40. Session-close equity drawdown was $8,460 (8.00% of peak equity); annualized close-to-close Sharpe 0.055, Sortino 0.062, and Calmar 0.017 are descriptive. All 51 full ET weeks had at least three completed trades; the minimum was three.

The 2025 front-month result passes the observed weekly pace but fails the accuracy and PF thresholds. This is post-selection transfer evidence, not untouched final validation: the selected lead came from 2026 NQZ6, and these dates overlap prior broad 5m MNQ proxy research.

## Bracket sensitivity

Forty-eight fully replayed TP/risk combinations used the fixed lead signal profile across the same 2025 front-month chain. The screen varied targets 13, 15, 20, 25, 30, and 40 points and risk caps 15, 20, 25, 30, 40, 60, 80, and 100 points. Zero combinations passed accuracy, PF, pace, and weekly-frequency thresholds in the full, training, or later slice.

The top training-ranked bracket was TP25/risk25. It returned 119/221 wins (53.85%), PF1.196, +$9,505, and $4,510 trade-close DD full-year; its later slice was 36/70 wins (51.43%), PF1.024, and +$400. The higher net does not approach the win-rate or PF goals.

## Time-exit sensitivity

Ten full-replay variants tested no timer and maximum holds of 5, 10, 15, 20, 30, 45, 60, 90, and 120 minutes. A timed exit fires at the first available RTH 1m open after the hold limit, honoring stop/target gaps first and applying two adverse ticks to a market exit. Zero passed in full, train, or later data. The top training-ranked hold (30m) returned 168/221 wins (76.02%), PF0.979, -$920 full-year and 52/70 wins (74.29%), PF0.810, -$3,060 later. This manager is not added to Pine.

## Break-even stop sensitivity

Twenty fully replayed variants armed a break-even stop only after a confirmed 1m bar reached a 4/6/8/10/13-point favorable excursion; stop locks were 0/1/2/4 points and became active on the next bar. Zero variants passed the combined thresholds in full, train, or later data. The top training-ranked setting (trigger6/lock2) returned 160/221 wins (72.40%), PF0.978, -$585 full-year and 46/70 wins (65.71%), PF0.726, -$2,585 later. The break-even manager is not added to Pine.

## Profile transfer screen

A 3,456-setting Supertrend/gate/bracket/cooldown grid ranked only on NQH5's first 70% of sessions. The top 20 training profiles were fully replayed across the 2025 active-contract chain. None passed the combined thresholds in the full-year period, its chronological train split, or its later split. The strongest training-ranked row (14/2.0, 10m+60m gate, TP13/risk80/480m) fell to 71.72% / PF0.999 over 244 trades full-year and 72.22% / PF1.078 over the later 72 trades.

See `research/massive_nq_2025_top_profile_transfer.py` and `research/massive_nq_2025_top_profile_transfer.json` for all rows and per-contract details.

## Overnight direction ablation

A predeclared overnight drift factor used standard OHLC from the prior 18:00 ET open through the 08:29 ET close. Every mode reduced the full-year pace below three trades per five sessions and remained below PF1.02:

| Gate | Trades / wins | Win rate | PF | Net | Pace / 5 sessions | Full ET weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|
| No overnight gate | 221 / 169 | 76.47% | 1.003 | +$135 | 4.44 | 0 |
| Keep non-opposed drift (≥0 signed points) | 140 / 104 | 74.29% | 0.889 | -$3,300 | 2.81 | 22 |
| Require aligned drift (>0) | 139 / 104 | 74.82% | 0.921 | -$2,270 | 2.79 | 23 |
| Require ≥10 aligned points | 130 / 100 | 76.92% | 0.994 | -$150 | 2.61 | 27 |
| Require ≥20 aligned points | 118 / 92 | 77.97% | 1.012 | +$265 | 2.37 | 31 |

The stricter gates improve hit rate slightly but fail both PF and the weekly pace floor. The factor is not added to Pine. All mode metrics and chronological splits are in `research/massive_nq_2025_lead_transfer.json`.

## Overnight-range breakout

A 60-case screen used the 18:00–08:29 ET overnight high/low, a first RTH close beyond that range aligned with the selected confirmed HTF direction, TP13, risk caps20–100, and 12:00/14:00/15:00 last-signal cutoffs. Zero rows passed full/train/later. The best full row (10m+20m HA+60m standard, 15:00 cutoff, risk100) returned 165/212 wins (77.83%), PF1.079, +$3,075, and 4.26 trades per five sessions; three full ET weeks were below three. See `research/massive_nq_2025_overnight_range_screen.py` and its JSON result.

## Direction ablation

Keeping only one Supertrend signal side also reduced the 2025 trade pace below the contract floor. Long-only returned 90/124 wins (72.58%), PF0.857, -$3,830, and 2.49 trades per five sessions; 25 full ET weeks had fewer than three trades. Short-only returned 89/112 wins (79.46%), PF1.149, +$2,915, and 2.25 trades per five sessions; 31 weeks fell below three. The later split weakened short-only PF to 0.669. Neither side is promoted.

## Opening-range alternative

The 30-case ORB screen compared 5m/15m opening ranges, five stop modes, and no/20m/10m+20m HA gates. Zero passed in full, train, or later split. The best full PF was the 15m opposite-edge stop with the 10m+20m HA gate: 78/84 wins (92.86%), PF1.998, +$9,935, and a 98.5-point median initial stop. Its pace was only 1.69 trades per five sessions, with 21 full ET weeks below three. The no-gate 15m opposite-edge row was 89.43% / PF1.055 over 246 trades.

A 24-case follow-up used a “first gate-aligned break” policy for the 15m ORB: it continued scanning after a rejected break, then took the first break aligned with the 10m+20m HA gate. It varied the last signal time from noon through 15:00 ET and six stop modes. Zero rows passed full/train/later. The top full row (outer stop, noon cutoff) was 138/147 wins (93.88%), PF1.946, and 2.95 trades per five sessions; 21 weeks had fewer than three. Extending to 14:00 raised pace to 3.41, but 14 weeks remained short, PF was 1.745, and the later slice was 88.68% / PF0.992.

## Opening-gap fade alternative

A 40-case no-HTF screen faded the previous RTH close to the current 09:30 open gap, entered at the next 1m open, and used TP13 with 10–100-point risk caps. Roll mornings were skipped. Zero combinations passed full, train, or later thresholds. The best full PF row (10-point minimum gap, risk80) returned 194/230 wins (84.35%), PF0.851, -$8,670, and 4.62 trades per five sessions; later was 56/67 wins (83.58%), PF0.804, and -$3,485. This exploratory rule also omits the HTF gate.

## RSI(2) mean-reversion screen

A 27-case RSI(2) cross-back screen varied 5/95, 10/90, and 15/85 thresholds; no gate, 20m HA, or the full 10m+20m HA+60m standard gate; and 20/40/80-point initial risk caps. TP13 and 480-minute spacing were fixed. Zero passed full, train, or later thresholds. The best full row (5/95, full HTF gate, risk40) returned 176/236 wins (74.58%), PF1.009, +$415, and 4.74 trades per five sessions; later was 59/73 (80.82%), PF1.414, and +$4,405. This is exploratory transfer evidence and was not ported to Pine.

## VWAP reclaim screen

A 36-case volume-weighted VWAP-reclaim screen used HLC3 VWAP reset each ET RTH session. It entered after a 10/20/30-point excursion crossed back through VWAP, with no/20m/full HTF gates and 20/40/60/100-point risk caps. Zero passed full, train, or later thresholds. The best full row (30-point excursion, 20m gate, risk100) returned 144/167 wins (86.23%), PF1.405, +$10,590, and 3.35 trades per five sessions; 11 full ET weeks had fewer than three. The later split was 44/50 (88.00%), PF1.265, and +$2,350. See `research/massive_nq_2025_vwap_reclaim_screen.py` and its JSON result.

## Early closes and Pine status

The screened Pine lead and Python replay calendar include early closes observed in the 2025–2026 1m exports, including 2025-12-24 at 13:15 ET. CME's official 2026 calendar does not list Veterans Day as an early close, and the E-mini Nasdaq-100 product spec lists regular hours that day. The NQZ6 Massive export has no 1m bars from 15:00 to 16:00 ET on 2026-11-11; this is treated as a data gap, not a scheduled close. The screened lead trade that day exited at 11:26, so removing the false 15:00 close did not change the lead's 43-trade result. Other profiles with open positions across that gap are not fully verifiable. The schedule regression test passes, and the other session's parity branch remains separate and untouched.

Official schedule/source: [CME Group Holiday and Trading Hours](https://www.cmegroup.com/trading-hours) and the E-mini Nasdaq-100 product specifications linked there.

Native TradingView compilation remains unverified. A browser attempt failed with `the gaas-browser node_repl sandbox cannot be disabled`; LocalCommander reported its paired device offline. The output JSON marks no TradingView compile or broker-emulator certification.

The current screened-lead hash `6eff41f78aa7ce225f33a9efc2cf6416bb8f526f4d445a3e6f5bb9bd51e52898` passed the local line-based Pine validator with zero diagnostics. PineTS 0.13.1 ran 5,520 NQZ6 bars with zero warnings, matched 22,080 plot slots, and produced an exact four-trade ledger match with the Python extended-chart replay. The prior revision (with an invalid Nov 11 15:00 close override) ran 70,995 NQZ6 bars with 283,980 matching plot slots and an exact 43-trade match; the latest revision has not yet been replayed over that full tape. The harness source is on the separate `codex/pine-order-tick-parity-20261222` branch at `b0a9768`; it was used from a temporary copy and that branch was not modified. Native TradingView and RTH-chart parity remain unverified.

## Reproduction

With the standardized 2025 data files present under `/workspace/nq_validation_data`, run:

```sh
python -B research/massive_nq_2025_lead_transfer.py
python -B research/massive_nq_2025_top_profile_transfer.py
python -B research/massive_nq_2025_orb_transfer.py
python -B research/massive_nq_2025_gap_fade_screen.py
python -B research/massive_nq_2025_rsi2_screen.py
python -B research/massive_nq_2025_vwap_reclaim_screen.py
```

All six scripts write derived JSON only; the raw/standardized bar files remain outside the repository. The lead runner includes bracket, overnight-direction, one-sided, break-even, and time-exit ablations.
