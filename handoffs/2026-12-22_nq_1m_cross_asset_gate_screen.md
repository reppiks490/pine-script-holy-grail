# NQ cross-asset 20m HA gate screen

**Status: development screening only.** This is a predeclared five-case comparison on a short shared archive. The later date slice has already been viewed as part of screening and is not an untouched validation set.

## Frozen candidate and data

The NQ candidate was held fixed: standard 1m NQ Supertrend(14, 3.5) flip, confirmed NQ 20m HA direction gate, next 1m open, TP20 points, Pine Supertrend-based stop capped at 80 points, 360-minute entry spacing, RTH entries, EOD flat, 2 adverse ticks per market side, $2.50 commission per side, and $20 per NQ point.

The archive contains 6060 NQ RTH 1m bars across 16 sessions. The exact 8-symbol timestamp intersection includes 3612 of those RTH timestamps. Cross-asset states are joined only from completed 20m HA bars, require an exact current 1m timestamp in the relevant source, and are discarded if the last completed context is more than one 20m interval stale.

The chronological split is 70/30 by observed RTH date: development 2026-08-31 through 2026-09-14; later slice 2026-09-15 through 2026-09-21.

## Results

Trades / win rate / PF / net / max trade-close DD; each sample is short and its weekly pace is descriptive.

| Case | Full sample | 70% earlier dates | 30% later dates | Gate-qualified NQ flips |
|---|---:|---:|---:|---:|
| nq_20m_ha_baseline | 16 / 93.8% / 16.93 / $5,575 / $350 | 11 / 90.9% / 11.29 / $3,600 / $350 | 5 / 100.0% / ∞ / $1,975 / $0 | 57 |
| nq_plus_es_20m_ha | 15 / 86.7% / 4.63 / $4,025 / $760 | 10 / 90.0% / 10.16 / $3,205 / $350 | 5 / 80.0% / 2.08 / $820 / $760 | 54 |
| nq_plus_ym_20m_ha | 13 / 76.9% / 2.12 / $2,090 / $760 | 10 / 80.0% / 2.87 / $2,060 / $750 | 3 / 66.7% / 1.04 / $30 / $760 | 44 |
| nq_plus_es_and_ym_20m_ha | 13 / 76.9% / 2.12 / $2,090 / $760 | 10 / 80.0% / 2.87 / $2,060 / $750 | 3 / 66.7% / 1.04 / $30 / $760 | 44 |
| nq_plus_two_of_es_ym_gc_si_pl_pa | 15 / 86.7% / 4.63 / $4,025 / $760 | 10 / 90.0% / 10.16 / $3,205 / $350 | 5 / 80.0% / 2.08 / $820 / $760 | 54 |

None of the four added cross-asset gates improved the baseline point accuracy in this sample. ES and the two-of-six gate each had 86.7% full-sample accuracy with $760 max trade-close DD, compared with the baseline's 93.75% and $350. YM and ES+YM each had 76.9% and $760 DD. ES and the two-of-six cases happen to share aggregate metrics here, but their trade lists differ.

## Risk and trade count notes

The next table gives 95% Wilson lower bounds, average entries per five observed RTH sessions, and mechanically annualized session-PnL Sharpe / Sortino / Calmar. The risk ratios are highly unstable with this few sessions and are not account-return estimates.

| Case | Full Wilson lower | Full trades / 5 sessions | Weeks with ≥3 trades | Full Sharpe / Sortino / Calmar | Earlier 70% | Later 30% |
|---|---:|---:|---:|---:|---:|---:|
| nq_20m_ha_baseline | 71.7% | 5.00 | 3 | 29.70 / 63.21 / 250.88 | 23.13 / 49.23 / 235.64 | — / — / — |
| nq_plus_es_20m_ha | 62.1% | 4.69 | 3 | 11.81 / 19.09 / 83.41 | 19.00 / 43.83 / 209.78 | 5.04 / 7.66 / 54.38 |
| nq_plus_ym_20m_ha | 49.7% | 4.06 | 3 | 5.03 / 7.38 / 43.31 | 7.56 / 11.91 / 62.92 | 0.20 / 0.28 / 1.99 |
| nq_plus_es_and_ym_20m_ha | 49.7% | 4.06 | 3 | 5.03 / 7.38 / 43.31 | 7.56 / 11.91 / 62.92 | 0.20 / 0.28 / 1.99 |
| nq_plus_two_of_es_ym_gc_si_pl_pa | 62.1% | 4.69 | 3 | 11.81 / 19.09 / 83.41 | 19.00 / 43.83 / 209.78 | 5.04 / 7.66 / 54.38 |

The JSON also includes expectancy, average win/loss, daily session-PnL rows, same-day spacing, weekly counts, and individual simulated trades. The baseline recorded 16 total trades over four observed ISO weeks, with 3 weeks showing at least 3 trades; the last observed week contains only one archive session. It does not establish recurring weekly frequency.

Stop/target collisions in the same 1m bar resolve stop-first. OHLC data does not identify intrabar sequence or queue position. These results are not live-market evidence and do not substantiate the user's long-run accuracy, trade frequency or profitability thresholds.

## Frozen baseline parity

Against the previously supplied frozen replay control, this run's NQ-only baseline parity is **exact**. Expected: 16 trades, 15 wins, 93.75% win rate, PF 16.93, net $5,575, max trade-close DD $350. Observed: {"max_trade_close_drawdown_usd": 350.0, "net_usd": 5575.0, "profit_factor": 16.928571428571427, "trades": 16, "win_rate_pct": 93.75, "wins": 15}.

Full JSON (including source hashes, coverage, session metrics, and trade rows): `nq_1m_cross_asset_gate_screen_2026-12-22.json`.
