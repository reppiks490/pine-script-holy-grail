<!-- Parent: ../AGENTS.md -->
<!-- Generated: 2026-12-22 | Updated: 2026-12-22 -->

# pine

## Purpose

This directory contains the current Pine strategy and research-only Pine experiments.

## Key Files

| File | Description |
|------|-------------|
| `icarus_free_1m_supertrend_candidate.pine` | Current standard-OHLC 1-minute NQ candidate |
| `icarus_nq_1m_supertrend_screened_lead.pine` | Separate NQZ6-screened lead with strict RTH-open boundary guard and observed 2025–2026 early-close schedule; not forward-qualified |
| `ICARUS_Free_1m_ST_ScreenedCandidate.pine` | Earlier compact screened candidate |
| `ICARUS_1m_ST_Ride_Experimental.pine` | Experimental hand-built HTF Supertrend port |
| `PULSE_10m_researched_profile_v1.pine` | Separate 10-minute PULSE profile |

## For AI Agents

- Preserve the current candidate's standard 1-minute OHLC execution and confirmed HTF context unless the user explicitly changes scope.
- Keep margin, session close, cooldown, and order-fill alerts explicit.
- Do not tune signal parameters without a predeclared chronological test and suitable data.
- The 10% strategy margin is an illustrative emulator setting, not a broker rate.
- Static tests do not prove Pine compilation or broker-emulator parity.

## Testing Requirements

- Run `python -B -m unittest discover -s research -p 'test_free_pine_candidate_static.py'` for source invariants.
- Compile and replay in TradingView before calling a Pine revision deployable.

<!-- MANUAL: Add per-script notes below this line. -->
