# IB midpoint Stage A directional diagnostic

**Rule frozen before this diagnostic:** the 10:30 ET close's side of the 09:30–10:30 Initial Balance midpoint predicts the direction of the first post-10:30 close beyond the frozen IB high/low. This is Stage A only: no 10m/20m HA gate, entry, stop/target, or parameter scan was run.

The 1m NQ/ES/YM archives are the specified event but only span the same 16-session window and have already been screened. Their results are cross-asset development diagnostics, not independent replications. The two-year MNQ-labelled 5m archive is a coarse proxy and also reused development data; it cannot establish 1m execution or independent forward performance.

| Dataset / split | Complete sessions | First breaks | Matches / opposite | Conditional match | Wilson 95% | Break coverage | Stage A lower >50%? |
|---|---:|---:|---:|---:|---:|---:|---|
| User NQ1! 1m standard OHLC / all | 15 | 13 | 11 / 2 | 84.62% | 57.77–95.67% | 86.67% | True |
| User NQ1! 1m standard OHLC / TUNE | 0 | 0 | 0 / 0 | n/a% | n/a | n/a% | False |
| User NQ1! 1m standard OHLC / HOLD | 15 | 13 | 11 / 2 | 84.62% | 57.77–95.67% | 86.67% | True |
| User NQ1! 1m standard OHLC / FORWARD | 0 | 0 | 0 / 0 | n/a% | n/a | n/a% | False |
| User ES1! 1m standard OHLC / all | 15 | 11 | 7 / 4 | 63.64% | 35.38–84.83% | 73.33% | False |
| User ES1! 1m standard OHLC / TUNE | 0 | 0 | 0 / 0 | n/a% | n/a | n/a% | False |
| User ES1! 1m standard OHLC / HOLD | 15 | 11 | 7 / 4 | 63.64% | 35.38–84.83% | 73.33% | False |
| User ES1! 1m standard OHLC / FORWARD | 0 | 0 | 0 / 0 | n/a% | n/a | n/a% | False |
| User YM1! 1m standard OHLC / all | 14 | 11 | 6 / 5 | 54.55% | 28.01–78.73% | 78.57% | False |
| User YM1! 1m standard OHLC / TUNE | 0 | 0 | 0 / 0 | n/a% | n/a | n/a% | False |
| User YM1! 1m standard OHLC / HOLD | 14 | 11 | 6 / 5 | 54.55% | 28.01–78.73% | 78.57% | False |
| User YM1! 1m standard OHLC / FORWARD | 0 | 0 | 0 / 0 | n/a% | n/a | n/a% | False |
| MNQ-labelled 5m standard OHLC coarse proxy / all | 490 | 449 | 346 / 103 | 77.06% | 72.95–80.71% | 91.63% | True |
| MNQ-labelled 5m standard OHLC coarse proxy / TUNE | 251 | 229 | 176 / 53 | 76.86% | 70.98–81.85% | 91.24% | True |
| MNQ-labelled 5m standard OHLC coarse proxy / HOLD | 239 | 220 | 170 / 50 | 77.27% | 71.29–82.31% | 92.05% | True |
| MNQ-labelled 5m standard OHLC coarse proxy / FORWARD | 0 | 0 | 0 / 0 | n/a% | n/a | n/a% | False |

A no-break session is reported separately, not silently dropped from coverage. The conditional interval answers direction among sessions with a defined bias and a first break; the unconditional match-per-complete-session metric is retained in the JSON so coverage cannot be hidden.

**No candidate was promoted by this result.** The JSON includes full date-by-date outcomes, incomplete weekdays, source and archive hashes, all split summaries, and exact rule wording. A pass on the 5m proxy would not substitute for a 1m replication. The separate Stage B replay is exploratory and cannot meet the clean final-holdout gate.

Machine-readable output: `/workspace/pine-script-holy-grail/research/ib_midpoint_stage_a_2026-12-22.json`.
