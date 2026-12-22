# Data Sources and Coverage

## User-owned GitHub sources

- `reppiks490/Icarus-engine`: contains the MNQ 5-minute tape and research tools. The local manifest records 140,609 5-minute bars from 2024-09-20 04:05 UTC to 2026-09-18 21:00 UTC. Some studies scale the MNQ-labeled tape at $20/point for NQ-sized dollar results; those are not MNQ cash P&L.
- `reppiks490/multi-level-csv`: proprietary/all-rights-reserved chart-export archives. It includes NQ, ES, YM, GC, SI, PL, PA, and BTC plus overlapping chart variants and multiple timeframes.
- `reppiks490/csv-data-multi-chart-type`: an index archive; inspect its pointers before treating content as market bars.

## Local audited files

- `mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv`: 140,609 five-minute rows. SHA-256 `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486`.
- `mnq_5m_through_oct23.csv`: byte-identical to the file above; it ends September 18, 2026.
- `nq_yahoo_5m_recent.csv`: 13,528 rows from 2026-10-12 04:00 UTC to 2026-12-22 00:51 UTC; separate-feed sensitivity, not continuous long-run history.
- `archive_market_data/`: 20-minute tapes for NQ, ES, YM, GC, SI, PL, PA, and BTC; used in existing 192-cell broad screens.
- User archive `Csv files for different chart types.zip`: the audited standard NQ 1-minute snapshot contains 22,068 rows from 2026-08-30 22:00 UTC to 2026-09-22 01:47 UTC. Duplicates `1_2`/`1_3` overlap it; `1_5` matches Heikin Ashi close construction; `1_4` has millisecond-shifted duplicate times and is excluded from standard OHLC. Other assets have roughly 3–6 weeks of 1-minute bars. The user archive also has 2m/3m/5m and higher bars, with 20m/60m/240m exports covering longer windows.

## Acquisition and handling

1. Never merge standard OHLC and Heikin Ashi exports into one tape.
2. Resolve overlapping snapshots, partial last bars, timezone convention, continuous-contract rolls, and synthetic chart types before joining.
3. Keep raw proprietary bars out of this public workshop. Publish manifests, code, and derived aggregate summaries only.
4. Paid Databento NQ/MNQ history was not enabled in the feed manifest checked for the earlier study.
5. The TradingView $0 plan does not change offline research. Keep the Pine deliverable self-contained and use the free chart/account capabilities for deployment; do not assume paid indicator bundles or paid intraday history.