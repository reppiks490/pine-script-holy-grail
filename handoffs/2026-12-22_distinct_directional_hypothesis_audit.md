# Distinct directional hypothesis audit — 2026-12-22

## Result

There is one plausible *unvalidated* directional hypothesis left to specify: **the completed 60-minute Initial Balance (IB) close relative to its midpoint predicts the first post-IB break direction**. This is materially different from the tested 5m/15m ORB, direct Supertrend-flip, 5m EMA pullback, raw overnight-direction, generic clock-window, sweep/reclaim, and cross-asset direction rules. It is not established as a tradeable edge; it is a candidate for a one-rule falsification test.

The 10m PULSE source already cites this concept from an external NQ-statistics study (2,571 sessions) and uses the bias only as a soft score modifier. The current repository has not shown an independent, preregistered replay of this precise **60-minute IB midpoint -> first IB boundary break** rule. The claim needs independent verification. The small 1m NQ tape and longer 5m MNQ tape have both been used extensively elsewhere, so neither can be called a clean final holdout.

## Frozen rule

All times are `America/New_York`; prices and fills are standard OHLC. Do not recompute or tune any constants after outcomes are read.

1. For each regular session, form `IB_high`, `IB_low`, and `IB_mid = (IB_high + IB_low)/2` from standard 1-minute bars opening 09:30 through 10:29 ET. Freeze the values at the 10:30 close. Skip a session if a required bar is missing or a boundary is malformed.
2. Set the sole directional prior at 10:30: `bias = +1` if the 10:30 close is strictly above `IB_mid`; `bias = -1` if strictly below; equality means no trade.
3. From 10:30 through 15:30 ET, detect the first **1-minute close** beyond either frozen IB boundary. A close above `IB_high` is an up-break; a close below `IB_low` is a down-break. Wick-only penetrations do not count, avoiding reliance on unknown intrabar touch order.
4. Take at most one trade per ET date, only if that first break agrees with `bias` **and** the last fully completed 10-minute and 20-minute Heikin-Ashi Supertrends (ATR 14, factor 3.5) agree with the break direction as of the signal bar's open. If the first break is opposite to the bias or either HTF gate disagrees, the day is finished: no later attempt.
5. Submit a market entry at the next 1-minute open. Define the stop as the closer of the frozen IB midpoint and 40 NQ points from the fill; if the IB-midpoint distance exceeds 40 points, use a 40-point cap. (In other words, long stop is `max(IB_mid, entry-40)` and short stop is `min(IB_mid, entry+40)`, rounded to tick.) Set a fixed 20-point limit target. No stop is widened. Flatten any open trade at the last regular-session close. If a 1m bar touches both stop and target, score stop first. The one-trade-per-day rule satisfies the minimum four-hour spacing rule by construction.

The candidate has a fixed 20-point target (above the 13-point floor), a maximum initial risk of 40 points, and no adjustable inputs. At a 1:2 reward-to-risk ratio at the maximum stop, it can only meet the requested PF floor if realized accuracy and costs are strong; the numbers must be measured, not inferred from the cited source.

## Test sequence and sample boundaries

**Stage A — directional claim only:** On a tape with complete 1m regular-session bars, measure whether the 10:30 sign predicts the *first* post-10:30 IB boundary close-break. Report all complete sessions, including ties, missing data, and days where neither boundary breaks by 15:30. Include the raw proportion, two-sided 95% Wilson interval, and a date-by-date ledger. Do not condition the denominator on days that eventually break a boundary without also reporting the unconditional coverage.

**Stage B — trade rule:** Only if Stage A is positive with a two-sided 95% Wilson lower bound above 50%, replay the frozen one-trade-per-day rule above using the same fixed cost model as the other NQ screens: one NQ, $20/point, $2.50 per side, two adverse ticks on market/stop orders, no adverse slippage on a resting target, conservative stop-first 1m collisions, and session flattening. Report both gated and ungated first-break controls. No parameter search, alternate IB duration, or stop/target ladder is allowed in this experiment.

The available long sample `mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv` supports a **coarse 5m MNQ proxy** only; it cannot establish the 1m signal, exact 1m entry, or 1m stop/target ordering. Its 2025-10-01 split is already contaminated by extensive prior strategy screens. The 16-session NQ 1m export can check bar semantics but is far too short and already searched. Any results on these tapes are development diagnostics only.

For final qualification, collect a new, timestamped, same-feed 1m NQ/ES/RTY data period beginning no earlier than 2026-10-05, with a verified full Globex warm-up for each session, and freeze the source/hash before replay. Require at least 160 completed trades across at least 40 complete ET weeks before making an annual-frequency/accuracy claim. Since samples of 160–200 trades only support a 92% true-accuracy lower bound if the observed rate is extremely high, use the exact binomial Wilson criterion rather than rounding: the two-sided 95% Wilson lower bound must be at least 92% (154/160 or 192/200 are the approximate minimum observed wins at those sample sizes). After the first result is observed, the holdout is consumed and cannot be relabeled independent.

## Predeclared pass/fail

Pass only if one frozen configuration, without selection on the final period, clears **all** of these:

- At least 160 final-period completed trades, and 160–200/year pace; at least three completed trades in every complete ET week.
- Two-sided 95% Wilson lower bound on net-winning trades >= 92% (gross target tags alone do not count as wins if the final trade is net-negative after costs).
- Net profit factor >= 2.1 after the stated costs; report expectancy and average win/loss alongside it.
- Peak-to-trough closed-equity drawdown <= $5,000 on fixed $100,000 initial equity, with no profit protection or stop fill assumptions that require unavailable intrabar data.
- Positive net expectancy and PF >= 1.5 when adverse market/stop slippage is doubled to four ticks per side.
- The 10m/20m HA requests use only the prior completed HTF bar; plots and signal entries are calculated from standard OHLC; no lookahead/repainting.

If Stage A fails, reject the IB-midpoint directional premise. If Stage A passes but the frozen trade replay misses **any** Stage B gate, reject this candidate as an entry system; do not tune it on the same final sample. Separate NQ, ES, and RTY normalized-risk reports are required before any cross-asset claim.

## TradingView Free footprint

This design needs only the 1m chart feed plus two HTF requests (10m and 20m HA Supertrend), a small IB state machine, and a few plots for IB high/low/mid, HTF context, entries, and exits. It requires no lower-timeframe arrays, external data calls, large arrays, or input grid, so its static footprint is compatible with the Free-plan limits already audited in the workshop. Pine compilation and account-specific runtime remain unverified.

## Why this is the only candidate kept

- The 5m and 15m opening-range breakout variants were already rejected as-is: high small-sample hit rates did not survive the payoff/risk and frequency checks.
- The generic overnight direction, sweep/reclaim, time-of-day, cross-market direction, and EMA-pullback rules have negative or unstable prior evidence.
- The open-range-width finding predicts volatility, not direction.
- F4DE's exact time×price zone/anchor formula is not defined in the public material, so an invented formula cannot be described as a faithful F4DE replication.
- The IB-midpoint rule has a specific external directional claim and exact boundary events that can be independently falsified. Its success is unknown, and the available data cannot currently establish a fresh final holdout.
