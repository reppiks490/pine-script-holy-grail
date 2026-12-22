# SDD ledger — plan: docs/superpowers/plans/2026-12-22-pine-order-model.md

Branch: `codex/pine-order-model-replay` (base `b8f76a5`).

## Pre-flight scan

| Tasks | Shared file/interface | What is produced and consumed | Scan result |
|---|---|---|---|
| 1 ↔ 2 | `simulate_pine_order_model()` in `research/nq_1m_supertrend_ride_research.py` | Task 1 produces the replay API; Task 2 builds the frozen candidate replay with it. | Signature is stated consistently in the plan and the runner will use 14/3.5, 20m HA, TP20, risk80, 360m. |
| 1 ↔ 3 | `research/test_pine_python_order_parity_failures.py` | Task 1 changes four diagnostic probes into passing behavior tests; Task 3 runs them and the full suite. | Tests are included in Task 1 and verified in Task 3; no contradictory expectations. |
| 2 ↔ 3 | `research/icarus_pine_order_model_replay.py`, `README.md`, and finalist handoff | Task 2 produces the runner and report; Task 3 verifies outputs and wording. | Files created/modified in Task 2 are explicitly reviewed in Task 3. |

Per-task consistency check: Task 1's signature and synthetic probes match the design; Task 2 uses current Pine defaults rather than the older 10/3.0/60m runner; Task 3 names the focused and full test commands and requires unverified TradingView behavior to remain labeled. No internal conflict found.

Ruling: Keep the existing `simulate()` unchanged and add a separate source-aligned order model — this preserves published screening outputs while correcting the deployment finalist's research ledger; the cost if wrong is that older screening rows remain based on a less faithful fill model until rerun.

## Task status

- Task 1: complete after independent review and 17 focused tests. Removed the RTH preopen bootstrap, tested actual extended-chart bars, and added open-position-across-missing-close, early-close flattening, and delayed-fill cooldown cases. Legacy `simulate()` remains unchanged.
- Task 2: complete. Frozen default replay created with RTH/extended-chart pre-open sensitivity; results are in `research/icarus_pine_order_model_replay_2026-12-22.json` and the dated handoff.
- Task 3: complete. The independent reviewer found no new ordinary-bar, session, or order-transition mismatch in the latest simulator; the reviewer notes that stop-first OHLC and exact limit fills remain Python assumptions and do not establish TradingView emulator parity. The focused suite passed 17 tests and the complete research suite passed 52 tests. The frozen replay was rerun and reproduced its saved result.

## Recorded result

Primary RTH-chart replay returns 16 trades / 15 wins, PF 16.9286, +$5,575, $350 trade-close and daily-close drawdown on 16 development sessions. Training is 10/11 (90.91%); the five-trade later development slice is 5/5, but was already used by the parameter screen. Observed ISO-week counts are 5/5/5/1: all three complete five-session weeks have five trades, while the final partial week has one. Three complete weeks are too few to establish long-run weekly pace. These remain short development results, not fresh validation or a qualified edge. Daily risk ratios are recorded but too unstable to interpret after only 16 sessions.
