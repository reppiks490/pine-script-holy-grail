# Screened lead cross-quarter NQ transfer — 2026-12-23

## Scope

Replay the screened NQ 1m Supertrend lead with the same strict 09:30 boundary guard across four dated NQ contracts and quarters. The lead was selected on NQZ6 Q4, so this is a post-selection transfer screen, not a pristine holdout.

## Frozen lead profile

- Supertrend(14, 3.0)
- Confirmed 10m HA + 20m HA + 60m standard direction gate
- TP13, maximum initial risk100, 480-minute cooldown
- Skip signals closing exactly at 09:30 ET
- Two ticks adverse slippage, $2.50 commission per side, $20 per NQ point

## Contract results

| Window | RTH sessions | Trades / wins | Win rate (Wilson 95%) | PF | Net | Full ET weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|
| NQH6 Q1 2026 | 55 | 49 / 42 | 85.71% (73.33–92.90%) | 1.502 | +$3,580 | 1 |
| NQM6 Q2 2026 | 55 | 47 / 43 | 91.49% (80.07–96.64%) | 2.529 | +$6,630 | 0 |
| NQU6 Q3 2026 | 63 | 49 / 37 | 75.51% (61.91–85.40%) | 0.568 | -$7,180 | 1 |
| NQZ6 Oct–Dec 2026 | 52 | 43 / 42 | 97.67% (87.94–99.59%) | 11.769 | +$9,800 | 0 |

Across these disjoint windows, the lead pooled 164/188 wins (87.23%; Wilson 95%: 81.71–91.27%), PF1.443, and +$12,830 across 225 sessions. The pooled trade pace is 4.18 trades per five sessions; two of 42 full ET weeks had fewer than three. No continuous drawdown is asserted because the windows are discontinuous.

The lead is strong on NQZ6 Q4, close to the hit-rate threshold on NQM6 Q2, and weak on NQH6 Q1 and NQU6 Q3. The NQZ6 period drove parameter selection, and the windows overlap broad prior 5m research, so this is transfer evidence rather than an untouched final holdout.

On NQU6 Q3, the 70/30 chronological split returned 28/35 wins (80.00%), PF0.645, and -$3,925 across the first 44 sessions, then 9/14 wins (64.29%), PF0.414, and -$3,255 across the later 19 sessions. Full-window trade-close drawdown was $7,435. The quarter met average pace at 3.89 trades per five sessions, but one full ET week had only two trades. The Q3 file has 100,738 rows across the monthly exports; 86,540 active NQU6 rows were used after contract/date filtering.

Coverage note: the Massive NQZ6 export has a 60-minute 1m data gap from 15:00 to 16:00 ET on 2026-11-11. CME's official calendar lists normal Veterans Day trading, so this is not modeled as an early close. The screened lead exited its 2026-11-11 trade at 11:26 ET; its aggregate result is unchanged when the false 15:00 override is removed. Other profiles held across the gap are not fully verifiable from this export.

The top 20 NQH6 training-ranked profiles, the NQH6 full-pass row, and the NQZ6-selected lead were then evaluated across all four windows. None passed the pooled thresholds, and no profile passed the full-window thresholds in more than one of the four periods. The best pooled PF remained the NQZ6-selected lead at 87.23% / PF1.443. See `research/massive_nq_lead_top_profile_transfer.py` and its JSON result.

## Data provenance

| Contract window | Filtered bars | SHA-256 |
|---|---:|---|
| NQH6 Q1 | 75,238 | `b648edff94e17887434415372886019d46ee910acc362aa6e8ad589f9ba9fc13` |
| NQM6 Q2 | 77,023 | `40980a8c73709853790aaf50e03816a4c53a94aca7f0c943aab0715d1fb1155d` |
| NQU6 Q3 (Jun 20–Sep 18) | 86,540 active rows (100,738 in source file) | `9dbc65fa3aae23dd6d0a4c759a5c53c51d43c76f52f9b04770c2e6d6a6f23c24` |
| NQZ6 Q4 | 70,995 | `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3` |

Raw bars stay outside the repository.

## Reproduction

Run `python -B research/massive_nq_lead_quarter_transfer.py` when the four local Massive exports are present at the paths recorded in the runner. It writes `research/massive_nq_lead_quarter_transfer_2026.json` with per-period metrics and provenance. The Q3 window uses the June 20–September 18 active NQU6 contract from `/workspace/nq_validation_data/nqu6_q3_2026_full_1m.csv`.

Run `python -B research/massive_nq_lead_top_profile_transfer.py` to transfer the NQH6 Q1 training-ranked settings and selected lead across the same four windows.

The screened lead is not qualified for deployment. Native TradingView compilation and broker-emulator parity remain unverified.
