# Fixed Supertrend candidate on longer NQ and MNQ development data

**Reject the fixed candidate.** Across the 4 instrument and cost combinations, 4 lost money, 4 fell below 92% wins and 4 had average losses more than twice the average win. The feeds cover the same underlying market and dates, so pooling them would overstate the evidence.

The scoring window runs from 2024-09-23 through 2025-11-07 inclusive, with 291 scheduled RTH dates. Earlier extended-hours bars initialize the indicators. All periods here are development data.

## Full-window results

Slippage is in adverse ticks per market or stop fill. PF uses net trade outcomes. Dollar figures are USD.

| Contract | Ticks | Wins / trades | Win rate (Wilson 95%) | PF | Net | Mean win / loss | Expectancy | Weeks ≥3 / covered |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NQ | 2 | 221/323 | 68.42% (63.16–73.25%) | 0.9674 | -2,900.00 | 389.66 / -872.70 | -8.98 | 58/58 |
| NQ | 4 | 219/323 | 67.80% (62.52–72.66%) | 0.9253 | -6,910.00 | 391.07 / -889.95 | -21.39 | 58/58 |
| MNQ | 2 | 215/323 | 66.56% (61.25–71.49%) | 0.7778 | -2,146.00 | 34.95 / -89.44 | -6.64 | 59/59 |
| MNQ | 4 | 211/323 | 65.33% (59.98–70.31%) | 0.7170 | -2,909.00 | 34.94 / -91.79 | -9.01 | 59/59 |

## Chronological development splits

The historical cutoff is 2025-10-01 UTC. Each RTH date falls entirely on one side of it.

| Contract | Ticks | Before cutoff, wins / trades | PF | Net | From cutoff, wins / trades | PF | Net |
|---|---:|---:|---:|---:|---:|---:|---:|
| NQ | 2 | 201/291 | 0.9790 | -1,680.00 | 20/32 | 0.8662 | -1,220.00 |
| NQ | 4 | 199/291 | 0.9344 | -5,460.00 | 20/32 | 0.8449 | -1,450.00 |
| MNQ | 2 | 194/290 | 0.7777 | -1,938.00 | 21/33 | 0.7794 | -208.00 |
| MNQ | 4 | 191/290 | 0.7226 | -2,561.00 | 20/33 | 0.6679 | -348.00 |

## Equity risk

| Contract | Ticks | Trade-close DD | Session-close DD | 1m marked DD | Sharpe | Sortino | Calmar |
|---|---:|---:|---:|---:|---:|---:|---:|
| NQ | 2 | 16,475.00 | 16,475.00 | 16,592.50 (14.96%) | -0.19 | -0.22 | -0.17 |
| NQ | 4 | 18,915.00 | 18,915.00 | 19,022.50 (17.23%) | -0.51 | -0.59 | -0.35 |
| MNQ | 2 | 2,790.00 | 2,790.00 | 2,800.00 (2.78%) | -1.74 | -1.93 | -0.67 |
| MNQ | 4 | 3,400.00 | 3,400.00 | 3,409.00 (3.39%) | -2.31 | -2.52 | -0.75 |

Equity starts at $100,000. Minute marks include open P&L less entry commission and realized fills. They omit intraminute extremes. Daily returns include zero-trade sessions. Sharpe uses population volatility and Sortino uses downside RMS against zero, both annualized over 252 sessions. Calmar divides compounded annual growth by maximum session-close percentage drawdown.

## Coverage and frequency

All 59 Monday–Friday weeks are counted, including any with no trades. The weekly floor uses weeks with every scheduled minute. Dated exceptions follow both feeds, without independent verification against an exchange calendar. January 9, 2025 has bars through 09:29 ET only before the break.

| Local RTH exception | Dates |
|---|---|
| 13:00 ET close | 2024-11-28, 2025-01-20, 2025-02-17, 2025-05-26, 2025-06-19, 2025-07-04, 2025-09-01 |
| 13:15 ET close | 2024-11-29, 2024-12-24, 2025-07-03 |
| No RTH | 2024-12-25, 2025-01-01, 2025-01-09, 2025-04-18 |

Weeks missing any scheduled minutes stay in P&L and the ledger but drop out of the weekly floor calculation. Missing extended-session bars can affect reconstructed indicators even when RTH coverage is complete.

- NQ lacks 13:37, 13:38 ET on 2025-08-29 (2025-W35).

The working range is 160–200 trades per year. The pace column scales all observed trades over calendar weeks.

| Contract | Ticks | Minimum in covered weeks | Zero-trade weeks | Trades / 52 weeks | Shortest same-day gap (min) |
|---|---:|---:|---:|---:|---:|
| NQ | 2 | 4 | 0 | 284.7 | 360 |
| NQ | 4 | 4 | 0 | 284.7 | 360 |
| MNQ | 2 | 4 | 0 | 284.7 | 360 |
| MNQ | 4 | 4 | 0 | 284.7 | 360 |

## Model and limits

The Python model uses extended-session standard 1m Supertrend(14, 3.5) flips and the last completed 20m Heikin Ashi direction. UTC-aligned 20m HA and 60m standard bars are rebuilt from available minutes. Only the 20m direction gates entries. Market orders fill at the next available RTH bar open. Opposite flips can close positions even when reversal is blocked. The model cancels orders and flattens at the dated session close. One contract targets 20 points with an 80-point initial risk cap and 360-minute submission spacing. The first bracket uses a two-tick projection in both cases. Later stops rebase to the fill and trail. Same-minute ties use stop first. Touched targets assume limit fills. Market and stop fills incur two or four ticks of 0.25 points, plus $2.50 commission per side on every trade. NQ uses $20 per point and MNQ uses $2. TradingView compilation, queue position and broker fills remain unverified.

P&L assumes sufficient capital and margin for every one-contract fill. The pre-fix Pine v6 declaration inherited 100% margin, which would block NQ entries at $100,000 on these dates. Python does not simulate margin rejection, liquidation or broker requirements.

NQ is labelled continuous adjusted. Back-adjustment is inferred and the roll formula is unverified. MNQ uses Branden Morris outright contracts selected by highest previous-session volume. Roll discontinuities and differing adjustment policies may affect indicators. No additional adjustment or synthetic bars were applied. Neither feed establishes TradingView parity.

## Reproduction

Run from the repository root with the prepared development files in one directory.

```sh
python -B research/long_baseline.py --data-dir ../nq-public-research/development
```

| Prepared file | SHA-256 |
|---|---|
| `nq_1m.csv` | `5e8198dc553ee962ed8a9f1e9f29bcf2df1d5b94e647d4323e6e7fa89c1995aa` |
| `mnq_1m.csv` | `cad4660172dc2fd99eaa1baf9f9aff21adf60e433494f5ad9f7a6338d2314292` |

The [JSON](../research/long_baseline.json) includes complete weekly counts, source and trade-ledger digests, exit counts, spacing, payoff, loss streaks, split intervals and drawdown in dollars, points and percent. The [runner](../research/long_baseline.py) publishes aggregates only.
