# Pine Script Holy Grail — Research Workshop

This repository is the shared handoff point for improving the ICARUS Pine strategy and building an evidence-backed 1-minute NQ scalp system.

## Trading objective

Use standard OHLC candles for entries and execution, with confirmed 10-minute and 20-minute Heikin Ashi Supertrends shown as context. The longer-term design goal is to use higher-timeframe Supertrend direction to guide 1-minute entries, while testing how overnight movement into the 8:30 ET premarket and regular session affects that direction.

The target is 95% long-run trade accuracy with enough trades and out-of-sample evidence to judge whether that estimate is credible. Practical screening targets are 160–200 completed trades per year (about 3–4 per week), at least 13 NQ points on the target leg, PF 2.1–3.7, and low drawdown. A 97% outcome is a stretch only if both trade count and independent evidence support it.

No target counts as met until it survives chronological holdout and a separate stress period with realistic costs and conservative intrabar fills.

## Research layout

- `handoffs/`: dated agent and review handoffs.
- `docs/GOAL_SPEC.md`: test contract.
- `docs/DATA_SOURCES.md`: provenance and coverage.
- `pine/`: reviewed Pine deliverable.
- `research/`: reproducible experiments and summaries. Raw user data stays outside this public repository.

## Current evidence

The Python port now matches all 215 literal Pine input defaults it models. Evolved SMC/family discounts are directional and LTF reads preserve Pine's one-bar helper offset. The 5-minute tape still cannot reproduce the Pine 2-minute LTF context.

On the corrected 10-minute standard-OHLC baseline, 13-point TP / 100-point stop / one contract produces 183 train trades (91.8%, PF 1.747, $4,770 DD) and 173 holdout trades (89.6%, PF 1.686, $3,900 DD). Frequency is near target, but PF and 95% accuracy are not met. A naive all-session version had negative train expectancy and high drawdown, so overnight-informed RTH filters need direct testing.

Your GitHub chart archive includes standard NQ 1-minute data from 2026-08-30 through 2026-09-22, plus overlapping duplicates and Heikin Ashi exports. It supports a recent 1-minute check, not long-run proof. Other assets have 1-minute slices too. Higher-timeframe exports cover longer periods and will be used for cross-asset robustness checks.

Start with [the goal contract](docs/GOAL_SPEC.md), [data audit](docs/DATA_SOURCES.md), and [the initial research handoff](handoffs/2026-12-22_initial_review.md).