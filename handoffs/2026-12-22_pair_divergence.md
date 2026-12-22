# NQ entries from disagreement with ES

**Reject all six rules.** The rule chosen on 2022 turned a $45,010 gain into a $2,975 loss in the separate 2026 replay. Its profit factor fell from 1.669 to 0.955. It cleared the weekly floor both times but exceeded 200 trades per 52 weeks. Only five of its 144 trades in 2026 hit the 150-point limit. Time exits accounted for 106 trades. A large limit distance says little about how often the strategy captured that move.

This is a standalone cross-market experiment, separate from the Supertrend preset. The [runner](../research/pair_divergence/pairs.py) chose one configuration per family on 2022 and wrote the [dated freeze](../research/pair_divergence/2026-12-22_frozen.json) before loading the [2026 challenge](../research/pair_divergence/2026-12-22_challenge.json). The latter embeds the freeze digest. Both windows are now used. Other research already overlaps 2026. Treat this as a development check. The separate historical reserve was never used.

## Data and selection

| ET window inclusive | Source | Matched RTH minutes | Sessions including shortened | Weeks | Second half begins |
|---|---|---:|---:|---:|---|
| Jan 10–Nov 11, 2022 | paired22 | 84,330 | 219 including 6 short | 44 | Jun 13 |
| Jan 12–Aug 7, 2026 | replay26/seconds | 57,210 | 149 including 5 short | 30 | Apr 27 |

See [source notes](../research/market_sources/README.md). Each source uses regular UTC one-minute opens. The 2022 timestamp convention is inferred. Each root uses the prior session's highest-volume contract. ES rolled a day ahead of NQ on Mar 14. Keep that date and reset all features, positions and levels each RTH date, with no return across a roll. The 2026 series aggregate observed 15-second bars. Exact rolls and within-minute coverage are unverified. No synthetic interpolation. Require each scheduled minute in both files. The schedule assumes 09:30–16:00 ET weekdays, shortened days through 12:59 and no RTH on Good Friday. Dated exceptions and SHA-256 of each CSV header plus only the selected rows are in each report's `sample`. The entire annual file is never parsed for prices. All weeks include holidays and zeros.

**Screening, 2022 only.** Six families × four lookbacks (3, 8, 15, 30 minutes) × four strength thresholds × four filters × three time windows gave 1,152 signal configurations. Nine target/stop pairs gave 10,368 runs, with 1,124 distinct signed entry sequences and 10,022 distinct closed-position ledgers. Of these, 3,465 passed the weekly floor. None passed both that floor and the annual band. At 136 or more trades (the 160/year pace over 44 weeks), none reached PF 2.1, 85% wins or 92% wins.

- Fade the difference in percentage returns, the difference in volatility-standardized point moves, or the NQ point move left over after a rolling ES regression hedge. For the last two, calibrate variance and covariance on 30 one-minute changes ending before the move. The hedge slope is covariance divided by ES variance. Scale residual moves by residual standard deviation times the square root of the lookback.
- Follow ES when NQ's standardized move in that direction is at most 40% of ES's move. Alternatively, fade one market sweeping a prior extreme and closing back across it while the other fails to break its own prior extreme.
- Use no further filter, directional close location in the outer 35% of the bar, NQ volume above the prior 15-minute mean, or an NQ close through the previous high or low in the trade direction. Normal fill windows are 10:00–11:59, 13:00–15:44 or 10:00–15:44 ET, capped 16 minutes before scheduled close. The code defines all thresholds and nine brackets spanning 13–150 point targets.
- Require 55 trades per half to rank. Score with the weaker half PF plus 0.25 times the sum of both PFs plus half the win fraction, minus half the fraction of weeks below three and the distance outside 160–200 annualized trades divided by 250. Both halves informed selection.

## Measured full replays

One NQ, $20 per point, 0.25-point tick, $2.50 commission per side. Enter on the next open after synchronized closes. Apply two adverse ticks to market and stop fills. Anchor the bracket to the slipped fill. A stop gap uses the adverse open plus slippage. Limit touches fill at the limit with no price improvement. Known opens precede ambiguous intrabar touches, then stop first. Flatten at the open 45 minutes after entry or five minutes before scheduled close, whichever comes first. Same-date entries require 240 minutes between actual fills. The six finalists all use windows too short for a second entry. Whole positions count once after costs. The scalar replay checked every signed entry, exit minute, collision count and net amount against the vectorized replay.

Tables show profitable trades over all completions with two-sided 95% Wilson intervals. Half counts are chronological. Misses count weeks below three trades. Stress combines four ticks, one tick of target penetration and one extra minute to enter. Separate cost and penetration runs, all weekly counts, risk measures and exit breakdowns are in the JSON. The intervals assume independent trials and omit selection bias.

### 2022 after selection

| Signal | Wins (rate, interval) | Halves | PF | Net USD | Misses / 44 | Per 52 weeks | Stress USD |
|---|---|---|---:|---:|---:|---:|---:|
| Relative | 86/150 (57.33%, 49.33–64.97) | 48/82 · 38/68 | 1.279 | +7,410 | 12 | 177.3 | −3,070 |
| Volatility | 118/139 (84.89%, 78.01–89.90) | 63/78 · 55/61 | 1.637 | +11,555 | 14 | 164.3 | +7,635 |
| Regression | 71/127 (55.91%, 47.22–64.24) | 35/60 · 36/67 | 1.529 | +24,170 | 19 | 150.1 | +22,280 |
| ES leads | 113/138 (81.88%, 74.62–87.42) | 62/74 · 51/64 | 1.333 | +7,050 | 12 | 163.1 | −825 |
| NQ sweep | 100/191 (52.36%, 45.30–59.32) | 48/92 · 52/99 | 1.540 | +19,710 | 1 | 225.7 | +12,550 |
| **ES sweep** | **123/210 (58.57%, 51.81–65.02)** | 61/105 · 62/105 | 1.669 | +45,010 | 0 | 248.2 | +38,830 |

### 2026 with frozen rules

| Signal | Wins (rate, interval) | Halves | PF | Net USD | Misses / 30 | Per 52 weeks | Stress USD |
|---|---|---|---:|---:|---:|---:|---:|
| Relative | 24/44 (54.55%, 40.07–68.29) | 5/12 · 19/32 | 1.142 | +1,180 | 24 | 76.3 | −1,480 |
| Volatility | 90/118 (76.27%, 67.84–83.04) | 32/51 · 58/67 | 0.947 | −1,290 | 5 | 204.5 | −9,385 |
| Regression | 45/85 (52.94%, 42.43–63.19) | 18/43 · 27/42 | 0.998 | −90 | 11 | 147.3 | +3,320 |
| ES leads | 80/104 (76.92%, 67.95–83.97) | 33/47 · 47/57 | 0.911 | −1,970 | 4 | 180.3 | −5,780 |
| NQ sweep | 60/132 (45.45%, 37.21–53.96) | 28/63 · 32/69 | 1.166 | +4,960 | 2 | 228.8 | −5,385 |
| **ES sweep** | **69/144 (47.92%, 39.92–56.02)** | 32/72 · 37/72 | 0.955 | −2,975 | 0 | 249.6 | −3,170 |

The 2026 primary averaged −$20.66 net, with +$909.57 per win, −$876.47 per loss and 1.04 payoff. Four ticks alone lost $5,425. Six weeks had four trades and 24 had five. The worst loss was $1,515 and the longest loss streak was nine. Trade and session-close drawdown both reached $16,585 (829.25 points, 15.60%). Minute closes plus realized fills reached $18,275 (913.75 points, 16.97%), up from $8,515 in 2022. Annualized Sharpe, Sortino and Calmar were −0.19, −0.28 and −0.32 on $100,000 starting capital with 252 sessions per year and zero hurdle. These short-sample ratios are unstable. Marks omit intraminute excursions, margin and queue risk.

## Pine translation for diagnostics only

Use a regular 1m NQ chart and aligned 1m ES bars with gaps preserved, no lookahead. At a confirmed close for a next-open fill from 13:00 through 15:44 ET, buy NQ when ES dips below the lowest low of the **preceding eight** bars by at least 0.1 times the sample standard deviation of the preceding 30 ES close changes, ES closes above that prior low, and NQ stays at or above its own prior eight-bar low. Mirror at highs for shorts. Cancel simultaneous directions. Use a 600-tick profit and 300-tick stop bracket from fill, and the time exits above. This primary already loses after baseline costs in 2026.

The highest 2026 net came from a secondary rule identified **after** seeing the comparison. Swap the sweeping instrument to NQ, use 30 prior bars, retain 0.1 standard deviations of the sweeping instrument, require NQ volume above the prior 15-minute mean, and use 120/80 ticks. Holding fills fixed, another $37.58 per completed trade erases the gain. The stressed loss and two missed weeks argue against promoting it. Neither rule was compiled or validated for Pine fill parity. This test does not establish live edge, market depth or a benefit from adding ES to an existing strategy.

## Reproduce

Starting workshop revision `b26d1aa7e95c675001f2775331a34253cf464cf2`. Standalone runner SHA-256 `37e02d36e100afa21d02668f3fb10c4a1421770490946b31e8b8b453e9dbec65`. Freeze SHA-256 `35bb0a8805dcd52c1adf73c4f3aac8d62f830debd27ba3830005aa18d611fd68`. Python 3.12.14, NumPy 2.3.5 and pandas 2.2.3. Use the private prepared inputs. The commands verify existing results byte for byte.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -B research/pair_divergence/pairs.py screen --data-dir /workspace/nq-public-research
python -B research/pair_divergence/pairs.py challenge --data-dir /workspace/nq-public-research
python -B -m unittest discover -s research -p 'test_*.py'
```
