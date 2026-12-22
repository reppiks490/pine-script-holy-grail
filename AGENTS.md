# ICARUS research workshop

**Generated** 2026-12-22 · **Updated** 2026-12-22

## Start here

Read [the continuation brief](handoffs/2026-12-22_omc_enabled_codex_handoff.md) and [the validation contract](docs/GOAL_SPEC.md). The objective is a Pine v6 strategy for a regular one-minute chart on TradingView Free. Keep the confirmed higher-timeframe Supertrend plots useful while flat. A model is experimental until its net returns and execution are independently checked.

| Directory | Where to start |
|---|---|
| [pine](pine/AGENTS.md) | Candidate scripts, chart assumptions and order timing |
| [research](research/AGENTS.md) | Simulators, data checks, parameter studies and tests |
| [handoffs](handoffs/AGENTS.md) | Reproducible findings, superseded claims and open work |
| [docs](docs/AGENTS.md) | Goal, data coverage and design history |

## Working together

- Check branch, revision, existing edits and ownership before changing files. Give independent researchers separate outputs. Compare results against the same settings, dates and fill model.
- Reproduce with `python -B -m unittest discover -s research -p 'test_*.py'`. Some market replays require separate local datasets. Record the actual inputs, counts, costs, code revision and corrections in a short handoff.
- Keep market files and full video captions outside the public history. Publish source, checksums, derived metrics, and links. Use the [workflow record](handoffs/2026-12-22_plugin_availability_and_use.md) to resume project tools when available.
- Keep the pre-2024-09-16 NQ and MNQ historical reserve separate from discovery. Consult the current study record before accessing results. Once a selection sees a period, label that period as used.

## Manual Notes
