# Pine Order-Model Replay Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a separate Pine-order-model replay that handles the current 14/3.5, 20m-HA finalist's queued orders and first-bar bracket behavior without changing earlier screening results.

**Architecture:** Keep the legacy `simulate()` intact and add `simulate_pine_order_model()` beside it. Use the same `Bar`, `Signal`, `Trade`, gate, cost, and stop-first OHLC helpers, with a dedicated state loop for Pine's order timing.

**Tech Stack:** Python standard library and the repository's existing `unittest` suite; no new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-22-pine-order-model-design.md`

## Global Constraints

- Preserve existing grid outputs by leaving legacy `simulate()` behavior unchanged.
- Use standard 1-minute OHLC for fills and confirmed HTF signal context.
- Preserve the source's 09:30–16:00 ET window, one-minute close buffer, configured cooldown, and $2.50 per-side / two-tick NQ cost model.
- Resolve Python same-bar stop/target ties stop-first and label this as conservative OHLC modeling, not TradingView emulator parity.
- Do not change Pine defaults or claim a validated trading edge.

## Review Focus

- Missing-minute gap: the queued market order fills at the first available open, and does not silently disappear.
- 15:58 close boundary: a 15:59 next-open order is not submitted because of the one-minute buffer.
- Opening gap: the first fill bar uses signal-relative stop distance before the stop is rebased for later bars.
- Same-bar close and flip: a newly flat position cannot re-enter from the same bar's signal.
- Ambiguous same-bar target/stop: the conservative stop-first ordering is recorded as a Python assumption.

---

### Task 1: Add source-aligned order model

**Files:**
- Modify: `research/nq_1m_supertrend_ride_research.py`
- Modify: `research/test_pine_python_order_parity_failures.py`

**Interfaces:**
- Consumes: `Bar`, `Signal`, `Trade`, `gate_pass()`, `rth_calendar()`, `close_trade()`, `touch_exit()`.
- Produces: `simulate_pine_order_model(raw_bars, signals, st_context, target_pts, max_risk_pts, gates, *, slippage_ticks=2, point_value=20.0, commission_per_side=2.5, cooldown_minutes=0, active_session_days=None, execution_subbars=None, chart_session='rth', session_close_overrides=None) -> list[Trade]`.

- [x] Update the probes to call `simulate_pine_order_model()` and name the successful source behaviors, including conservative stop-first handling.
- [x] Confirmed the new API was absent before implementation; the first seven focused probes failed only at the explicit missing-API guard.
- [x] Implemented the state/fill rules separately, leaving legacy `simulate()` untouched.
- [x] Focused tests pass: 17 tests, including missing bars, close buffers, first-fill brackets, chart-session pre-open gaps, post-close pending fills, open-position persistence without an `eodBar`, early-close flattening, delayed-fill cooldown, and both allowed and blocked reversals.

### Task 2: Re-run the frozen finalist and publish its execution model

**Files:**
- Create: `research/icarus_pine_order_model_replay.py`
- Create: `handoffs/2026-12-22_pine_order_model_finalist_replay.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: the source-aligned simulator from Task 1 and the existing user-owned NQ OHLC exports.
- Produces: a frozen-profile ledger summary labeled as source-aligned Python execution, with any differences from the old screen disclosed.

- [x] Build the frozen 14/3.5 / 20m-HA / TP20 / risk80 / 360m profile using `research/icarus_1m_st_mtf_grid.py` signal construction and call `simulate_pine_order_model()`.
- [x] Replay the NQ 1-minute tape and record hashes, costs, counts, week counts, PF, net, drawdown, and daily risk ratios.
- [x] Update the README to distinguish old screening metrics from the new execution-model result and retain the no-holdout limitation.

### Task 3: Verify and close the workstream

**Files:**
- Verify: `research/test_pine_python_order_parity_failures.py`
- Verify: full `research/test_*.py` suite
- Review: `research/icarus_free_1m_candidate_replay.py`, `README.md`, and the new handoff

- [x] Run focused tests and the full research suite after source review: 17 focused and 52 total tests passed (`python -B -m unittest discover -s research -p 'test_*.py' -q`).
- [x] Confirm no legacy `simulate()` results were regenerated or relabeled as Pine-parity evidence.
- [x] Confirm the handoff states that Pine compilation and TradingView broker-emulator behavior are unverified.
- [ ] Commit only the parity model, tests, replay update, and their documentation.
