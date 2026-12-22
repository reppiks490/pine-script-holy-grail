# Fixed 5m MNQ pullback/continuation experiment

## Outcome

The one fixed EMA20 pullback/reclaim entry **lost more and had weaker accuracy and risk ratios** than the locked Supertrend-flip baseline. It did increase the weekly trade pace, but did not produce a useful continuation edge. This is a 5m MNQ proxy with NQ-equivalent dollars, not evidence for 1m NQ.

## Fixed rule

- Context: 20m Heikin-Ashi Supertrend(ATR 14, factor 3.5), with only the last completed 20m bar known at the 5m signal bar's open. It uses the existing CME-aligned aggregation of extended-session standard 5m bars, without interpolation.
- Local trend: standard 5m Supertrend(ATR 14, factor 3.5) must agree with the 20m context on both the preceding and signal bars.
- Entry: 5m EMA20 close reclaim. Long when the prior confirmed close is at/below EMA20 and the current confirmed close is above EMA20; short is symmetric. Fill at the next available RTH 5m open.
- Exit and risk: held identical to the locked baseline: 20-point target; Supertrend-line initial stop capped at 80 points; trail after confirmed 5m closes; close on opposite 5m Supertrend flip at next RTH open; flatten at the final observed RTH bar; six-hour spacing.
- Costs: one contract, $20 per point, $2.50 commission per side, 2 ticks adverse slippage for market and stop fills. Resting target fills at limit. A bar touching both stop and target is scored stop first.
- No parameters were selected on the later split. I picked the 20m HA context instead of the alternative 60m standard/HA context to preserve the frozen baseline and user's 20m context. This is the conservative comparison choice because it avoids changing both context and entry at once; it does not claim 20m is intrinsically lower risk. The close-confirmed EMA reclaim was chosen over wick-only or variable pullback-depth triggers because it avoids assigning entries from intrabar touches and keeps the rule fixed and causal.

## Results

| Strategy / period | Wins / trades | Win rate (Wilson 95%) | PF | Net | Trades / week | Weeks <3 | Max daily DD | Sharpe / Sortino / Calmar |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline, full | 196 / 259 | 75.68% (70.10–80.50) | 0.928 | -$5,970 | 2.49 | 55 / 105 | $13,535 | -0.333 / -0.372 / -0.221 |
| Pullback, full | 314 / 446 | 70.40% (66.01–74.45) | 0.804 | -$30,145 | 4.28 | 6 / 105 | $32,580 | -1.325 / -1.473 / -0.464 |
| Baseline, train | 94 / 125 | 75.20% (66.95–81.94) | 0.956 | -$1,710 | 2.33 | 32 / 55 | $13,535 | -0.198 / -0.223 / -0.123 |
| Pullback, train | 154 / 224 | 68.75% (62.41–74.46) | 0.834 | -$12,020 | 4.17 | 5 / 55 | $13,385 | -1.097 / -1.238 / -0.873 |
| Baseline, later | 102 / 134 | 76.12% (68.24–82.55) | 0.904 | -$4,260 | 2.66 | 25 / 51 | $12,175 | -0.460 / -0.512 / -0.362 |
| Pullback, later | 160 / 222 | 72.07% (65.83–77.56) | 0.777 | -$18,125 | 4.40 | 2 / 51 | $20,510 | -1.537 / -1.692 / -0.915 |

Train covers 2024-09-20 through 2025-09-30; later starts at the frozen 2025-10-01 00:00 UTC split and ends 2026-09-18. The later split has already been used in earlier workshop research, so it is not a newly untouched validation set even though this rule was not tuned to it.

### Weekly and daily outcomes

The fixed rule increased frequency from 2.49 to 4.28 trades/week in full data and from 2.66 to 4.40 in the later period. It still missed three trades in 6/105 full weeks, 5/55 train weeks, and 2/51 later weeks. The baseline missed the three-trade threshold much more often: 55/105, 32/55, and 25/51.

Observed RTH sessions with positive / negative / flat closed P&L:

| Period | Baseline | Pullback |
|---|---:|---:|
| Full (514 sessions) | 193 / 62 / 259 | 300 / 129 / 85 |
| Train (264 sessions) | 94 / 31 / 139 | 148 / 70 / 46 |
| Later (250 sessions) | 99 / 31 / 120 | 152 / 59 / 39 |

The JSON includes complete ET-session daily P&L and Monday-based weekly trade-count distributions. Sharpe and Sortino use weekday closed-session P&L divided by a fixed $100,000 starting capital; max drawdown is closed daily equity drawdown, so intrabar drawdown can be worse.

## Baseline parity and execution handling

The comparator is the existing locked 5m Supertrend-flip / 20m HA Supertrend baseline. The new runner reran its exact existing source and checked full/train/later trade counts, wins, losses, net, PF, and win rate against its stored JSON. Every check matched. This is **local replay-to-artifact parity**, not TradingView compilation or native broker-emulator parity; TradingView compilation remains unverified.

Both strategies use the same replay functions and costs. The pullback case had 10 bars with stop/target dual touches and the baseline had 5; all were scored stop-first. The full period contains 446 pullback trades; the saved CSV records every baseline and pullback entry/exit and net result.

## Reproduction and files

Run:

```bash
python -B research/mnq_5m_continuation_pullback.py
```

- Runner: [`mnq_5m_continuation_pullback.py`](research/mnq_5m_continuation_pullback.py) — SHA-256 `62e1f5d52238de49c9d4fc5985cb88d6951a57811dc5aa1d4909570b9f6fbb77`
- Results: [`mnq_5m_continuation_pullback.json`](research/mnq_5m_continuation_pullback.json) — SHA-256 `82d9759f2c1f6ce6896e1440855679ea1b51af37f8eb983ca73a5836df6dcded`
- Trade ledger: [`mnq_5m_continuation_trade_ledger.csv`](research/mnq_5m_continuation_trade_ledger.csv) — SHA-256 `1e526002d5497d21504e4351a6e6799f2eaf8a169e746f22678234b94d2e6f0e`

| Source | SHA-256 |
|---|---|
| `mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv` | `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486` |
| `icarus_free_1m_supertrend_candidate.pine` | `b48be3d0ffc38d442d859f7f50165a393247b36e0437cab965a76cc5dd316b1b` |
| `mnq_5m_supertrend_locked_proxy.py` | `59ebf6bee617a6b72eeb41c41890a4035857e2668ffcb80f05f6986a49cee4bd` |
| `mnq_5m_supertrend_locked_proxy.json` | `02dc83d64d8d38e34c62f9bb330978c84224343cb4756e318955ea2f6e88131d` |
| `nq_1m_supertrend_ride_research.py` | `eaf484b9d726409f4230e863ad866676ab2a4021b9dc6ad87d0dcb99e658bf4f` |
| `trading_research.py` | `105d4e806bcf29ac744f607f00385fbf0cd08f09e66c3bdd26a7c53f66cff243` |
| `icarus-engine/icarus_engine/pine/ta.py` | `cf492b8717e2bae0467c00b3d782c1f54f07bb017cc28207a233e066d97d4a18` |

The complete source hash list, data interval, context diagnostics, metrics, costs, parity assertions, and daily P&L are also in the JSON.


## Workshop copy and limits

This copy binds Pine provenance to the current workshop candidate and writes artifacts to `research/`. Running it still requires the workspace-local MNQ 5m bars, locked baseline runner/artifact, helper modules, and Icarus Engine code under `/workspace`; raw market bars are intentionally not committed. The test is a fixed mechanism comparison, not a parameter sweep or NQ 1m validation.
