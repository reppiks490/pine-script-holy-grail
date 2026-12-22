# Pine order-model synthetic probes

The initial four probes were added as deliberate red tests against the legacy `simulate()` implementation. Work then added a separate `simulate_pine_order_model()` to preserve the historical grid outputs while representing the current Pine source's pending-order and bracket timing.

The focused tests now pass (17 tests). The full research suite passed 52 tests on the latest run. They cover:

- pending entry fill at the next available open after a missing minute;
- the standard and configured early-close one-minute entry buffers;
- signal-close-relative stop distance on the first fill bar after an opening gap;
- suppression of flat re-entry when a bracket closes on the signal bar;
- conservative stop-first handling when one OHLC bar touches stop and target;
- 09:29-to-09:30 signal behavior for RTH versus extended chart sessions;
- next-open reversal when the HTF gate passes; and
- next-open position closure with no reversal when the HTF gate blocks it.
- an RTH pending order surviving a missing close calculation to the next RTH open;
- an extended-chart pending order filling at the first post-close chart open; and
- exact scheduled close-bar flattening, with no fabricated close when the close calculation is missing; and
- open-position persistence across a missing EOD calculation on both chart sessions;
- delayed-fill cooldown measured from the signal close; and
- a configured early-close flatten at the scheduled session close, without inventing an exit when that close calculation is absent.

Reproduce with:

```text
python -B -m unittest research.test_pine_python_order_parity_failures -v
```

The tests assert the new Python model's defined behavior. They do **not** prove TradingView broker-emulator parity: Pine was not compiled or run in TradingView, and Python resolves same-bar OHLC stop/target ties stop-first.
