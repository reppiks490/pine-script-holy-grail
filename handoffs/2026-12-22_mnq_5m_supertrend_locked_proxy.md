# Locked ICARUS rules on a 5-minute MNQ proxy

This stress test changes both instrument and timeframe. MNQ bars supply the signals and price ranges. The dollars assume NQ contract economics. **These results cannot establish the 1-minute NQ strategy's performance.**

The stop-first replay lost **$5,970**. The average winning trade earned $395 while the average loss cost $1,324. All 5 ambiguous exits occurred on entry bars. If every one had hit its target first, net would rise to **+$4,080** with the same trade count. The 5m data cannot resolve that ordering, so even the sign of the net depends on the fill assumption.

The 514 observed regular sessions run from September 20, 2024 through September 18, 2026. The later period begins October 1, 2025 at 00:00 UTC. Both periods use identical settings and continuous indicator history. No inputs were fitted.

| Period | Wins/trades | Win rate | PF | Net USD | Daily DD USD | Trade DD USD | Sharpe | Sortino | Calmar |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Full | 196/259 | 75.68% | 0.928 | -5,970 | 13,535 | 13,535 | -0.333 | -0.372 | -0.221 |
| Train | 94/125 | 75.20% | 0.956 | -1,710 | 13,535 | 13,535 | -0.198 | -0.223 | -0.123 |
| Later | 102/134 | 76.12% | 0.904 | -4,260 | 12,175 | 12,175 | -0.460 | -0.512 | -0.362 |

Daily and trade drawdowns measure closed equity. Risk ratios use weekday P&L on $100,000, a zero hurdle and 252 trading days. Calmar divides simple annualized net by maximum daily drawdown. Intrabar drawdown can be larger.

## Weekly distribution

The final columns count Monday-based New York calendar weeks at each trade count. Partial edge weeks are included. The average uses elapsed weeks.

| Period | Avg/week | Weeks below 3 | 0 | 1 | 2 | 3 | 4 | 5 | 6+ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Full | 2.49 | 55/105 | 2 | 16 | 37 | 36 | 9 | 5 | 0 |
| Train | 2.33 | 32/55 | 2 | 10 | 20 | 18 | 4 | 1 | 0 |
| Later | 2.66 | 25/51 | 0 | 6 | 19 | 18 | 4 | 4 | 0 |

## Execution and data limits

- Shifted 140,609 confirmed MNQ 5m close stamps back five minutes. Standard 5m Supertrend and 20m Heikin Ashi Supertrend both use ATR 14 and factor 3.5 over extended hours. Only 20m intervals completed by the signal bar's open are visible. 21 observed 20m buckets use fewer than four source bars.
- Confirmed flips enter at the next regular-session open, at least 360 minutes apart. A 20-point target and 80-point initial risk cap use a relative first-bar bracket. Stops reset to fill-based levels and trail after each 5m close. One contract uses $20 per point, $2.50 per side and two ticks adverse slippage on market and stop orders.
- 5 bars reached both levels and were scored stop first. 4 limit exits only touched the target. Neither exact intrabar order nor queue priority is observed. The NQ 1,000-tick audit covered only 2 of those 5 dates; its conditional cross-feed scenario changed one outcome and remained negative. See the [collision audit](2026-12-22_mnq_5m_nq1000tick_collision_audit.md).
- Positions flatten at the last observed regular-session close, including 19 early endings. There were 5 internal regular-session gaps, 0 with an open position. No missing prices were interpolated.

Run `python -B mnq_5m_supertrend_locked_proxy.py` in the workspace. The companion JSON records source hashes, full precision and execution diagnostics.
