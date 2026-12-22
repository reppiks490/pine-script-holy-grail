<!-- Parent: ../AGENTS.md -->
<!-- Generated: 2026-12-22 | Updated: 2026-12-22 -->

# ultragoal

## Purpose

This directory tracks ordered goals, evidence, blockers, and checkpoints for the Pine strategy objective.

## For AI Agents

- Treat a code fix and performance qualification as separate checkpoints.
- Do not mark the goal complete until the current Pine compiles in TradingView and the performance targets pass an untouched, costed NQ 1-minute holdout.
- Append ledger events; do not rewrite prior evidence.

<!-- MANUAL: Add new milestone ids only through an append-only ledger event. -->
