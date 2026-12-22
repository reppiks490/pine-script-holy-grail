# F4DE public methods and evidence review

Date: 2026-12-22

## Sources reviewed

- Retrieved English auto-caption tracks for all 12 public videos listed in [the channel inventory](f4de_youtube_video_inventory_2026-12-22.json). Original VTT and cleaned caption text are in the local caption archive (excluded from Git). The captions are noisy and sometimes repeat or mistranscribe terms. This review used captions; it did not inspect every video frame.
- Read the public pages at [ka1zen.site](https://ka1zen.site/) and [ka1zen.site/trades](https://ka1zen.site/trades).
- Compared these sources with the existing [NQ cross-asset screen](2026-12-22_nq_1m_cross_asset_gate_screen.md) and the public Blackbox research inventory in [the source handoff](2026-12-22_source_inventory_blackbox_f4de_kolos.md).

## What the captions repeatedly describe

1. **Time windows are a central organizing feature.** The speaker repeatedly discusses the 8:30 prediction, 9:00, the 9:30 open, 9:45, 9:50/9:55, 10:00, and later short windows such as 10:52–11:15. He describes some levels or moves as valid until the next quarter open, and refers to 5-minute, 30-second, and 5-second bars. These are statements in recordings, not measured evidence that any window has a stable edge.
2. **Overnight structure and macro context frame the day.** Several recordings use overnight high/low, premarket pricing, opening range, prior-session levels, and a directional macro/fair-value thesis. The speaker describes possible overnight sweeps followed by a reversal or a continuation.
3. **Intermarket divergence is a recurring trigger/context.** Examples compare NQ, ES, YM, RTY and sometimes oil or bonds. A high/low taken by one instrument but not another is described as divergence. The specific asset pairs, lookback, threshold, and exact confirmation rule are not defined consistently enough in the captions to reproduce the claimed calls.
4. **Levels are hand-drawn or derived from undisclosed time/price constructions.** The recordings mention zones, fans, range midpoints, 50% and 75% levels, extensions, a “hexagon,” and “369.” They also show manual adjustment and explain that drawing placement can be inaccurate. There is no complete formula, anchor-selection rule, or timestamp protocol in the public captions to faithfully calculate those levels.
5. **Entries and exits remain discretionary.** The speaker discusses waiting for divergence, a rejection, a later window, or a retest; scaling in, adding, taking partials, and holding some contracts; and sometimes using time-based exits. A stop is described as sitting above a recent high in one example, but the full stop/target/risk rule varies or is left to discretion. This cannot be translated into one deterministic Pine strategy without adding choices that the videos do not specify.

## Public site statements and evidence quality

The site self-reports an 85% call accuracy over 20 trading days, $150K+ total P&L in its recorded trade library, $12,888 in member payout/live-profit screenshots, and 10x member ROI within 30 days. The site itself says past results do not guarantee future results and individual results vary. These are promotional, self-published figures; the site does not provide a complete timestamped call ledger, full account statements, a declared denominator definition for “accuracy,” or an independently audited sample. The YouTube recordings also make large point/P&L claims, but selected recordings and screenshots are not a complete performance series. Treat every claimed percentage and dollar figure as unverified.

Some recordings explicitly mention drawdown, very large position sizes, adding contracts, and holding substantial exposure. High claimed direction-call accuracy therefore does not establish low drawdown, positive net expectancy after fees/slippage, favorable Sortino/Calmar, or a usable one-minute entry system.

## What can be encoded as hypotheses

These are test candidates, not validated rules:

- Freeze overnight high/low and prior RTH high/low at known timestamps; test whether a sweep plus close-confirmed reclaim predicts an excursion in a specific 5-minute time window.
- Represent intermarket divergence causally: at a predeclared window, one index makes a new session extreme while a second does not, using only synchronized completed bars. Test NQ/ES and NQ/YM separately before combining.
- Define the time-window set before replay (for example 9:25–9:35, 9:40–9:50, and 9:55–10:05 ET) and compare against identical entries outside those windows. This distinguishes a time effect from general trend/context.
- If using the described 50%/75% zones, derive them only from a predeclared range and freeze the anchors before the target window. A screenshot-drawn level without a timestamped prior anchor is not a causal feature.
- Keep direction-call accuracy, trade win rate, target-hit rate, and risk ratios separate. Score next-bar executable entries, costs, stop-first collisions, missed limit fills, and the same-day trade-spacing rule.

## Cross-check against existing results

The current short NQ archive contains 16 RTH sessions. Its 20m Heikin Ashi baseline already reached 15/16 wins under one selected bracket, but it was selected on a short development sample and its 95% Wilson interval is 71.7%–98.9%. Generic completed-20m cross-asset direction gates were worse: adding ES reduced the full-sample result to 86.7% with $760 trade-close drawdown; YM or ES+YM reduced it to 76.9% with $760 drawdown. These tested gates are not the same as F4DE-style non-confirmation/divergence, so they do not falsify that distinct hypothesis. They do warn against treating cross-asset agreement as an automatic improvement.

The existing archive is insufficient to prove the F4DE time-window or divergence ideas at the user's target sample size. User chart exports include NQ one-minute data for 16 sessions, NQ one-second data for a shorter recent period, and synchronized cross-market 20-minute data over a longer period. Cross-market one-minute breadth for the full NQ archive is not present in the current local dataset.

### Additional prior evidence found in the user's Icarus-engine repository

The connected GitHub search uncovered stronger, broader prior tests in `reppiks490/Icarus-engine`; its [ICARUS_STATE.md](https://github.com/reppiks490/Icarus-engine/blob/main/ICARUS_STATE.md) says no setup is proven and marks the following as dead or negative. The state file was last verified 2026-10-16, so treat it as prior repository evidence rather than a current live status check.

- **F-004 sweep premise:** `docs/RESEARCH_LOG.md` reports 2,772 sweep/reclaim cells across 16 markets and nine asset classes, with stratification and FDR correction. Only one cell survived and it came from SPY in one span at the longest lookback/horizon. Half-to-half sign agreement was 46.5% pooled, with median 50% across markets; the log concludes neither reversal nor continuation is supported.
- **N-002 cross-asset context:** 7/9 features reversed sign between adjacent six-week halves. The log explicitly says this is inconclusive rather than proof that cross-asset data never helps, but warns against trusting a one-window result.
- **N-004 time-of-day:** on its commitment-entry test, only 2 of 23 hourly buckets were positive in both spans (5.75 expected by chance); the two positives were near zero or unstable. This is not an exact test of F4DE's named five-minute windows, but it is negative prior evidence against treating the clock alone as directional alpha.
- **N-005 cross-sectional lead-lag:** sign persistence was near chance (47–56% across 15-, 30-, and 60-minute lags); pairs that repeated were linked exposures and too small to trade after costs.
- `docs/CL_LAB.md` describes 492 preregistered rules and 2,160 explorer attempts, none surviving its holdout gates. It also separates a confirmed HTF/LTF capture-geometry result from the still-unsolved directional-entry problem.

This evidence substantially lowers the priority of retesting a generic sweep/reclaim + time-of-day + cross-asset filter on the same already-screened NQ history. A later F4DE-inspired screen is justified only if the exact predeclared rule differs materially (for example, a separately specified time×price zone formula) and the sample is independent enough to count as new evidence. The public captions do not currently supply that missing formula.

## Next research step

Before adding another large input stack to Pine, first check whether the more recent NQ/ES/YM one-minute export gives truly new independent sessions relative to the Icarus-engine F-004 corpus and prior NQ screens. If it does, one fixed, transparent F4DE-inspired screen may compare a 9:30/9:45/10:00-window rule with its outside-window control, and separately compare NQ/ES and NQ/YM extreme divergence. Freeze range anchors, time-zone/session definitions, entry delay, stop/target, costs, and one-trade-per-several-hours policy. Report every session and attempted variant, including misses and no-trade weeks. Do not use this small overlapping export to overrule the larger negative findings.
