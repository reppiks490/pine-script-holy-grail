# IB midpoint Stage B exploratory replay

**Reject this candidate.** The candidate cleared 0/5 development checks. It made at least three trades in 1/3 weeks with full coverage under the dated schedule. Avoid tuning on this reused sample.

[Stage A](2026-12-22_ib_midpoint_stage_a.md) froze only the directional event. IB bias matched 11/13 first breaks. Stage B introduced the confirmed HA gates and execution assumptions. The record provides no preregistered Stage B protocol.

Of 16 observed RTH dates, 15 had all 390 minutes required by this replay. Stage A split counts were 0 TUNE, 15 prior development (HOLD window) and 0 FORWARD sessions. The forward window begins 2026-10-05. This sample offers no untouched validation.

## Execution and results

Both 10m and 20m HA Supertrends must agree with the bias and first close beyond the IB. Only bars completed by the signal bar’s open inform the gate. Entry uses the next standard 1m open. The stop is at the IB midpoint or 40 points from the fill, whichever is closer, rounded outward to the tick. A 1m touch assumes a fill at the 20-point limit. Queue position and actual execution remain unverified. Stops win same-bar ties. Positions flatten at the RTH close.

One NQ contract earns $20 per point. Commission is $2.50 per side. The two-tick base case and four-tick stress case apply adverse slippage to market and stop fills. All dollar figures are USD. Drawdown uses closed trades only.

| Variant | Ticks | Trades / wins | Win rate (Wilson 95%) | PF | Net | Expectancy | Avg win / loss | Drawdown | ≥3 trades / covered weeks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| First break | 2 | 13 / 7 | 53.85% (29.14–76.79%) | 0.5654 | -2,125 | -163.46 | 395.0 / -815.0 | 2,915 | 3/3 |
| First break | 4 | 13 / 7 | 53.85% (29.14–76.79%) | 0.5586 | -2,185 | -168.08 | 395.0 / -825.0 | 2,975 | 3/3 |
| Break + IB bias | 2 | 11 / 7 | 63.64% (35.38–84.83%) | 0.8482 | -495 | -45.0 | 395.0 / -815.0 | 1,630 | 2/3 |
| Break + IB bias | 4 | 11 / 7 | 63.64% (35.38–84.83%) | 0.8379 | -535 | -48.64 | 395.0 / -825.0 | 1,650 | 2/3 |
| Bias + both HA gates | 2 | 7 / 5 | 71.43% (35.89–91.78%) | 1.2117 | 345 | 49.29 | 395.0 / -815.0 | 1,630 | 1/3 |
| Bias + both HA gates | 4 | 7 / 5 | 71.43% (35.89–91.78%) | 1.1970 | 325 | 46.43 | 395.0 / -825.0 | 1,650 | 1/3 |

## Weekly coverage

The [dated Pine schedule](../pine/icarus_free_1m_supertrend_candidate.pine) uses weekdays 09:30–16:00 ET with a 13:00 close on 2026-09-07. The exchange calendar remains independently unverified. A covered week requires every scheduled minute, including all 210 minutes on the shortened day. That day counts for coverage only. Partial weeks are excluded from the frequency check. Trade counts show two / four ticks.

| ET week | Coverage | Covered / scheduled sessions | 390-minute sessions | First break | Break + IB bias | Bias + both HA gates |
|---|---|---:|---:|---:|---:|---:|
| 2026-W36 | complete | 5/5 | 5 | 4 / 4 | 4 / 4 | 2 / 2 |
| 2026-W37 | complete with shortened session | 5/5 | 4 | 3 / 3 | 1 / 1 | 0 / 0 |
| 2026-W38 | complete | 5/5 | 5 | 5 / 5 | 5 / 5 | 4 / 4 |
| 2026-W39 | partial | 1/5 | 1 | 1 / 1 | 1 / 1 | 1 / 1 |

## Candidate checks

These checks use unrounded values. A missing profit factor or an empty set of covered weeks cannot pass. The trade count is descriptive. It cannot establish annual pace or a final-period result.

| Development check | Adverse ticks | Result |
|---|---:|---|
| At least 160 trades in this replay | 2 | Fail |
| At least three trades in every covered week | 2 | Fail |
| Two-sided 95% Wilson lower bound ≥92% | 2 | Fail |
| Net PF ≥2.1 | 2 | Fail |
| Positive expectancy and net PF ≥1.5 | 4 | Fail |

## Reproduction

From the repository root, run `python research/ib_midpoint_stage_b_replay_2026-12-22.py`. Keep the private `user_multi_chart_exports.zip` and the two extracted files below in the repository’s parent directory. The script checks each CSV against its exact archive member before replay.

| Extracted path | Archive member |
|---|---|
| `user_nq_chart_exports/NQ1!_1_3.csv` | `Csv files for different chart types/CME_MINI_DL_NQ1!, 1 3.csv` |
| `user_nq_chart_exports/NQ1!_9.csv` | `Csv files for different chart types/CME_MINI_DL_NQ1!, 9.csv` |

The [JSON result](../research/ib_midpoint_stage_b_replay_2026-12-22.json) contains the archive and CSV hashes, 20m HA comparison, daily signals, complete trade ledgers and weekly coverage details.
