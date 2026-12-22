# Accuracy evidence gate for the strategy search

## User targets translated into measurable checks

- Hard accuracy floor: 92% long-run trade win rate.
- Preferred trade pace: at least 3 trades per complete week, about 156 per year; the user's earlier 160–200/year range is about 3.1–3.8 trades/week.
- Preserve several-hour spacing between same-day trades.
- Evaluate net expectancy, profit factor, maximum drawdown, and Sharpe/Sortino/Calmar separately from hit rate.
- Long-term stretch: 95% win rate. The 92% hard floor is the minimum acceptance level.

## Why point accuracy alone is not enough

Using two-sided 95% Wilson intervals for a binomial win/loss count:

| Sample | Wins | Observed accuracy | 95% Wilson interval |
|---|---:|---:|---:|
| Current short NQ1! replay | 15/16 | 93.75% | 71.67%–98.89% |
| Current Yahoo NQ=F snapshot | 6/7 | 85.71% | 48.69%–97.43% |
| 160 trades at about 92% | 147/160 | 91.88% | 86.60%–95.19% |
| 200 trades at 92% | 184/200 | 92.00% | 87.40%–95.02% |

So a 92% observed result over 160–200 trades does not establish a true 92% floor at 95% confidence. If the pass rule is a 95% Wilson lower bound of at least 92%, the observed count must be at least 154/160 (96.25%, lower bound 92.06%) or 192/200 (96.00%, lower bound 92.31%). This is a statistical evidence requirement, not an input-tuning target.

## Evaluation protocol

1. Freeze signal, stop, target, fees, slippage, session, and spacing rules before the validation period.
2. Count every executed trade in the win-rate denominator, including stops and scratch/timeout exits. Also report every eligible signal, limit-order non-fill, and spacing-blocked signal separately so fill assumptions or abstentions cannot disappear from the audit.
3. Report chronological development, untouched validation, and prospective forward results. Do not combine a reused tuning segment with clean holdout trades.
4. Compute the confidence interval on trade outcomes, while computing risk ratios from net session returns and reporting drawdown from both closed-trade and intratrade marks when the data supports it.
5. Require the weekly pace and cost-adjusted profitability gates to pass on the same frozen trade stream as the accuracy gate.

These values only set the minimum evidence standard. They do not imply that the current candidate meets it.
