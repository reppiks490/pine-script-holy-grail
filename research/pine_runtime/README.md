# Local Pine v6 runtime check

This check runs the unchanged [one-minute candidate](../../pine/icarus_free_1m_supertrend_candidate.pine) through [PineTS 0.13.1](https://www.npmjs.com/package/pinets/v/0.13.1) with a local data provider. [pinescript-v6-validator 0.4.3](https://www.npmjs.com/package/pinescript-v6-validator/v/0.4.3) also checks syntax and signatures. The validator is a line-based check. The independent runtime executes the strategy and simulates fills. [TradingView runs Pine on its servers](https://www.tradingview.com/pine-script-docs/welcome/). The native editor, Free plan and live fills remain unverified.

## Reproduce

Run from this directory with Node.js 24, npm 11 and Python 3.10 or newer. The recorded run used Node 24.22.3, npm 11.19.1 and Python 3.12.14. Installation needs the locked npm packages. Execution uses local code and data only.

```sh
npm ci --ignore-scripts --no-audit --no-fund
python -B check.py
```

The default test runs the whole candidate on 5,520 deterministic one-minute bars. It also checks rejection of malformed v6, a bad parameter, and the effect of passing Heikin Ashi prices through the provider. Six small broker tests reuse the candidate's strategy declaration. They exercise target-only, stop-only, two same-bar collisions and gaps past either order.

To reproduce [the recorded counts and hashes](summary.json), supply the directory containing these privately held files. The comparison uses previously studied samples. No optimization or new holdout is involved.

| Relative CSV path | Role |
|---|---|
| `user_nq_chart_exports/NQ1!_1_3.csv` | Aug 30–Sep 22 NQ1! standard 1m |
| `user_nq_chart_exports/NQ1!_9.csv` | Exported 20m Heikin Ashi history |
| `user_nq_chart_exports/NQ1!_60.csv` | Exported 60m standard history |
| `nq_yahoo_NQF_1m_2026-12-14_to_latest.csv` | Dec 14–22 Yahoo NQ=F standard 1m |

```sh
python -B check.py --data-dir /path/to/private-data
```

The Python runner pipes inputs and per-bar comparisons to and from Node in memory. It prints only counts, checks and digests. Mismatches raise an error. Source and data hashes distinguish revisions or feed changes.

## Interpretation

- With the frozen settings, 121,464 plot slots matched Python on 30,366 one-minute bars, including warm-up gaps. Price tolerance was 0.000001 points. Higher-timeframe plots use the last fully closed HTF bar at each minute open. The [Python builder](../icarus_1m_st_mtf_grid.py) computes the reference Supertrend using the same history available to PineTS. The two engines produced identical entry and exit times, direction, prices and net P&L on 16 September and six December trades. Both [Python session modes](../nq_1m_supertrend_ride_research.py) agreed on these samples.
- The provider supplies extended-session prices. PineTS discards the session modifier and leaves HA construction to the provider. The runner aggregates 10m HA from UTC-aligned one-minute bars. It also derives 20m HA and 60m standard bars for December. September uses the native 20m and 60m exports. Testing an RTH-only TradingView chart that separately requests extended data still requires TradingView.
- Each signal was followed by a next-bar entry with two ticks adverse slippage, a single $20-per-point NQ contract, $2.50 per side, and at least six hours between entries. The model uses a 20-point target, nominal 80-point initial risk cap and the Sep 7 early close. Gaps can exceed a cap.
- The collision tests expose a difference. PineTS chose the target when the bar opened closer to its high and the stop when closer to its low. Python conservatively selects the stop on both. Agreement on the historical trades does not guarantee agreement on future bars or establish queue priority.
