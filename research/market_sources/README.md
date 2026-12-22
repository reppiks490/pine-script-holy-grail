# Rebuild the private futures samples

The files here contain code, source hashes and coverage metadata as of December 22, 2026. Keep all raw and processed market files outside the repository. Confirm that your use is allowed by the provider. Public downloads and uploader license labels alone do not establish exchange redistribution rights.

## Run

Use Python 3.12 with IANA time zones. From the repository root, choose one or more datasets. The scripts only download public files. They use no account, API key or paid market connection. The dependency file includes DuckDB for the Parquet example and an optional faster JSON parser.

```sh
python -m pip install -r research/market_sources/requirements.txt
DATA="$HOME/private-futures"
python -B research/market_sources/prepare.py --data-dir "$DATA" kaggle paired22
python -B research/market_sources/prepare.py --data-dir "$DATA" seconds summer ticks
python -B research/market_sources/prepare.py --data-dir "$DATA" minutes topstep mbo
python -B research/market_sources/prepare.py --data-dir "$DATA" --verify-only kaggle paired22 seconds summer ticks minutes topstep mbo
python -B research/market_sources/compare.py --data-dir "$DATA" --check-kaggle
python -B research/market_sources/test_sources.py
```

A build writes or replaces the selected derived files. Use a dedicated directory. The offline verification command checks the selected outputs against [outputs.json](outputs.json). [sources.json](sources.json) pins the source bytes. A mismatch stops preparation so a publisher update cannot silently replace the sample. A new host may require restoring previously authorized files in their recorded paths if a source disappears.

Minute CSVs have `time,open,high,low,close,volume,symbol`. Time is Unix seconds at the **start** of the UTC minute. The 18:00 New York open belongs to the following session date. Cash-session counts use weekdays from 09:30 inclusive to 16:00 exclusive, local time. A full date has 390 observed minutes. A zero internal gap count only covers intervals between observed minutes. It cannot detect entire missing days or all partial sessions. No empty minutes are filled. Per-source JSON includes the coverage checks and contract changes where known.

## Reserve and overlap

- Keep the historical reserve separate. The Kaggle split is by Globex session date before September 16, 2024. The last reserve session is September 13. Development begins September 15 at 22:00 UTC for the September 16 session. The split supports a backward check only. Inspect the current research ledger before using reserved data. Generating or hashing a file does not run any strategy.
- The 2022 pair includes dates overlapping the Kaggle reserve. Its separate exploratory window through November 15, 2022 has 220 complete shared cash sessions and ends before the first Kaggle MNQ minute. Keep later dates excluded from discovery. Follow the study's stricter cutoff if one applies.
- The 2026 files have overlapping dates, contracts and upstream providers. Treat them as development and execution checks unless a particular study has explicitly reserved a date range. A new file alone provides no independent forward validation. Never combine overlapping replays as separate observations.

## Sources and observed coverage

Dates refer to New York session labels unless the table gives a UTC timestamp. Counts cover the observed files, including holiday and partial sessions.

| Build name and output folder | Source and range | Complete 390-minute dates |
|---|---|---|
| `kaggle` → `sealed/` | NQ Dec 27, 2022 and MNQ Nov 17, 2022 through Sep 13, 2024 | NQ 423, MNQ 453 |
| `kaggle` → `development/` | Sep 16, 2024 through Dec 11, 2025 RTH for NQ and Nov 12 for MNQ, plus partial evening data | NQ 306, MNQ 289 |
| `paired22` → `paired22/` | ES and NQ Jan 3–Dec 30, 2022 | 250 shared |
| `seconds` → `replay26/seconds/` | Jan 2, 2026 through Aug 11 at 23:59 UTC, 15-second bars aggregated to minutes | NQ 152, ES 152 |
| `minutes` → `replay26/minutes/` | Jan 2–Sep 11, 2026, mixed continuous minute history | NQ 170, ES 171 |
| `summer` → `replay26/summer/` | NQU6 trade prints Jul 1–Aug 21, 2026 | NQ 37 |
| `ticks` → `replay26/ticks/` | NinjaTrader last trades Sep 7–Dec 21, 2026 | NQ 60, ES 59 |
| `topstep` → `replay26/topstep/` | Jan 20–Apr 15, 2026, partial on both ends | NQ 59, ES 59, MNQ 60 |
| `mbo` → `mbo_0824/` | NQU6 Aug 24, 2026, one order-level sample | NQ 1 |

### Multi-year minutes

[TGT Analytics – Fernando](https://www.kaggle.com/datasets/tgtanalytics/nq-futures-1min-bar-2022-2025) labels the NQ file CC0. Its Eastern timestamps run from 18:01 through 17:00. Subtracting one minute aligns closes with MNQ after removing the median price difference on each date. Across 114,850 matched development cash minutes the median absolute residual was 0.25 points, rising to 4.50 for either one-minute misalignment. Adjustments vary by roll. Avoid absolute price levels, percentage-based conclusions and P&L across contract changes. The source stops at 1,048,575 records. It has 25 internal missing cash minutes in the reserve and five in development.

[Branden Morris](https://www.kaggle.com/datasets/brandenmorris/mnq-1m-q4-2022-q4-2025-ts-ohlcv-sym) labels the MNQ file [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We filtered the original UTC file to quarterly outrights, discarded spreads and created an unadjusted series. Each session selects the contract with highest summed volume in the preceding observed session. The earliest input session serves only as a seed. No same-session volume fallback is allowed. Both output parts have zero internal missing cash minutes.

The [2022 pair](https://github.com/yakki-minati/US.Index.Futures.Data/tree/180fb127d0249827d415a3f5d298006a08ff7a31) uses MetaTrader-style quarterly files, positive VOL and the same previous-session rule separately for ES and NQ. The vendor is unspecified. UTC bar starts are inferred from the maintenance break and checked against same-quarter MNQ on overlapping dates. The contracts differ in expiry on March 14. The full year has 353,989 shared minutes. Preserve separate price series, join by time and review rolls before scoring. No explicit data license was found.

### Replay and trade sequences

The [replay archive](https://github.com/chi2tseng/nq-replay-trainer/tree/0bf6eb840f18aa467102b517a0945000b9b0ff1f) provides several related histories without an explicit data redistribution license. Its source scripts describe Databento volume-ranked continuous instruments, 15-second aggregates from one-second bars, and Yahoo updates to the minute files. Exact roll and source transitions are unverified. The mixed minute data exclude non-minute timestamps, missing OHLCV and nonpositive volumes. The 15-second build retains observed minutes with fewer than four sub-bars, which may indicate inactivity or a gap. The manifests count these minutes. No synthetic trades are inserted.

The two trade builds preserve gzip files under `recent_raw/data/tick/`. Their manifests list each member and contract. Read them in the original array order. For each index `i`, `t0 + dt[i]` is the UTC Unix timestamp in milliseconds, `p[i]` is the trade price and `s[i]` is its size. Preserve order for equal timestamps. A print supplies neither queue position nor a guaranteed fill. Treat bid/ask offsets and event flags as vendor-specific fields.

- Summer files use `NQ_YYYY-MM-DD.json.gz`. The pinned index has 38 days with 14,443,061 NQU6 prints. Stop at August 21. The 11,520 shared cash-session minutes with the 15-second source have identical OHLC. Both histories may share upstream data.
- Autumn files use `NQ_YYYY-MM-DD.nt.json.gz` and `ES_YYYY-MM-DD.nt.json.gz`. There are 41,864,851 NQ prints and 84,742,677 ES prints. Source contracts change September 14 and December 14. Both lack November 10–18 and November 26. ES also lacks December 11. October and November have intermittent interruptions. NQ has 102 and ES 88 missing minutes inside observed cash sessions. Split around gaps. Do not count the omitted weeks as observed.
- The [ticksstart](https://www.kaggle.com/datasets/fqdavv36xw6738/cme-nq-futures-order-book-mbo-1-day) August 24 sample allows research and learning and prohibits re-upload or resale. The MBO build selects only NQU6 action T, yielding 368,559 trades. `nq_trades.csv` uses exchange nanoseconds in `ts_event` and the source row ordinal to break ties. Counting resting fills separately would double-count trades.
- The [TopstepX export](https://github.com/axb0306/cme-futures-ohlc/tree/60abd3fb6369c6ce0b6a4a65b0f2562fc96b1264) lists UTC and ProjectX provenance. Its continuous roll convention and underlying reuse rights are unverified. The build excludes one NQ and two MNQ bars stamped during the 17:00–18:00 New York maintenance hour.

The [Thinkorswim snapshots](https://www.kaggle.com/datasets/brtnsmth/intraday-market-data) are excluded. On August 24, sampled NQ ranges fell short of the trade-derived range in 98.46% of 390 cash-session minutes, by a median 2.25 points across all 390. No sampled bar captured both extrema.
