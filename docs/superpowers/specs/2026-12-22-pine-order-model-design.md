# Pine order-model replay design

## Intent

Give the current 1-minute Supertrend candidate a source-aligned Python order model so its finalists can be measured with explicit fill assumptions. The user wants the Pine strategy to be viable on TradingView Free and the research to reflect standard OHLC, confirmed 20-minute Heikin Ashi context, next-open execution, brackets, and RTH flattening.

## Goals

- Encode pending next-open entries across missing 1-minute bars.
- Apply Pine's one-minute-before-close entry buffer.
- Use the signal-relative bracket on the first fill bar, then rebase the stop from the observed fill as the Pine code does.
- Preserve the source's distinction between an RTH chart (no 09:29 signal bar) and an extended chart (possible 09:29-to-09:30 order).
- Preserve pending market fills at the next chart open across a missing session-close calculation, including an extended-session open.
- Close an existing position on the next open after an opposite flip even when the direction gate or cooldown blocks the reversal.
- Suppress flat re-entry when the strategy observes a bracket close on the same bar.
- Apply the configurable ET early-close schedule in the replay.
- Preserve the earlier screening simulator for exact reproduction of past grid artifacts.
- Keep same-bar OHLC stop/target ties explicitly stop-first as a conservative Python assumption.

## Non-goals

- Change the Pine strategy, its input defaults, or entry features.
- Claim TradingView compilation or exact broker-emulator parity; TradingView has not been run, and its ordinary OHLC collision path can differ from the Python tie rule.
- Recompute all prior grids. Those remain screening records from the legacy model; rerun only frozen finalists under the new source-aligned model.

## Approaches considered

1. **Change the existing `simulate()` behavior.** This would silently change outputs for every historical screen and handoff that imports it.
2. **Add a separate source-aligned simulator.** This preserves prior reproducibility and gives current finalists an explicit execution model. This is the selected approach.
3. **Add a Boolean mode to `simulate()`.** It avoids a new function but hides materially different order timing behind a flag and complicates downstream runners.

## Design

Add a separate function in `research/nq_1m_supertrend_ride_research.py`. It accepts the same bars, signal map, context map, bracket values, gate tuple, costs, spacing, and optional active-date/subbar inputs as the existing simulator. It returns the same `Trade` records. The current finalist replay will call the source-aligned function and report the fill-model name; existing grid runners continue to call the legacy function until separately rerun.

The frozen profile to recheck is the current Pine default: Supertrend ATR length 14 and factor 3.5 on 1-minute standard OHLC, confirmed 20-minute Heikin Ashi Supertrend direction gate, 20-point target, 80-point initial risk cap, and 360-minute spacing. Its signals are built by `research/icarus_1m_st_mtf_grid.py`; `research/icarus_free_1m_candidate_replay.py` is an older 10/3.0/60-minute-standard profile and is not the runner for this check.

Signals are evaluated at bar close. Eligible orders are queued for the next available open, with the signal-close cooldown and close-buffer checks applied at submission. A first-bar stop distance is derived from the signal close plus the declared market slippage. If that bracket survives the fill bar, the stop is rebased from the observed fill and the current confirmed Supertrend for subsequent bars. A same-bar bracket close prevents a new flat order from that bar's flip. Ambiguous same-bar target/stop touches remain stop-first in Python and are not described as TradingView fill parity.

## Validation

Seventeen synthetic tests cover missing-minute fills, the final-minute and early-close buffers, a gap-triggered first-bar stop, same-bar close/re-entry suppression, the conservative stop-first tie rule, RTH versus extended-chart pre-open behavior, allowed/blocked opposite-flip reversal, pending orders crossing a missing close calculation, exact scheduled-close handling, open-position persistence when an `eodBar` calculation is missing, early-close flattening, and cooldown timing after a delayed fill. A frozen current-default replay and the full existing unittest suite verify the integration. The output handoff distinguishes source-aligned rules from unverified TradingView broker behavior.
