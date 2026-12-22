# TradingView scripts

**Parent context:** `../AGENTS.md`

**Generated** 2026-12-22 · **Updated** 2026-12-22

The lowercase `icarus_free_1m_supertrend_candidate.pine` is the reference for the original flip and trailing-stop model. The similarly named uppercase scripts are older versions. `PULSE_10m_researched_profile_v1.pine` preserves the larger research profile.

Use standard candles for orders and confirmed 10m/20m Heikin Ashi only for context. Label submitted signals separately from broker fills. Account for Pine v6 margin, session display, actual fill time, gaps and tick sizes. Keep the Free plan footprint small. Record script hashes and the checks actually run. The [Python model](../research/icarus_pine_order_model_replay.py) and static assertions cannot establish a TradingView compile or emulator match.

## Manual Notes
