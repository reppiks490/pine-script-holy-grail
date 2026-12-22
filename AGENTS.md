<!-- Generated: 2026-12-22 | Updated: 2026-12-22 -->

# Pine Script Holy Grail

## Purpose

This repository researches a standard-OHLC 1-minute NQ strategy with confirmed higher-timeframe context. Pine is the deployment target; Python runners and archived bars are the research harness. The goal contract in `docs/GOAL_SPEC.md` is the source of truth for entry, execution, cost, and performance requirements.

## Key Files

| File | Description |
|------|-------------|
| `README.md` | Current research status and candidate evidence |
| `docs/GOAL_SPEC.md` | Strategy and validation contract |
| `docs/DATA_SOURCES.md` | Data provenance and coverage limits |
| `pine/icarus_free_1m_supertrend_candidate.pine` | Current 1-minute NQ candidate |
| `research/test_free_pine_candidate_static.py` | Static checks for Pine source invariants |

## Subdirectories

| Directory | Purpose |
|-----------|---------|
| `docs/` | Project scope and data policy (see `docs/AGENTS.md`) |
| `handoffs/` | Dated research handoffs and audit notes (see `handoffs/AGENTS.md`) |
| `pine/` | Pine strategies and experiments (see `pine/AGENTS.md`) |
| `research/` | Python runners, derived results, and tests (see `research/AGENTS.md`) |
| `.omc/` | Workflow specs, state, and goal ledger (see `.omc/AGENTS.md`) |

## For AI Agents

### Working In This Directory

- Keep standard 1-minute NQ execution separate from MNQ 5-minute proxy results.
- Do not claim an edge from screened or reused holdout data. Report sample size, Wilson intervals, full ET weeks, costs, drawdown, and data provenance.
- Keep raw proprietary bars outside this public repository.
- Treat Pine compilation, emulator parity, and broker fills as unverified until checked in TradingView.
- The current Pine candidate uses an illustrative 10% simulated margin. This is not a broker margin quote.

### Testing Requirements

- Run the local research suite with `python -B -m unittest discover -s research -p 'test_*.py'`.
- A missing user-owned NQ 100-tick export is reported as a skip. Full MNQ replays may also need the external `trading_research` module and raw bars.
- Python tests do not compile Pine or certify TradingView order behavior.

### Common Patterns

- Keep signals causal: confirmed bars enter at the next executable price.
- Use confirmed higher-timeframe values and avoid lookahead.
- Apply commission, slippage, instrument point value, and conservative same-bar stop/target ordering.

## Dependencies

### Internal

- `docs/GOAL_SPEC.md` defines acceptance criteria.
- `pine/` contains the deployment candidate.
- `research/` contains simulations, reports, and regression checks.

### External

- TradingView Pine Script v6 and broker emulator.
- User-owned raw market data and optional research modules, kept outside this repository.

<!-- MANUAL: Keep any manually added project notes below this line. -->
