# Data Sources and Coverage

## User-owned GitHub sources

- `reppiks490/Icarus-engine`: research engine and a local MNQ-labelled five-minute tape.
- `reppiks490/multi-level-csv`: proprietary chart-export archives covering NQ, ES, YM, GC, SI, PL, PA, and BTC with multiple timeframes and overlapping variants.
- `reppiks490/csv-data-multi-chart-type`: chart-type index/archive; inspect pointers before treating any member as market bars.

## Local audited bars

- `mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv`: 140,609 five-minute rows, 2024-09-20 to 2026-09-18. SHA-256 `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486`. Some research scales this MNQ-labelled tape at $20/point for NQ-equivalent dollars; it is not actual NQ execution history.
- `mnq_5m_through_oct23.csv`: byte-identical to the file above; despite its name, it also ends September 18, 2026.
- `nq_yahoo_5m_recent.csv`: 13,528 rows from 2026-10-12 through 2026-12-22; separate-feed stress sample, not continuous with the historical MNQ tape.
- Massive futures aggregates: NQZ6 1-minute OHLCV for session_end_date 2026-10-01 through 2026-12-11, 70,995 filtered bars. The combined local export also contains NQH7 rows through 2026-12-22; file path `/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv`, 79,123 rows total, SHA-256 `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`. The public repo contains only the runner and derived summary. The period overlaps earlier 5m research and is cross-source stress evidence, not an untouched final holdout; see `handoffs/2026-12-22_massive_nq_1m_front_month_stress.md`.
- Massive futures aggregates: 2025 NQ front-month 1-minute OHLCV across NQH5, NQM5, NQU5, NQZ5, and NQH6 active windows from Jan 2 through Dec 31 ET. The five standardized files total 391,018 rows and produce 249 observed RTH sessions after the active-contract filter. Their hashes, roll boundaries, costs, and replay results are in `research/massive_nq_2025_lead_transfer.json`. Files remain in `/workspace/nq_validation_data`; no raw 2025 bars are published. These dates overlap earlier broad 5m MNQ proxy research and are not an untouched final holdout; see `handoffs/2026-12-23_nq_2025_front_month_transfer.md`.
- Expansion attempt: Massive 1m aggregate queries for NQH4 (January 2024) and NQZ4 (December 2024) returned zero records. This records those query responses only; it does not establish the provider's complete historical coverage policy.
- The 2025 RTH-only ORB input is `/workspace/nq_validation_data/nq_2025_front_month_rth_1m.csv`, 95,253 rows; SHA-256 `b72f76d92d0ef7e8d758f4c87ba352e83e5a26bc5cd72cbf461ee63a6c7b9167`. It is derived from the same five active-contract windows and remains outside the repository.
- User standard NQ 1-minute export: 22,068 rows from 2026-08-30 through 2026-09-21 ET, with 16 observed weekday RTH dates. The audited member is `Csv files for different chart types/CME_MINI_DL_NQ1!, 1 3.csv`; SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`. A later archive audit found that `1.csv` and `1 2.csv` overlap this file almost exactly, `1 5.csv` matches reconstructed 1-minute Heikin Ashi candles, and `1 4.csv` has different OHLC values with an undocumented chart type. None adds standard-OHLC holdout data; see `handoffs/2026-12-22_user_archive_1m_coverage_audit.md`.
- High-resolution user exports: 30-second NQ bars cover about eight RTH dates; one-second bars cover about one RTH day and only 177 minutes have all 60 seconds. 1000-tick bars cover about three months, 100-tick bars about 19 days, and 1-tick bars about five minutes. Tick-chart bars do not provide full order book, queue position, or guaranteed execution.
- `archive_market_data/`: 20-minute tapes for NQ, ES, YM, GC, SI, PL, PA, and BTC. Higher-timeframe screens have different source granularity across assets and are not exact Pine parity.
- Coverage note for the 2026 NQZ6 Massive 1m export: no bars are present from 15:00 to 16:00 ET on 2026-11-11, while the official CME holiday calendar lists normal Veterans Day trading. Treat this as a data gap, not a scheduled early close; any 2026 NQZ6 replay profile open across it needs separate evidence.

## Acquisition and handling

1. Do not merge standard OHLC and Heikin Ashi exports into one executable tape.
2. Resolve overlapping snapshots, partial last bars, timezone convention, continuous-contract rolls, and synthetic chart types before joining.
3. Keep raw proprietary bars out of this public workshop. Publish code, data manifests, and derived aggregate summaries only.
4. The feed manifest inspected for this research had no NQ/MNQ roots selected for the paid Databento feed. The inspected native GitHub Actions artifact contained no NQ/MNQ historical OHLC bars.
5. The 2026-10-23 cached-feed date in an earlier manifest is not supported by the local raw CSV; the accessible MNQ file ends 2026-09-18. The separate Yahoo NQ tape is not a substitute for the missing continuous futures history.
6. The TradingView $0 plan does not supply paid feeds. Keep the Pine deliverable self-contained; do not assume premium data, indicators, or long intrabar history.
