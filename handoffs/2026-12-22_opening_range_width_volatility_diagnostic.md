# Opening-range width as a volatility input — 2026-12-22

## Finding

A 30-minute opening-range width is associated with the remaining RTH range in the two-year user MNQ 5-minute sample. It carries some out-of-sample volatility information when combined with the prior five-session range and overnight range. This is a volatility forecast result, not a directional edge or a trade win-rate result. No entry gate, stop, target, size, or Pine default was changed.

## Data and definitions

- Source: `/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv`, 140,609 MNQ-labelled 5-minute OHLCV rows, SHA-256 `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486`.
- The source timestamps are UTC bar-close times. Session calculations convert them to `America/New_York`.
- A complete session requires all six opening bars ending 09:35 through 10:00 ET, an exact 10:00 close, and an exact 16:00 close. The 30-minute opening range is `max(high) - min(low)` over those six bars. The remainder range is `max(high) - min(low)` from bars ending 10:05 through 16:00. The absolute close move is `abs(close_16:00 - close_10:00)`.
- 495 complete sessions were available, 2024-09-20 through 2026-09-18. A chronological descriptive split at 2025-10-01 gives 254 earlier and 241 later sessions. The later dates have been used in prior strategy screening, so this is not an untouched strategy holdout.

## Range association

| Window | Sessions | Corr(opening width, remaining high-low range) | Corr(opening width, absolute 10:00–16:00 close move) | Low vs high opening-width tercile: remaining range, points |
|---|---:|---:|---:|---:|
| Earlier | 254 | 0.574 | 0.369 | 194.2 vs 374.0 (1.93×) |
| Later | 241 | 0.371 | 0.218 | 264.4 vs 426.4 (1.61×) |
| All | 495 | 0.483 | 0.297 | 216.4 vs 413.6 (1.91×) |

The positive relationship remains in the later date slice, but it weakens. The opening width relates more strongly to intraday range than to the signed close direction. That matches a potential sizing/volatility role, not a basis for choosing long versus short.

## Causal forecast check

To check whether opening width adds information beyond recent and overnight movement, a simple log-linear model was fit on 249 sessions ending 2025-09-30 and evaluated on the next 241 sessions. Target: remaining high-low range in basis points of the 10:00 close. Inputs were known by 10:00: the prior five completed RTH ranges, the current overnight range (prior-date 18:00 through current-date 09:30), and the completed 30-minute opening range. Predictions were exponentiated and compared in basis points.

| Model | Test R² | Test RMSE (bp) | Test MAE (bp) |
|---|---:|---:|---:|
| Prior five-session range | 0.096 | 63.45 | 43.38 |
| Prior five-session + overnight range | 0.173 | 60.70 | 41.52 |
| Prior five-session + opening range | 0.178 | 60.51 | 41.38 |
| Prior five-session + overnight + opening range | 0.210 | 59.34 | 40.52 |

The combined model reduced test RMSE by about 6.5% and MAE by about 6.6% versus the prior-five-session baseline. The gains are modest and forecast error remains large. These regressions were exploratory, not a locked trading-system test; they do not establish that dynamic targets, stops, or position sizing improve net P&L after costs.

## Decision and next test

Keep this as a candidate risk-context feature. If used, calculate it only after 10:00 ET and freeze a simple mapping from the forecast to risk/size before replay. Hold the entry logic fixed. Then compare the full-cost trade ledger, frequency, PF, expectancy, drawdown, and risk ratios against the unmodified strategy on chronological and cross-asset samples. Do not call it F4DE's method: the public material only motivated the hypothesis, and the exact F4DE rules remain unavailable from captions/transcripts.
