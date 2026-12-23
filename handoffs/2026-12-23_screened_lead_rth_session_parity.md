# Screened Supertrend lead and RTH boundary parity — 2026-12-23

## Candidate

Separate exploratory Pine file: `pine/icarus_nq_1m_supertrend_screened_lead.pine`.

- Supertrend(14, 3.0)
- Confirmed 10m HA + 20m HA + 60m standard direction gate
- TP13, maximum initial risk100, 480-minute entry spacing
- 10% illustrative strategy margin and existing alert payloads
- Strict RTH-open guard: signals closing exactly at 09:30 ET are skipped

The input profile came from a 3,456-combination NQZ6 screen on the same calendar window. The screen's later split was inspected, so this lead is not forward-qualified. The original `icarus_free_1m_supertrend_candidate.pine` remains unchanged.

## RTH/extended chart timing

The local PineTS comparison initially produced two more entries in extended-chart mode than the Python RTH-chart model. The first divergence was an Oct 28 signal on the 09:29 ET bar, with its next-open fill at 09:30. An RTH-only chart has no 09:29 chart bar to calculate that signal, while an extended chart does.

The lead uses `time_close > rthOpenTs` and skips signals whose bar closes exactly at 09:30 ET. Across the NQZ6 tape, four 1m flips were at that boundary; two passed the HTF gate. After the guard, the Python replay and local PineTS ledger matched in both chart-session modes.

## Results after the boundary guard

Source: Massive NQZ6 1m, 2026-10-01 through 2026-12-11, 52 RTH sessions and 70,995 bars. Combined export SHA-256 `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`.

| Window | Trades / wins | Win rate | Wilson 95% interval | PF | Net | Trade-close DD |
|---|---:|---:|---|---:|---:|---:|
| Full | 43 / 42 | 97.67% | 87.94–99.59% | 11.769 | +$9,800 | $910 |
| Train, 36 sessions | 30 / 29 | 96.67% | 83.33–99.41% | 8.126 | +$6,485 | $910 |
| Later, 16 sessions | 13 / 13 | 100.00% | 77.19–100.00% | Undefined (no losses) | +$3,315 | $0 |

All ten full ET weeks had at least three trades. Pace is 4.13 trades per five sessions, or about 207 trades per 50 weeks. The 95% Wilson lower bounds remain below 92%; the observed sample is also far below 160 trades. The later segment was inspected during the 3,456-row screen, so its 13/13 result is not an untouched holdout.

The NQH7 post-roll check with this profile returned five target winners over six complete RTH sessions. That short sample shares dates with prior Yahoo NQ=F research and is not independent validation.

## Local Pine runtime

PineTS 0.13.1 executed this exact Pine hash: `69edefef4985447916aff3dd6a2d24a61a48e4391fd9ed6366ee7179af721521`.

- 70,995 chart bars produced 283,980 matched 1m/10m/20m/60m plot values.
- All 43 closed trades matched the Python reference in both extended and RTH session modes after applying the strict 09:30 signal guard to the reference.
- `pinescript-v6-validator` 0.4.3 reported zero diagnostics for this lead source.
- A second local check on 9,329 post-roll NQH7 bars (SHA-256 `3d5bd69985a650d335ce1edab74437e877a648cdce16afdb9905e3d6e7ecf420`) matched 37,316 plot values and six trades in both session modes. This includes one trade in the partial Dec 22 session and is parity evidence only, not a performance sample.
- Runtime code is from `research/pine_runtime/` on `codex/pine-order-tick-parity-20261222` at `f82d3d6f77ce57fa37ac7fa90045f1551f830bbf`.

### Latest calendar-corrected Pine revision

The current Pine source after removing the unsupported 2026-11-11 early-close override has SHA-256 `6eff41f78aa7ce225f33a9efc2cf6416bb8f526f4d445a3e6f5bb9bd51e52898`. A fresh local run used PineTS 0.13.1 and `pinescript-v6-validator` 0.4.3; the validator returned zero diagnostics and PineTS returned zero warnings.

- The deterministic 5,520-bar run passed its malformed-v6, typo, HA-provider, and six broker-control checks.
- On the archived September chart sample, 22,068 chart bars produced 88,272 matching plot values and 11 closed trades; entry/exit ledgers matched both Python session modes exactly.
- On the full NQZ6 sample, 70,995 chart bars produced 283,980 matching plot values and 43 closed trades; entry/exit ledgers matched both Python session modes exactly. The runtime 1m input hash was `aedad04320bc077a142dd4dc2d0b511e10234c85c029b6f7660c018be584c2f3`.
- The runner used the source checker and PineTS runtime from the pinned local harness. This validates the current source through that independent local implementation, not through TradingView.

This is local PineTS/reference parity, not TradingView compilation or broker-emulator verification. Native TradingView compile remains unverified.

## Reproduction

Run `python -B research/massive_nqz6_screened_lead_replay.py` when the local Massive export exists at `/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv`. Results are written to `research/massive_nqz6_screened_lead_replay_2026-10-01_to_2026-12-11.json`. Raw NQ bars stay outside the repository.
