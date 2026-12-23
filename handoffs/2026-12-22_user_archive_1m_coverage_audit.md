# User archive NQ 1-minute coverage audit — 2026-12-22

## Purpose

Check whether the user-owned `reppiks490/multi-level-csv` chart archive contains a longer, previously unused standard-OHLC NQ 1-minute period. Raw archive bars remain outside this repository.

## Source and method

- Repository: `reppiks490/multi-level-csv`, default branch `main`, commit `a441ec1fab7f50ce9ea5e8a0f58818a855fc102a`.
- Archive member: `Csv files for different chart types.zip`, Git blob `94b377074a81e7467cb26ca1ec652f86a65e2df5`.
- Retrieved archive SHA-256: `f003a8f6b045adecc1c89e44ce02b2154a98734f1b34d56f1e34a44c014a1444`.
- Compared timestamp ranges, shared timestamps, OHLC equality, and the 1-minute Heikin Ashi formula against the already documented `CME_MINI_DL_NQ1!, 1 3.csv` member.

## Findings

| Archive member | Rows | ET time range | Comparison with `1 3.csv` | Use for standard-OHLC validation |
|---|---:|---|---|---|
| `CME_MINI_DL_NQ1!, 1.csv` | 22,052 | Aug 30 18:00–Sep 21 21:31, 2026 | 22,052 shared timestamps; 22,051 exact OHLC rows | Near-duplicate of screened data |
| `CME_MINI_DL_NQ1!, 1 2.csv` | 22,061 | Aug 30 18:00–Sep 21 21:40, 2026 | 22,061 shared timestamps; 22,060 exact OHLC rows | Near-duplicate of screened data |
| `CME_MINI_DL_NQ1!, 1 3.csv` | 22,068 | Aug 30 18:00–Sep 21 21:47, 2026 | Existing audited standard-OHLC export; SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d` | Already screened; 16 observed RTH dates |
| `CME_MINI_DL_NQ1!, 1 4.csv` | 19,409 | Jul 2 00:00–Sep 21 21:49, 2026 | 6,147 shared timestamps; one exact OHLC row. The export has 58 RTH dates, but its chart type is undocumented and prices do not match standard OHLC. | Exclude until source/chart type is identified |
| `CME_MINI_DL_NQ1!, 1 5.csv` | 22,084 | Aug 30 18:00–Sep 21 22:03, 2026 | Reconstructed 1-minute Heikin Ashi OHLC matches 22,067 rows; timestamps extend slightly beyond the standard export. | HA context only; not executable standard OHLC |

The archive therefore contains no additional independent standard-OHLC NQ 1-minute window. The apparent July–September extension is in a bar series whose chart type is unknown and whose OHLC does not match the standard export. No strategy parameters were changed from these files.

## Continuation

Keep the existing performance and TradingView gates open. A further candidate search can use the documented development tapes, but it cannot satisfy the untouched forward-period requirement. Do not add the proprietary raw archive or any extracted OHLC bars to this repository.
