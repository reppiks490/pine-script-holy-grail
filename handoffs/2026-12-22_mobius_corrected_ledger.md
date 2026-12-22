# Corrected Mobius ledger replay — 2026-12-22

The pasted Mobius indicator does not define an executable portfolio ledger. I replayed its locked defaults with causal pivot confirmation, next-bar entry, one open trade, six-hour entry spacing, costs, adverse stop/target ambiguity, and terminal exits.

| Sample | Trades | Wins | Win rate | PF | Net | Closed DD | Trades/week |
|---|---:|---:|---:|---:|---:|---:|---:|
| NQ 1m short | 31 | 5 | 16.13% | 0.520 | -$3,700 | $4,180 | 7.75 |
| MNQ 5m proxy | 834 | 250 | 29.98% | 0.844 | -$5,508 | $7,358 | 7.94 |

Eight event/exit checks and independent terminal-ledger reconciliation passed. Both samples show that the indicator's defaults produce plenty of entries but fail the profit and accuracy objectives. No parameter search was performed.

Full assumptions, chronological splits, weekly counts, event diagnostics, and artifact hashes are in [`research/mobius-corrected-ledger/README.md`](../research/mobius-corrected-ledger/README.md). Reproduce with:

```bash
python -B research/mobius-corrected-ledger/mobius_reversal_ledger.py
```
