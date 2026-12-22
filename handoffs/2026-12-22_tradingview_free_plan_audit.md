# TradingView Free plan limits for the ICARUS candidates

Checked 2026-12-22 against TradingView's public pricing and Pine documentation. TradingView currently labels the no-cost tier **Free**; that is the tier referred to as Basic here.

## Limits that matter

| Area | Free plan limit | Practical effect |
| --- | --- | --- |
| Charts and scripts | 1 chart per tab, 1 saved layout, 2 indicators/scripts per chart | Either candidate fits as one script. Running both uses both slots; no room for a third indicator. Comparing symbols/timeframes requires separate tabs/layout changes. |
| Chart history | 5,000 bars | Ordinary Strategy Tester history is limited by the bars loaded on the chart. The number of calendar days represented depends heavily on timeframe and whether the chart includes overnight sessions. |
| Strategy Tester | Basic report metrics included; advanced report metrics, CSV trade export, Deep Backtesting, and high-detail historical bars are not included | Free cannot select a longer date range to overcome the 5,000-bar chart window. It also cannot use Bar Magnifier for higher-detail historical order fills. |
| Persistent alerts | 3 active price alerts; 0 active technical alerts | Pine strategy/indicator alerts are not available as persistent Free-plan alerts. On-chart buy/sell markers still display while the chart is open. |
| Calculation budget | Pricing table lists 0.5 sec for Free (40 sec Essential/Plus/Premium; 60 sec Expert; 100 sec Ultimate) | The large PULSE script is the main Free-plan runtime risk. Actual Basic/Free chart execution is required to confirm it fits. |
| Pine plots | 64 plot counts per script | Both candidates are comfortably below the limit by source inspection. Dynamic series colors can add counts beyond the number of `plot()` calls. |
| `request.*()` | 40 unique calls per script (64 on Ultimate) | PULSE has 16 static request call sites; the 1m experimental script has none. PULSE is below the limit. |
| Lower-timeframe data requested by Pine | 100,000 intrabars for all non-professional plans | PULSE's two `request.security_lower_tf()` calls are 2m and 5m; on its intended 10m chart they should be well within the cap for the 5,000 loaded bars. This is separate from Bar Magnifier entitlement. |
| Strategy orders | 9,000 orders in ordinary backtests; older orders are trimmed at the limit | Not a concern at the requested few trades per week. Deep Backtesting's 1,000,000-order allowance is not available on Free. |
| Other Pine limits | 2-minute compilation limit; 500 ms maximum per loop on a bar; 500 line/box/label IDs and 100 polylines | No obvious visual-object limit issue in either candidate. A timeout remains possible for PULSE because of its size and repeated per-bar loops. |

## Candidate inspection

### PULSE 10m standard research candidate

[icarus_candidate_10m_standard.pine](/workspace/icarus_candidate_10m_standard.pine) is about 260 KB and 4,002 lines. Its declaration uses one fixed-contract strategy (lines 2–16) and sets 500 labels, 500 lines, and 200 boxes, all within Pine's ID caps. Its Free-plan risk is execution budget and the fact that its strategy comment recommends Bar Magnifier (lines 34–36), which the Free plan's high-detail historical-bars feature does not include.

The source has 14 `request.security()` call sites and 2 `request.security_lower_tf()` call sites (including the 2m and 5m LTF feeds); this is at most 16 unique static requests before Pine deduplicates identical requests. The plot section has 10 `plot()` and 4 `plotshape()` call sites plus one dynamic `bgcolor()`. Counting dynamic colors conservatively gives about 18 plot counts, well below 64. Plot/alert source is around lines 3787–3829 and request source around lines 339–615.

The current entry window is RTH, but the strategy also has overnight session-bias context. With 5,000 bars, a 10m chart that includes the roughly 23-hour futures session covers about 36 sessions (roughly 7 weeks); an RTH-only 10m chart covers about 128 sessions (roughly 6 months), but loses the overnight inputs. The loaded-history amount can be lower when symbol history is unavailable. Either way, Free does not provide a one-year 160–200-trade validation window at the requested 3–4 trades/week.

### 1m Supertrend-ride experimental strategy

[icarus_1m_st_ride_experimental.pine](/workspace/icarus_1m_st_ride_experimental.pine) is 17 KB and 348 lines. It has no `request.*()` calls, 9 `plot()` and 2 `plotshape()` sites, and about 12 plot counts including the dynamic 1m line color. Its smaller source and lack of request calls make it the easier Free-plan compatibility candidate, subject to a real Pine compile/runtime check.

Its default context includes overnight and RTH data while entries are RTH only (lines 25–26, 136–150). A 5,000-bar 1m chart with overnight futures data covers only about 3–4 sessions. If the chart is restricted to RTH, it covers about 13 sessions, but no longer supplies the overnight context. Neither option can test an annual 160–200-trade sample.

## What Free can and cannot validate for the current goal

For the scorecard target of **92%+ wins, at least 3 trades/week, and PF ≥ 9**, Free is useful for checking that code compiles, signals render, and a short run behaves as intended. It cannot independently validate the requested annual sample or stable performance: the ordinary tester is confined to 5,000 chart bars, Deep Backtesting and CSV export are excluded, and the Free plan has no historical Bar Magnifier detail for resolving intrabar stop/target order. No amount of parameter search inside this chart window fixes the missing sample. A longer historical replay from an authorized data source outside TradingView Free can be analyzed separately, then the shortlisted configuration can be checked against TradingView's loaded bars.

For a conservative stop/target check, remember that without Bar Magnifier the broker emulator infers intrabar price sequence from OHLC. Bars touching both the stop and target can therefore be ambiguous. This is especially relevant to PULSE because its own note explicitly recommends the unavailable Bar Magnifier setting.

## Minimal Free-plan checklist

- Use one candidate strategy on a chart; two scripts total is the Free chart limit.
- For PULSE, first compile and run on the intended 10m futures symbol in Free. Watch for a calculation-time error; its source length alone cannot predict compiled IL or runtime.
- Keep the test's session setting explicit. Overnight context requires extended-hours bars, which shortens the history represented by 5,000 bars.
- Treat normal Strategy Tester results as a short-window smoke check. Do not mark the annual win-rate, trade-count, drawdown, or PF targets as validated from this plan's available sample.
- Assume no Bar Magnifier on Free; review any same-bar stop/target touches conservatively.
- On-chart markers work, but do not plan on persistent Pine technical alerts on Free.
- For reliable annual scorecard validation, use a data/backtest environment that provides at least a full year of the exact 1m/10m session data and explicit intrabar fill handling; then use TradingView Free to check the deployed Pine implementation for parity.

## Official sources

- [TradingView pricing and plan comparison](https://www.tradingview.com/pricing/) — chart/indicator counts, history bars, calculation time, strategy reports, exports, Deep Backtesting, high-detail historical bars, alerts.
- [Pine Script limitations](https://www.tradingview.com/pine-script-docs/writing/limitations/) — 64 plot counts, 40 unique request calls, 100K non-professional intrabars, 9,000 ordinary strategy orders, compile/loop and object limits.
- [Historical intraday data: bars and limits explained](https://www.tradingview.com/support/solutions/43000480679-historical-intraday-data-bars-and-limits-explained/) — plan-dependent loaded intraday bars.
- [What is Bar Magnifier backtesting mode?](https://www.tradingview.com/support/solutions/43000669285-what-is-bar-magnifier-backtesting-mode/) — lower-timeframe inspection, more realistic fills, and its 200K intrabar cap.
- [Why regular mode and Deep Backtesting data can differ](https://www.tradingview.com/support/solutions/43000666266-why-do-the-data-of-the-regular-mode-and-deep-backtesting-not-match/) — regular mode uses the bars loaded on the chart; Deep Backtesting can begin calculations earlier and change recursive indicator warm-up.
