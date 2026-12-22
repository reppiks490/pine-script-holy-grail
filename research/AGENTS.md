# Replay and evaluation

**Parent context:** `../AGENTS.md`

**Generated** 2026-12-22 · **Updated** 2026-12-22

The standard-library engine in `nq_1m_supertrend_ride_research.py` has two historical execution paths. `icarus_1m_st_mtf_grid.py` screens combinations. `icarus_pine_order_model_replay.py` models order submission and fills separately. [Mobius](mobius-corrected-ledger/AGENTS.md) is a separate one-position ledger.

Generate source hashes from the files read. Standardize timestamps to UTC bar opens before assigning ET sessions. For open-time signal joins require the context bar to have already closed. Treat adjusted price differences carefully at rolls and use actual NQ or MNQ point values.

Count a closed position once after all expenses. Include flat weeks, holiday schedules, scratches, ambiguous bars, risk and chronological splits. Record both sides of a negative finding. Avoid tuning on held-back dates. Use the root test command and replay relevant datasets when available. The [metric review](../handoffs/2026-12-22_metric_ledger_audit.md) explains known limitations.

## Manual Notes
