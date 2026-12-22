# 1m Supertrend Ride Pine parity note

[ICARUS_1m_ST_Ride_Experimental.pine](../pine/ICARUS_1m_ST_Ride_Experimental.pine) is a separate experimental v6 strategy alongside the measured 10-minute PULSE benchmark.

## Intended matches to the local research runner

- Signals and fill prices use the chart's standard 1m OHLC; the script blocks orders unless the chart is standard 1m.
- 1m Supertrend uses ATR(10) / factor 3 by default and internal direction `+1=bull`, `-1=bear`, with the research runner's seed convention.
- 10m/20m/60m context is accumulated from completed standard 1m bars in ET-aligned 09:30–16:00 and (optional) 18:00–08:30 segments. Context buckets are finalized only when the first 1m bar in the next bucket begins. A single HTF-source switch applies Heikin Ashi transformation after each aggregated bucket; it never changes execution prices.
- Confirmed 10m/20m/60m Supertrend lines are plotted visibly on the price chart. BUY/SELL labels appear only when the relevant gate, cooldown, session and entry checks pass and the strategy submits an order. Initial capital is $100,000.
- Entries are submitted on a confirmed 1m flip and use TradingView's next available open with 2 ticks slippage. Target defaults to 13 points; initial risk is capped at 80 points; cooldown is measured from the next-open timestamp. Entries are RTH-only; the open position is flattened on the final RTH bar.
- Stops ratchet from the 1m Supertrend only after the 1m bar closes, for subsequent bars. Opposite flips cancel the previous bracket and submit a next-open close/reversal subject to the same HTF gate and cooldown.

## Known differences / unverified Pine semantics

- The local Python execution model explicitly resolves a 1m bar touching stop and target as **stop first**. Pine's native broker emulator chooses fills from its OHLC path (or Bar Magnifier data); a `strategy.exit(stop, limit)` bracket cannot force the Python stop-first rule. Strategy Tester trade results can therefore differ on ambiguous bars. Use the Python runner's stop-first ledger for that comparison, and treat native Strategy Tester results as a separate emulator model.
- The target uses relative `profit` ticks on the entry bar, so it stays 13 points from actual fill. The initial `loss` ticks are estimated at signal close plus declared slippage because Pine does not expose the next open when the order is submitted. After the entry bar, the stop is recalculated from actual average fill and the stored signal Supertrend line. A large next-open gap can therefore alter first-bar stop behavior versus Python, which computes the stop from the actual next open.
- Pine's historical order-processing order for `strategy.cancel_all()` plus a market reversal, and `strategy.close_all(immediately=true)` on the final RTH bar, has not been verified against a live TradingView run. Check those boundary cases before relying on the exported trade list.
- The custom segment accumulator assumes the chart has the required extended 1m bars. If the data feed omits overnight bars, the “Overnight + RTH” option cannot reconstruct them. Its explicit ET bucket alignment is intended to match the local runner and may differ from TradingView's native `request.security()` HTF buckets.
- A submitted market order can fill after a missing 1m bar, at the next available bar's open. Pine cannot pre-know at the signal close whether the next 1m bar will be contiguous; the script does not cancel or reprice that delayed fill.
- The script is a design port, not a validated performance result. The local study is only a few weeks of data with a five-session holdout, so the short-sample metrics do not establish a stable edge.
