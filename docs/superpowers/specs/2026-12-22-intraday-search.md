# ICARUS intraday study · search contract

This is discovery on historical NQ. Retain the [validation contract](../../GOAL_SPEC.md) and the [shared handoff](../../../handoffs/2026-12-22_omc_enabled_codex_handoff.md).

## Windows

| Role | Dates (ET) | Data and limitations |
|---|---|---|
| Discovery | 2024-09-23 to 2025-09-30 | NQ adjusted one-minute development file. Use prior week for warmup. |
| Development check | 2025-10-01 to 2025-12-05 | Same source, already seen by other studies. Score only a frozen shortlist. |
| Later transfer | 2026-01-12 to 2026-08-07 | Public NQ 15-second aggregates. Overlaps other projects. |
| Execution checks | July 1–August 21, August 24 and September–December 2026 as covered | Compare sequenced prints and bar assumptions in common sessions. Never add overlapping observations. |
| Historical reserve | NQ and MNQ ending 2024-09-13 | Keep closed until a predeclared candidate succeeds on development and transfer economics. A backward test cannot establish live performance. |

Fee assumptions are $2.50 per side, a 0.25 point tick and one contract ($20/point NQ). Use two adverse ticks for entry and for market/stop exits, four ticks for stress. Require a tick through the resting target. Stops have priority on unsequenced, ambiguous candles. Include gap losses at the worse open, disallow beneficial limit gap improvement in the conservative ledger. Time or trend exits are decisions at bar close with execution on the next available open. Never count a target alert as a win. No broker orders.

## Mechanisms

Investigate regular one-minute candles, extended session higher timeframes, confirmed HA Supertrends, trend continuation, exhaustion or reversal, confirmed pivots, pullbacks, time clusters and mapped sixteenths of ranges frozen before the signal. Measure overnight (18:00–08:30 ET), pre-open and intraday information independently. Comparisons can include no filter, reversed logic and alternative timeframes. Clock and price interpretations suggested by public captions and stills are hypotheses.

Use day or session caps and actual entry spacing of at least 240 minutes within the ET date. A fresh higher-timeframe observation must be available at the current minute's open. For intraday calculation, bar t may first signal at its confirmed close. Exit on known session deadlines. A data hole cannot silently create an ideal fill. Report any delayed or unresolved orders and coverage shortfalls.

## Ranking and decision

Run many distinct signal configurations and full fixed or managed exits, tracking both grid size and distinct entry streams. Deduplicate before selecting finalists. Rank using discovery only. Require breadth across chronological blocks and penalize thin counts, frequent weekly misses, bad loss size and drawdown. Preserve separate win-rate, return/risk and balanced comparators rather than discarding near misses. Freeze the exact rules, configuration and program digests before evaluating other windows. Any later redesign makes the inspected period development data.

Report calendar-week distributions including zeroes, 160–200 per year, Wilson and week-block intervals, win/loss sizes, large stops, net PF, net expectancy, daily and intraday equity drawdown, Sharpe, Sortino, Calmar, sensitivity to costs, and entry and exit distances to local extremes. A credible promotion needs the full goal simultaneously, including ≥92% on meaningful history, PF ≥2.1, low risk and at least three completed trades in every covered full week. No threshold can be waived by an aggregate high score. Preserve a rejected result. Compiling a strategy in an alternate runtime checks implementation only.
