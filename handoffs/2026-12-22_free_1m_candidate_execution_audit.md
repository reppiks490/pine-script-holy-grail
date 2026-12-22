# Current ICARUS 1m candidate audit — 2026-12-22

## Current Pine behavior

`pine/icarus_free_1m_supertrend_candidate.pine` is a Pine v6 strategy for a standard 1-minute NQ chart. The entry Supertrend uses chart OHLC (ATR 14, factor 3.5). Its default gate is the prior completed 20-minute Heikin Ashi Supertrend. The 10-minute Heikin Ashi and 60-minute standard Supertrends remain available as plot context and selectable gates.

The three higher-timeframe requests now explicitly use the exchange-defined extended session by modifying the existing chart ticker, then wrapping that ticker in Heikin Ashi for the 10m/20m requests. This means HTF context can include ETH even when the chart is set to RTH. The 1m Supertrend itself still uses chart bars; signals are accepted only when the next open is inside RTH. `session.extended` follows TradingView's exchange session, not a custom 08:30 ET cutoff.

Defaults are TP20 points, maximum initial risk 80 points, and 360-minute spacing. Confirmed flips queue a market entry for the next 1m open. Stops may trail after completed bars, and positions flatten at the RTH close. The target is 20 points; it is not a measured 9:1 payoff profile.

## Code issues found and fixed

- `alertcondition()` does not create alerts for a strategy. The entry orders now carry `alert_message` strings (`ICARUS LONG FILL` / `ICARUS SHORT FILL`). To receive fills, create a TradingView strategy alert for **Order fills** with `{{ticker}} {{interval}} {{strategy.order.alert_message}} @ {{strategy.order.price}}`. The on-chart BUY/SELL markers still identify order submission. The Free plan has no persistent technical-alert slots.
- An allowed reversal canceled current orders and submitted a reversing entry, but later in that same calculation the still-open pre-fill position could recreate its old trailing bracket. The reversal branch now sets `flipExitQueued` before canceling orders, suppressing that stale bracket for the signal bar. The next bar can then set the new bracket from the actual fill.
- Higher-timeframe requests now force `session.extended`, so their context does not silently depend on the chart's session setting.

Static checks are in `research/test_free_pine_candidate_static.py`. Three tests pass for extended-session ticker selection, order-fill alert messages, and stale-bracket suppression. Static footprint: 3 `request.security` calls and 8 plot-family outputs. These checks do not compile Pine or test the TradingView broker emulator.

## Research and execution evidence

The locked 1m candidate uses standard-candle entries, confirmed 20m HA direction, TP20, max risk80, and 360-minute spacing. The 14,400-configuration screen used 16 observed RTH sessions. Its 20m HA pooled leader returned 15/16 wins (93.75%), PF 16.93 and +$5,575. The training slice was 10/11 (90.91%), PF 11.29; the five-trade later slice was 5/5 with undefined PF. Those data were used for selection and do not establish a long-run edge.

The partial 100-tick audit matched the 1m baseline across 12 trades from the September 3–21 overlap: 11 wins, 91.67%, PF 12.414, +$3,995 and $350 closed-trade drawdown. Contained 100-tick bars showed price trading through all 11 targets. The only stop was in a minute without a fully contained 100-tick bar, so the 1m stop was retained. No active minute touched both stop and target. The sample is short and already part of development; the 100-tick CSV contains OHLC volume bars, not trade-by-trade tape, so it cannot prove exact fills, queue priority, or top/bottom-tick execution.

A two-year 5-minute MNQ proxy of the same frozen ATR14/3.5, 20m-HA, TP20, risk80 and 360-minute rules returned 196/259 wins (75.68%), PF 0.928, -$5,970 and $13,535 closed-equity drawdown at NQ-equivalent costs. It averaged 2.49 trades/week, with 55/105 weeks below three. The later split was 102/134 (76.12%), PF 0.904, -$4,260. Five entry bars touched both stop and target; the conservative stop-first ordering made the aggregate negative, while target-first for all five would make it +$4,080. Five-minute OHLC cannot settle the sequence, so this is a timeframe-and-feed stress result, not evidence about the 1m NQ implementation. See the [5m proxy handoff](2026-12-22_mnq_5m_supertrend_locked_proxy.md); the separate [NQ 1,000-tick audit](2026-12-22_mnq_5m_nq1000tick_collision_audit.md) sequences two cases conditionally: stop-first July 7 and target-first July 23. The cross-feed scenario changes one outcome but remains negative, and the NQ bars do not prove MNQ fills.


The broader historical PULSE profile screen also failed the later split: all 50 one-factor variations were net-negative with PF below 1.0 in that split. The complete results are in `handoffs/2026-12-22_pulse_50_input_current_engine_screen.md`.

## Free-plan fit and remaining checks

The source is small and uses 3 unique HTF requests and 8 plot-family outputs, within the documented Pine request/plot ceilings. One script fits a Free chart. Free still limits loaded chart history to 5,000 bars, excludes Deep Backtesting and Bar Magnifier, and provides no persistent Pine technical alerts. A 1m chart therefore cannot independently validate the requested annual sample on Free.

The Pine source has not been compiled or replayed in TradingView. In particular, confirm that the modified ETH tickers load overnight 10m/20m/60m values on the intended continuous futures symbol and that next-open/reversal orders match the Python model. Until that check and a genuinely new forward sample exist, the requested long-run accuracy, weekly minimum, drawdown, risk ratios, and PF 9 target remain unmet.

## Reproduction files

- Pine: `pine/icarus_free_1m_supertrend_candidate.pine`
- Static checks: `research/test_free_pine_candidate_static.py`
- 100-tick replay: `research/nq_1m_100tick_exit_audit.py`
- 100-tick result: `research/nq_1m_100tick_exit_audit.json`
- 100-tick report: `handoffs/2026-12-22_free_1m_candidate_execution_audit.md`
