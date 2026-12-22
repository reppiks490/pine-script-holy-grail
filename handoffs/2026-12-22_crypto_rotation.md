# One-position Binance USD-M rotation

**Reject all six finalists.** The primary reversal rule gained 3,297 USDT in discovery and lost 2,349 USDT later. It retained only 60 USDT after modeled slippage and before 2,409 USDT in fees on the later sample. The trend family alone remained profitable in that sample, with PF 1.197 and 29 missed weeks out of 63.

The [earlier replay](2026-12-22_binance_um_crypto_st_gate_replay.md) and [ten-symbol expansion](2026-12-22_binance_um_crypto_st_gate_expansion.md) tested the same markets independently with Supertrend. This new study asks whether capital should follow or fade the strongest move relative to BTC and ETH. It uses a single account and chooses at most one of eleven altcoins at each decision. It tests no NQ claim.

## Data and model

The [runner](../research/crypto_rotation/rotation.py) verified local archive bytes against the official hashes recorded in both [original](../research/binance_um_crypto_archive_manifest_20261222.json) and [expansion](../research/binance_um_crypto_expansion_archive_manifest_20261222.json) manifests. It checked a complete UTC one-minute grid and regular OHLC in every symbol. No network requests, volume-based universe selection or symbol-specific tuning. The existing universe can still have survivorship bias.

- **Discovery** covers Jan 1, 2024 through Sep 30, 2025. Each contract has 920,160 scored minutes over 639 days. Dec 2023 supplies warmup. The three consecutive folds start Jan 1 and Aug 1, 2024 and Mar 1, 2025.
- **Later comparison** covers Oct 1, 2025 through Dec 21, 2026. Each contract has 643,680 scored minutes over 447 days. Sep 2025 supplies warmup. Folds start Oct 1, 2025, Apr 1, 2026 and Oct 1, 2026. Both scored periods have prior research exposure. The later comparison is a development check.
- The [discovery file](../research/crypto_rotation/2026-12-22_screen.json) froze six rules and a primary before the [later run](../research/crypto_rotation/2026-12-22_challenge.json). No positions cross the split. Records include fold results, per-asset outcomes, net payoff, tails, risk measures, benchmarks, slippage stress and completed trades by ET calendar week. The two partial edge weeks of each period are identified and excluded from the frequency gate. The 286 discovery and 468 later archive checks shared 13 September 2025 archives, giving 741 distinct verified files.

## How to reproduce the primary signal in Pine

At 08:05 UTC, use the close of the 08:04 bar and the close 240 minutes before it. Require BTC and ETH returns to have the same nonzero sign. For each alt, subtract the average of those two reference returns from the alt's percentage return. Express the difference in basis points. Compute the root mean square of 24 consecutive hourly return differences ending **before** the four-hour move, using the same two references. Floor that hourly scale at 20 bps, then multiply by two. Divide the four-hour difference by this scale.

Select the largest absolute standardized difference, breaking ties alphabetically. Require magnitude at least 1.4. Short an outperformer or buy an underperformer. Enter at the next ordinary open. From the slipped entry, a completed one-minute close up 4% in the trade direction or down 2% triggers a next-open market exit. Otherwise exit at 11:50 UTC. No resting bracket or assumed intrabar fill. A triggering close can lead to a losing fill.

A Pine indicator could use 13 synchronized symbols to rank eleven candidates. A chart strategy can place simulated orders only in its chart instrument. Keep global position accounting outside Pine and verify synchronized feeds, execution and plan limits before any use. No Pine compilation or live validation was attempted.

## Screen design and costs

The screen tested following and fading the strongest absolute difference, and four more families. Use the sign of either the average BTC/ETH move or the ETH-minus-BTC move. Trade in that direction on the strongest aligned alt (leader) or the strongest opposing alt (laggard). Multiply the residual by the appropriate sign before ranking. A positive threshold rules out an empty side.

Five lookbacks of 1, 4, 12, 24 or 48 hours use square-root-of-hours scaling. Four strength cutoffs are 0.8, 1.4, 2 and 3. Filter by agreement between BTC and ETH, by a 15-minute alt move in the trade direction, or leave unfiltered. Evaluate at 00:05, 08:05, 16:05 UTC or all three. Target/stop triggers in basis points are 75/75, 150/100, 250/150 or 400/200. The 225-minute time cap keeps every trade inside a four-hour interval. Consecutive opportunities are 480 minutes apart, including across dates. A separate trade-by-trade replay checks every finalist and benchmark against vectorized exits, P&L and funding boundaries.

Use 10,000 USDT fixed entry notional on 100,000 USDT initial equity. Charge 5 bps on each side's traded value and slip each market fill 2 bps adversely. Base exposure avoids standard four- and eight-hour funding timestamps. Exact historic funding schedules and lot sizes are unverified. The first stress doubles slippage. Combined stress also delays entry one minute with the same flatten time, raises each fee to 6 bps and deducts another 2 bps per position for possible funding. Fractional quantities, no leverage, no queue, spread, liquidation or impact model beyond slippage.

## Selection

There were 1,440 distinct signed entry sequences and 5,760 distinct closed-position ledgers. Require 50 trades in each discovery fold. For each fold, divide mean daily net P&L by daily standard deviation and multiply by √365. Rank by the minimum of these ratios plus half their mean, minus the share of full weeks below three trades and the distance outside 160–200 trades per year divided by 150. All three folds informed the ranking.

Of 3,692 eligible portfolios, 166 made money and 816 met the weekly floor. None met both weekly and annual frequency objectives. None reached PF 2.1 or even 85% wins. All six family leaders were retained, including the two with negative discovery P&L.

Tables give wins over whole closed positions, win rate and two-sided 95% Wilson interval. The next column gives chronological fold counts. Misses count full ET weeks with fewer than three completions. Net and combined stress are in USDT. Wilson intervals ignore selection and dependence.

### Discovery

| Signal | Wins (rate, interval) | Folds | PF | Net | Misses / 91 | Per year | Stress |
|---|---|---|---:|---:|---:|---:|---:|
| Trend | 129/264 (48.86%, 42.89–54.87) | 42/87 · 50/95 · 37/82 | 1.178 | +2,989 | 39 | 150.8 | +551 |
| **Fade** | 185/366 (50.55%, 45.45–55.64) | 61/125 · 55/111 · 69/130 | 1.179 | +3,297 | 9 | 209.1 | +637 |
| Index leader | 177/395 (44.81%, 39.98–49.74) | 58/131 · 59/129 · 60/135 | 1.159 | +4,334 | 9 | 225.6 | +687 |
| Index laggard | 177/398 (44.47%, 39.67–49.38) | 61/140 · 56/127 · 60/131 | 0.919 | −1,346 | 14 | 227.3 | −4,413 |
| ETH leader | 185/393 (47.07%, 42.19–52.01) | 58/129 · 55/122 · 72/142 | 1.048 | +1,054 | 9 | 224.5 | −1,835 |
| ETH laggard | 78/185 (42.16%, 35.28–49.37) | 18/54 · 31/63 · 29/68 | 0.905 | −1,211 | 58 | 105.7 | −3,767 |

### Later comparison with rules unchanged

| Signal | Wins (rate, interval) | Folds | PF | Net | Misses / 63 | Per year | Stress |
|---|---|---|---:|---:|---:|---:|---:|
| Trend | 92/185 (49.73%, 42.60–56.87) | 41/77 · 35/72 · 16/36 | 1.197 | +1,975 | 29 | 151.1 | +471 |
| **Fade** | 112/241 (46.47%, 40.28–52.78) | 49/99 · 43/97 · 20/45 | 0.811 | −2,349 | 11 | 196.8 | −4,165 |
| Index leader | 113/270 (41.85%, 36.12–47.81) | 47/113 · 44/109 · 22/48 | 0.833 | −2,846 | 3 | 220.5 | −5,569 |
| Index laggard | 144/327 (44.04%, 38.76–49.46) | 67/137 · 52/130 · 25/60 | 0.797 | −2,890 | 2 | 267.0 | −5,137 |
| ETH leader | 119/282 (42.20%, 36.58–48.03) | 63/120 · 34/111 · 22/51 | 0.813 | −3,179 | 5 | 230.3 | −5,068 |
| ETH laggard | 64/153 (41.83%, 34.31–49.75) | 29/60 · 25/62 · 10/31 | 0.657 | −2,884 | 37 | 124.9 | −4,107 |

## What failed

The primary lost 9.75 bps per trade on the later dates despite a pace of 197 trades per year. Only one position reached the 4% close threshold. There were 29 stop triggers and 211 scheduled exits. Average win and loss were +90.00 and −96.34 USDT, payoff 0.93, worst loss 338.32 and longest loss streak six. The full-week counts were two weeks with one trade, nine with two, 15 with three, 19 with four, 13 with five and five with six. Just three alts made money. Trading the same signals in BTC or ETH instead lost 2,536 or 1,736 USDT. Doubling slippage to four bps per fill increased the rotation loss to 3,210 USDT.

Primary realized and daily drawdown reached 4,075 USDT (4.01%). Marking at minute closes and exits increased that to 4,125 USDT (4.05%). Annualized Sharpe, Sortino and Calmar were −1.11, −1.47 and −0.48, based on daily account returns over 365-day years with a zero hurdle. The short record and selection bias limit these ratios. Intraminute losses could be larger.

**Secondary diagnostic.** The trend rule followed the strongest four-hour relative move at 00:05 UTC above the same 1.4 threshold, requiring the alt's trailing 15-minute return to agree with the direction. It used the same 400/200 bps triggers and a 03:50 UTC cap. It earned 10.68 bps per position on the later dates. That much extra fixed round-trip cost would erase the gain. Its marked drawdown reached 2,476 USDT (2.40%). The seven profitable alts included LTC, the largest contributor. Excluding LTC's trades without replacing them left +1,298 USDT. BTC and ETH controls returned −44 and +281 USDT. Performance weakened across the three folds, from +1,782 to +651 to −457 USDT. Selecting this secondary after seeing those dates would consume the same evidence twice.

## Reproduction

Workshop revision at start `110b9b74f30072b79f3e8126105b7283ebf016a1`. Runner SHA-256 `c079a870d33f0f6c335d469746bd1ed7184877d70ed9f6f8644ef7e6bbc1ae03`. Discovery SHA-256 `b309fa5fa474cb023cedc0e0f551f133501c106fe3e548329190ef4028447e6d`, embedded in the later result. Python 3.12.14, pandas 2.2.3 and NumPy 2.3.5. Preserve the two original archive cache directories, supplying their common parent with `--cache` if moved from `/tmp`. The runner reads only local files and rejects changed saved outputs.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -B research/crypto_rotation/rotation.py screen
python -B research/crypto_rotation/rotation.py challenge
python -B -m unittest research.crypto_rotation.test_rotation -v
```
