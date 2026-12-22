# Current Free-plan Pine and replay audit

Audit scope: current ICARUS 1m strategy source, Free-plan limits recorded in this repository, and parity between the Pine order model and the Python replay. This is a source and artifact review only. No tests were run and no Pine defaults or strategy files were edited.

## Finding summary

The canonical current candidate is `pine/icarus_free_1m_supertrend_candidate.pine`, SHA-256 `b48be3d0ffc38d442d859f7f50165a393247b36e0437cab965a76cc5dd316b1b`. It is 282 lines and has four `request.security()` calls: extended-session standard 1m signal, extended-session standard 60m context, and extended-session 10m/20m Heikin Ashi contexts (`pine/icarus_free_1m_supertrend_candidate.pine:102-111`). It has six `plot()` plus two `plotshape()` call sites (`:271-278`), no lower-timeframe request, no drawing-object allocation, and one loop that parses the manual early-close string (`:51-100`). The previous “three security calls, no loops” descriptions counted only the three HTF requests or refer to an older source revision.

The code footprint is comfortably under the Pine limits cited in the repository's 2026-12-22 plan audit: 40 unique requests and 64 plot counts. Four direction-colored plots may count as extra plot units, but the total remains small. The important Free-plan constraint is history and validation: the recorded plan limit is 5,000 chart bars, without Deep Backtesting, CSV trade export, Bar Magnifier/high-detail fills, or persistent technical alerts (`handoffs/2026-12-22_tradingview_free_plan_audit.md:7-18,36-50`). Free can support a compile and short-window smoke check; it cannot supply a year of 1m validation. Plan entitlements can change, so the dated plan figures should be checked against the user's current account before relying on them.

No obvious source-level higher-timeframe lookahead leak is present. The 10m/20m/60m functions return `[1]` values with `lookahead_on`, and the 1m flip is taken from a confirmed bar with `lookahead_off` (`pine/icarus_free_1m_supertrend_candidate.pine:42-49,102-111,126-143`). Actual Pine compilation, request merge timing on the intended NQ symbol, and broker-emulator behavior remain unverified.

## Current source identity and stale artifacts

- `README.md:22,73` names the lowercase `pine/icarus_free_1m_supertrend_candidate.pine` as current and supplies its current hash. The README's old 271-line count is stale; the current file is 282 lines.
- `pine/ICARUS_Free_1m_ST_ScreenedCandidate.pine` is an older, materially different copy (200 lines; SHA-256 `71b90092d6d277b8d02f1c7c726182d1e015980cb09a999be0d830cacc98d3e2`). Its 1m Supertrend is chart-local, its close is fixed at 16:00, and it still has `alertcondition()` calls (`pine/ICARUS_Free_1m_ST_ScreenedCandidate.pine:42-63,155-160,199-200`). Do not treat it as a byte-for-byte or behaviorally current deployment copy.
- `handoffs/2026-12-22_free_1m_pine_parity_audit.md` describes the earlier chart-session dependency and fixed-close mismatch. The 1m extended-ticker request and manual ET close schedule were later added; the update is documented in `handoffs/2026-12-22_cross_source_research_followup.md:50-54` and visible in the current Pine at `:51-111,115-124,229-242`.
- `handoffs/2026-12-22_free_plan_1m_grid_update.md:11-21` and parts of `handoffs/2026-12-22_free_1m_candidate_execution_audit.md:5,17` still describe the older `ICARUS_Free_1m_ST_ScreenedCandidate.pine` or the three HTF calls as the footprint. Use the lowercase file and current hash above for source review.

The no-cost plan audit concerns both the 10m PULSE script and an earlier 1m experimental file, not just this current candidate. Its listed plan ceilings are still useful for a first pass, but current source counts above replace the older 1m counts.

## Source behavior and limits

### Series and candle sources

- `ticker.modify(syminfo.tickerid, session=session.extended)` is used for all four calculation series. The 1m entry flip and the optional 60m gate use standard OHLC; 10m and 20m requests wrap the same extended ticker with `ticker.heikinashi()` (`:102-111`). The selected default gate is 20m HA (`:36-37`).
- `chart.is_standard` and 1m timeframe checks gate trades (`:113,126-127`). Orders and bracket prices are based on the strategy chart's OHLC, which is standard because the chart guard blocks HA/non-standard chart types. Thus the 20m HA values are direction context only; they are not execution/fill prices. `fill_orders_on_standard_ohlc=true` is also set in the declaration (`:1-16`).
- The code does **not** check the ticker root or symbol. `chartOK` only checks timeframe and candle type (`:113`). The script can therefore run on another standard 1m symbol, while the Python grid and research target are NQ. Deployment instructions must pin the intended NQ continuous contract, or a later code change should add a symbol guard.
- The current script's 1m Supertrend is calculated inside the extended-session `request.security()` call (`:102-104`); it no longer requires the visible chart itself to show overnight bars to carry overnight signal state. Entries still use chart bars and are ET RTH-gated (`:115-124,186-188`). A regular-session chart retains more loaded chart bars than an extended-session chart but does not turn Free's Strategy Tester into an annual dataset.

### Lookahead and order mechanics

- `f_previous_supertrend()` computes Supertrend in the requested timeframe and returns the prior line/direction (`:42-45`). Combining that offset with `lookahead_on` on the 10m/20m/60m calls is the standard confirmed-HTF pattern; a current, incomplete HTF candle is not exposed to the 1m gate. The 1m request uses `lookahead_off`; `barstate.isconfirmed` gates flip handling (`:102-111,126-143`). This is source-level review, not proof of TradingView merge behavior.
- `process_orders_on_close=false` means a confirmed signal submits a market order for the next available tick/open; the default stop/target is attached at submission (`:12-16,186-216`). Order-fill messages are present on entries, exits, reversal closes, and session close. The BUY/SELL shapes are named “order submitted” and mark submission, not fill (`:205-225,232-236,277-282`). The dated Free-plan audit says Free has no persistent Pine technical-alert slots; if that entitlement remains, the payloads cannot provide persistent Free alerts.
- The initial relative stop distance is estimated from signal close plus two ticks (`:150-155,197-216`). After Pine observes the actual fill, it re-computes the absolute stop/target from `strategy.position_avg_price` (`:167-184`). A next-open gap can therefore change the first-bar stop behavior: Pine's pre-attached stop is still the signal-close estimate during that bar, whereas the current Python `open_trade()` sets the stop from the actual next open immediately (`research/nq_1m_supertrend_ride_research.py:328-352`). A parity replay should model Pine's two-stage bracket or explicitly treat this as a difference.
- The completed-bar Supertrend trail is updated for the following bar (`:243-263`), which matches the Python replay's “current bar range first, then trail for next bar” ordering (`research/nq_1m_supertrend_ride_research.py:466-487`). Opposite flips cancel orders and either reverse or submit a close (`:186-227`); TradingView order processing around cancel-plus-reversal remains unverified.
- Pine's `backtest_fill_limits_assumption=0` allows an emulator target fill at an exact OHLC touch, but it does not prove queue priority. With no Bar Magnifier or lower-timeframe execution stream in this script, Pine's assumed OHLC path can resolve a stop/target collision differently from the Python replay's explicit stop-first rule (`research/nq_1m_supertrend_ride_research.py:365-379`). Free cannot be used to force or validate the Python stop-first sequence based on the cited plan audit.

### Session and calendar behavior

- The entry window is weekdays 09:30–16:00 ET, with a one-minute entry buffer and a configurable early-close timestamp (`:115-124`). The only preset override is 2026-09-07 13:00. The parser rejects malformed values and chooses the earlier duplicate date (`:51-100`); future early closes still require manual schedule maintenance.
- The session-close branch cancels working orders even when flat, then closes an open position with an immediate close order (`:229-242`). A gap in chart bars across the configured close can defer the next script calculation; Pine has no order time-in-force. This is explicitly called out in `README.md:22` and `handoffs/2026-12-22_cross_source_research_followup.md:52-54`.
- The Python replay closes at the final observed RTH bar of each date (`research/nq_1m_supertrend_ride_research.py:489-505`), while Pine relies on explicit 16:00/default or manually scheduled time. For a future/other dataset, these policies are not equivalent unless the calendar is maintained or the Python replay uses the same close schedule.

## Concrete Python/Pine replay gaps

`research/icarus_1m_st_mtf_grid.py` is the closest current-default research source: it applies the same length/factor across 1m/10m/20m/60m, derives 10m HA, uses the native 20m HA and 60m exports, and maps only completed HTF bars (`:1-9,38-75`). It screens settings but does not reproduce every current Pine order detail.

1. **Gap-filled next open.** The Python flat-entry path looks up only a signal at `bar.ts - 60` (`research/nq_1m_supertrend_ride_research.py:456-464`). Pine has a pending market order that can fill at the next available bar after a missing minute (`pine/icarus_free_1m_supertrend_candidate.pine:186-216,229-242`). A replay must queue the order until the first next open Pine could fill, or identify and exclude such gaps consistently.
2. **Late-session buffer.** Pine blocks entries whose next open is within one minute of the configured close (`:123,186-188`). The Python simulator can enter on the final observed RTH minute if the prior-minute signal exists, then close it at the session end (`research/nq_1m_supertrend_ride_research.py:456-464,489-498`). The existing cross-source note says no current default-profile entry fell in the one-minute buffer on the development tape (`handoffs/2026-12-22_cross_source_research_followup.md:52-54`), but the policies still need to be made equal for future replays.
3. **Stop state on the entry bar.** The Pine first-bar relative bracket is based on an estimated entry; it is replaced with fill-based absolute levels only after the fill is observed (`:167-184,197-216`). The Python simulator starts with actual-open-derived levels (`research/nq_1m_supertrend_ride_research.py:328-352`). Opening gaps can change a first-bar stop outcome.
4. **Close and re-entry sequencing.** Pine tracks `closedThisBar` and suppresses flat entry on a bar where a strategy exit was newly observed (`:161-165,186-190,265-269`). The Python replay does not have the same flag; after a bracket exit, it can consider the prior-bar signal on the next RTH bar (`research/nq_1m_supertrend_ride_research.py:428-475`). Compare event-by-event before calling the trade ledgers equivalent.
5. **Intrabar tie resolution.** The Python simulator is explicitly stop-first when both levels are touched (`research/nq_1m_supertrend_ride_research.py:365-379`). TradingView's ordinary emulator uses its inferred OHLC path. These should be reported as separate fill models unless magnified data is available and the same sequence can be replayed.

The 14,400-row grid's source record confirms 22,068 1m bars and 16 RTH sessions, with max source gap 176,460 seconds; the 20m HA export matched a 1m-derived construction on 1,073 completed bars after a 30-bar warm-up (`research/icarus_1m_st_mtf_grid_14400_summary.json: sources, context_parity`). This is useful context-mapping evidence, not a TradingView compile or broker-emulator comparison. Raw OHLC inputs live outside this repo (`/workspace/user_nq_chart_exports/`), so a future replay report should retain input hashes and disclose when that data is unavailable.

## Recommended minimal deployment/replay shape

For a minimal Pine deployment retaining the current default behavior, keep:

1. A Pine v6 strategy guard for **NQ**, standard candles, and 1m.
2. An extended-session standard 1m Supertrend/flip request with confirmed-bar handling, plus one extended-session 20m Heikin Ashi Supertrend request returning `[1]` with `lookahead_on`.
3. ET RTH entries, the configured early-close calendar/buffer, next-open order processing, one-contract bracket and completed-bar trail, cooldown, reversal/close paths, and order-fill alert payloads.
4. Only the context/stop/target and submitted-order plots needed to inspect the setup. The optional 10m/60m contexts and eight-way gate selector are not required by the saved 20m-HA default.

The compact script should keep a manual early-close schedule or consume a verified exchange calendar. Dropping the schedule just to reduce code would restore a known early-close mismatch. `request.security_lower_tf()` is not needed for the strategy signal and would not replace Free's unavailable Bar Magnifier.

Keep the Python replay separate from the deployable Pine file. It should consume standard 1m NQ OHLC with extended history for the 1m signal, derive/verify 20m Heikin Ashi from the same source or a hash-pinned native export, and use the previous completed 20m state as-of the signal bar. The ledger should record signal time, side, 20m state, next-open fill time/price, first-bar relative stop, subsequent absolute stop/target, close reason, fees/slippage, and session close. Match the Pine's pending-order/gap, final-minute buffer, close/reversal, and fill timing rules. If exact Bar Magnifier data is not available, publish the Python stop-first ledger and TradingView emulator results as separate models rather than describing them as Pine parity.

## Evidence reviewed

- `pine/icarus_free_1m_supertrend_candidate.pine` (current SHA-256 above)
- `pine/ICARUS_Free_1m_ST_ScreenedCandidate.pine` (older duplicate)
- `research/icarus_1m_st_mtf_grid.py`
- `research/nq_1m_supertrend_ride_research.py`
- `research/icarus_1m_st_mtf_grid_14400_summary.json`
- `research/test_free_pine_candidate_static.py` (read only; not run)
- `handoffs/2026-12-22_tradingview_free_plan_audit.md`
- `handoffs/2026-12-22_free_1m_pine_parity_audit.md`
- `handoffs/2026-12-22_free_1m_candidate_execution_audit.md`
- `handoffs/2026-12-22_cross_source_research_followup.md`
- `README.md`
