# NQ 1m Supertrend ride research handoff

## Artifacts

- Research runner: `/workspace/nq_1m_supertrend_ride_research.py`
- Full result grid: `/workspace/nq_1m_supertrend_ride_results.json`
- HTF timing audit: `/workspace/nq_1m_supertrend_htf_timing_audit.md`
- HA HTF gate diagnostic: `/workspace/nq_1m_supertrend_ha_gate_diagnostic.json`
- Frequency-control screen: `/workspace/nq_1m_supertrend_frequency_screen.json`
- 1m / 30s / 1s execution A/B: `/workspace/nq_1m_supertrend_execution_resolution_ab.json`
- No raw bar file was copied or uploaded.

## Data used

The runner uses the latest tick-aligned NQ continuous 1m export from the local chart archive:

- Archive member: `chart_types.zip :: Csv files for different chart types/CME_MINI_DL_NQ1!, 1 3.csv`
- 22,068 bars, 2026-08-30 22:00 UTC through 2026-09-22 01:47 UTC
- SHA-256: `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`
- Validation: no duplicate or out-of-order timestamps, no OHLC violations, and all OHLC prices are on the NQ 0.25-point tick grid.
- The chart export contains 16 observed weekday RTH dates. This is only about three weeks of usable 1m history.

The chronological split uses the first 11 observed RTH dates for training (2026-08-31 through 2026-09-14) and the last 5 for holdout (2026-09-15 through 2026-09-21). These five holdout sessions cannot establish stable yearly results.

## Design screened

Regular 1m OHLC drives a 10-period, 3-factor Supertrend. A confirmed 1m direction flip queues an entry at the next contiguous 1m open during 09:30–16:00 ET. Context variants either include weekday overnight bars through 08:30 ET plus RTH bars, or update indicators only during RTH. Confirmed 10m, 20m and 60m Supertrend directions are tested individually and in combinations as gates; the results file also reports ungated trades by the count of agreeing higher timeframes.

The ride stop starts at the 1m Supertrend line, capped by the tested maximum initial risk. It ratchets after each completed bar in the trade's direction. An opposing 1m flip exits at the next open, with an allowed direction gate reversing there. Every position closes at the final observed RTH bar of that date. Targets are 13, 15, 18, 20, 25, 30, 40 and 50 points; risk caps are 20, 30, 40, 60, 80 and 100 points.

Results assume one NQ contract, $20 per point, 2 ticks adverse slippage on market/stop fills and $2.50 commission per side. If a 1m bar touches both stop and target, the stop is assumed first. Split metrics use entry dates and are not annualized.

## Screen findings

No screened setup reached 87% win rate on the five-session holdout. Every configuration generated 14 to 48 holdout trades over those five sessions, above the requested 3–4 trades per week pace. No candidate held a 2.1 profit factor across both splits.

The best lower-of-split profit-factor result in the corrected 768-row grid was RTH-only context with a 20m gate, 15-point target and 60-point maximum initial risk:

| Split | Trades | Win rate | Net | Profit factor | Max closed-trade drawdown |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train, 11 sessions | 45 | 75.56% | $4,190 | 1.72 | $2,050 |
| Holdout, 5 sessions | 21 | 71.43% | $1,465 | 1.49 | $1,410 |

The strongest holdout accuracy was 78.26% for overnight context with a 60m gate, TP 13 and risk cap 60 or 80. The risk-80 version had 49 train trades (77.55%, +$3,080, PF 1.47) and 23 holdout trades (78.26%, +$1,840, PF 1.67). It produced about 23 trades per five RTH sessions.

The largest holdout net result was overnight context, 20m+60m gates, TP 50 and risk cap 60: holdout 17 trades, 52.94% wins, +$3,295, PF 1.67. Training lost $3,040 with 38.71% wins, so this is not a stable selection.

No candidate reached 87% win rate in the five-session holdout, and none held a 2.1 profit factor in both splits. All configurations generated 14–48 holdout trades in five sessions, far above the 3–4 trades-per-week target.

## Frequency controls

The frequency screen holds the overnight+RTH 60m gate, TP 13 and risk cap 80 fixed. Cooldowns start at the most recent entry and block reversals as well as new entries; exits stay active.

| Entry control | Train trades / 5 sessions | Train win / net / PF / DD | Holdout trades / 5 sessions | Holdout win / net / PF / DD |
| --- | ---: | --- | ---: | --- |
| None | 22.27 | 77.55% / $3,080 / 1.47 / $2,800 | 23 | 78.26% / $1,840 / 1.67 / $1,310 |
| 60-minute cooldown | 17.73 | 71.79% / $530 / 1.08 / $3,055 | 18 | 88.89% / $3,235 / 4.83 / $425 |
| 120-minute cooldown | 12.73 | 82.14% / $2,155 / 1.58 / $2,275 | 12 | 83.33% / $1,235 / 1.94 / $890 |
| 240-minute cooldown | 8.64 | 73.68% / $530 / 1.17 / $1,955 | 9 | 100% / $2,295 / undefined / $0 |
| 360-minute cooldown | 5.00 | 90.91% / $1,395 / 2.21 / $1,155 | 6 | 100% / $1,530 / undefined / $0 |
| One entry per RTH day | 5.00 | 90.91% / $1,395 / 2.21 / $1,155 | 5 | 100% / $1,275 / undefined / $0 |

The slower controls cut activity but still exceed 3–4 entries per five sessions. Holdout values of 100% are only 5–9 trades and do not establish accuracy.

## HA context and execution-resolution checks

The separate HA diagnostic compares 10m/20m higher-timeframe Supertrend gates built from Heikin Ashi candles. It keeps entries and fills on standard 1m OHLC, with the conservative HTF timing rule. For RTH-only 20m-gated TP13 / risk40, standard HTF context produced train 45 trades, 77.78%, +$4,095, PF 1.85; holdout 21 trades, 71.43%, +$335, PF 1.10. HA context produced train 47 trades, 82.98%, +$5,855, PF 2.43; holdout 20 trades, 75%, +$1,150, PF 1.43. The holdout is still only five sessions.

On the exact 30s overlap (8 RTH sessions, 3,120 1m bars, 6,240 30s bars), all aggregated OHLC matched. The 1m baseline and 30s stop/target replay both had 35 trades, 71.43% wins, +$315 net, PF 1.052 and $2,805 max drawdown. Entry times, exit reasons, exit prices and PnL matched on all 35; 14 exit timestamps became more precise within the minute.

The 1s overlap contains one RTH session (390 1m bars, 22,769 one-second bars); all 390 one-minute OHLC aggregates matched, though only 177 minutes had all 60 second bars. Both replays had 3 wins, +$765 net and no losses; the 1s replay refined all three exit timestamps. This one-session check is not enough to judge strategy performance.

## How to read the result

The 60m gate and overnight context lead a few short-sample statistics, but accuracy and trade pace miss the target. The subbar A/B did not change outcomes on these overlaps. Treat all results as a design screen; the full 1m history is only three weeks and the holdout is five sessions.

Rerun with:

```bash
python /workspace/nq_1m_supertrend_ride_research.py \
  --output /workspace/nq_1m_supertrend_ride_results.json
```
