# Frozen 1m candidate risk-ratio diagnostic

This report recomputes daily risk ratios from the trade-level output of `nq_1m_20mha_cap_sensitivity.py`. It includes the full predeclared TP/risk sensitivity, not just the saved Pine defaults.

Daily net trade PnL is booked to entry session, zero-trade observed RTH sessions are retained, daily returns compound against previous session equity, and Sharpe/Sortino/Calmar are annualized at 252 sessions. Drawdown uses session-close equity only.

## All-session results

| Source | TP / risk | Trades | Win % | Wilson 95% CI | PF | Net $ | Daily-close DD $ | Avg win/loss | Sharpe | Sortino | Calmar | Weeks ≥3 / observed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| user_NQ1_continuous_1m | 13 / 20 | 16 | 68.8% | 44.4–85.8% | 1.352 | 730 | 830 | 0.614 | 2.28 | 3.15 | 14.73 | 3 / 4 |
| user_NQ1_continuous_1m | 13 / 30 | 16 | 75.0% | 50.5–89.8% | 1.394 | 865 | 965 | 0.465 | 2.39 | 3.11 | 15.21 | 3 / 4 |
| user_NQ1_continuous_1m | 13 / 40 | 16 | 81.2% | 57.0–93.4% | 1.674 | 1335 | 1165 | 0.386 | 3.51 | 4.46 | 20.27 | 3 / 4 |
| user_NQ1_continuous_1m | 13 / 60 | 16 | 93.8% | 71.7–98.9% | 10.929 | 3475 | 350 | 0.729 | 22.75 | 39.29 | 210.68 | 3 / 4 |
| user_NQ1_continuous_1m | 13 / 80 | 16 | 93.8% | 71.7–98.9% | 10.929 | 3475 | 350 | 0.729 | 22.75 | 39.29 | 210.68 | 3 / 4 |
| user_NQ1_continuous_1m | 20 / 20 | 16 | 56.2% | 33.2–76.9% | 1.224 | 650 | 910 | 0.952 | 1.58 | 2.39 | 11.88 | 3 / 4 |
| user_NQ1_continuous_1m | 20 / 30 | 16 | 68.8% | 44.4–85.8% | 1.546 | 1535 | 965 | 0.703 | 3.32 | 4.81 | 28.53 | 3 / 4 |
| user_NQ1_continuous_1m | 20 / 40 | 16 | 75.0% | 50.5–89.8% | 1.696 | 1945 | 1165 | 0.565 | 3.88 | 5.35 | 31.02 | 3 / 4 |
| user_NQ1_continuous_1m | 20 / 60 | 16 | 87.5% | 64.0–96.5% | 3.534 | 3965 | 1215 | 0.505 | 9.00 | 12.27 | 72.30 | 3 / 4 |
| user_NQ1_continuous_1m | 20 / 80 | 16 | 93.8% | 71.7–98.9% | 16.929 | 5575 | 350 | 1.129 | 29.60 | 62.87 | 407.25 | 3 / 4 |
| Yahoo_NQF_recent_1m | 13 / 20 | 6 | 83.3% | 43.6–97.0% | 3.072 | 860 | 415 | 0.614 | 8.31 | 13.41 | 105.19 | 1 / 2 |
| Yahoo_NQF_recent_1m | 13 / 30 | 6 | 83.3% | 43.6–97.0% | 2.073 | 660 | 615 | 0.415 | 4.92 | 6.97 | 52.09 | 1 / 2 |
| Yahoo_NQF_recent_1m | 13 / 40 | 6 | 83.3% | 43.6–97.0% | 1.564 | 460 | 815 | 0.313 | 2.81 | 3.69 | 26.20 | 1 / 2 |
| Yahoo_NQF_recent_1m | 13 / 60 | 6 | 83.3% | 43.6–97.0% | 1.049 | 60 | 1215 | 0.210 | 0.30 | 0.37 | 2.10 | 1 / 2 |
| Yahoo_NQF_recent_1m | 13 / 80 | 6 | 83.3% | 43.6–97.0% | 0.789 | -340 | 1615 | 0.158 | -1.13 | -1.31 | -8.25 | 1 / 2 |
| Yahoo_NQF_recent_1m | 20 / 20 | 6 | 83.3% | 43.6–97.0% | 4.759 | 1560 | 415 | 0.952 | 12.45 | 24.25 | 224.12 | 1 / 2 |
| Yahoo_NQF_recent_1m | 20 / 30 | 6 | 83.3% | 43.6–97.0% | 3.211 | 1360 | 615 | 0.642 | 8.71 | 14.30 | 125.85 | 1 / 2 |
| Yahoo_NQF_recent_1m | 20 / 40 | 6 | 83.3% | 43.6–97.0% | 2.423 | 1160 | 815 | 0.485 | 6.22 | 9.23 | 77.35 | 1 / 2 |
| Yahoo_NQF_recent_1m | 20 / 60 | 6 | 83.3% | 43.6–97.0% | 1.626 | 760 | 1215 | 0.325 | 3.09 | 4.10 | 31.05 | 1 / 2 |
| Yahoo_NQF_recent_1m | 20 / 80 | 6 | 83.3% | 43.6–97.0% | 1.223 | 360 | 1615 | 0.245 | 1.21 | 1.51 | 10.12 | 1 / 2 |

## Reading the ratios

High annualized ratios from a handful of sessions can look impressive while remaining statistically fragile. The NQ1! 16-session data was already used to choose settings; the Yahoo feed contains six sessions. Neither supports long-run claims. The close-only drawdown can understate intraday risk, and ratio values are not live or broker-emulator results.

The report preserves Wilson intervals, daily equity, week counts, max loss, and loss streaks in the adjacent JSON. Reproduce the base trade table with `python -B research/nq_1m_20mha_cap_sensitivity.py`, then run this diagnostic.
