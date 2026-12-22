# Goal and Validation Contract

## Strategy design

1. Primary chart: 1-minute NQ, with entry and exit prices based on regular OHLC.
2. Context: confirmed higher-timeframe Supertrends, including 10-minute and 20-minute Heikin Ashi for display/context.
3. Session research: compare RTH-only entries, premarket entries, and overnight-informed RTH rules. Measure overnight context separately from overnight execution.
4. Test both-direction signals and exits on causal data. No pivot backdating, intrabar lookahead, or fill at prices unavailable after confirmation.
5. Test exact fills with 1-minute or finer data when available; label 5-minute fills as coarser proxies.
6. Compare NQ against other futures and asset classes with normalized metrics; do not apply a 13 NQ-point target unchanged to unrelated contracts.

## Performance targets

- Long-run accuracy goal: 95%.
- Screening volume: 160–200 completed trades/year (about 3–4/week).
- Minimum target leg: 13 NQ points.
- Profit factor target: 2.1–3.7.
- Keep peak-to-trough drawdown small and report dollars, points, and percentage of equity.
- Report net expectancy, average win/loss, reward/risk, weekly trade distribution, and uncertainty alongside win rate.
- Treat 97% as a stretch only if sample size and out-of-sample evidence support it.

## Validation rules

- Freeze chronological train/holdout boundaries before tuning. Legacy studies used 2025-10-01 UTC; the short 1-minute export requires a new preregistered split.
- Report train, holdout, and recent stress windows separately.
- Apply realistic commission and slippage. Current research stress costs are $2.50/side and two ticks; Pine Properties differ and must be reported separately.
- Resolve stop/target collisions conservatively using the finest available intrabar tape.
- Track equity drawdown, not only trade outcomes.
- Cached bracket sweeps are screening only. Fully replay each finalist because exit timing affects later signal eligibility.
- Record data SHA, range, timeframe, sessions, source, continuous-contract/roll treatment, and point scaling.
- Keep failed configurations and ablations in dated handoffs.

## Evidence labels

- **Measured**: exact full replay on named data and settings.
- **Screening**: cached or reduced replay for candidate ranking.
- **Unverified**: not checked against Pine or the relevant holdout.