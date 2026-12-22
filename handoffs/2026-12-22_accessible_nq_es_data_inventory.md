# Accessible NQ / MNQ / ES data inventory

Inventory date: 2026-12-22. Read-only local inspection; CSV and ZIP-member statistics were streamed in memory, with no extraction to disk. No provider request, spend, repository edit, credential access, or archive decryption was performed.

## Finding for validation

There is **no clean, long NQ 1-minute holdout** beyond the 16-session NQ1! sample already used. Four overlapping NQ1! 1m export variants all begin 2026-08-30 18:00 ET and end 2026-09-21 21:31–22:03 ET; these are snapshots/duplicates around the same sessions. The Yahoo NQ=F 1m refresh adds only premarket bars on Dec 22: it still has the same six complete RTH sessions (Dec 14–18 and Dec 21) as the existing 6-session replay.

Useful additional evidence does exist, with limits:

- ES has a separate 1m chart export over the same Aug 30–Sep 21 window. It could be a **cross-asset** validation if ES was not used during tuning; it adds no later dates.
- NQ 1000-tick bars span June 14–Sep 22. They may support a clock-time reconstruction / microstructure sensitivity over earlier dates, but are tick-count bars, not a true tick-and-quote tape or a clean 1m holdout.
- Yahoo NQ=F 5m OHLCV runs Oct 12–Dec 21, after the two-year MNQ 5m tape ends Sep 18. This adds a newer **coarse-bar** period for 5m or HTF-context work, not an exact 1m execution holdout.
- A repository feed manifest claims cached Databento NQ/MNQ/ES/MES 5m data through Oct 23, but the referenced cache files were not found locally. Manifest entries are unselected and report a root-policy error; treat them as unavailable until an exact local path/object is established.

## Direct local files

| Path | Identity / interval | Rows; UTC range (ET range) | SHA-256 | Provenance / use |
| --- | --- | --- | --- | --- |
| `/workspace/user_nq_chart_exports/NQ1!_1_3.csv` | TradingView-style continuous `CME_MINI_DL_NQ1!`, 1m OHLC | 22,068; 2026-08-30 22:00Z–2026-09-22 01:47Z (Aug 30 18:00–Sep 21 21:47 ET) | `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d` | The 16-RTH-session NQ input referenced by the current research handoff. Same bytes as member in `chart_types.zip`. No volume column; contract-roll construction unverified. |
| `/workspace/user_nq_tick_exports/NQ_30s.csv` | NQ1! 30-second OHLC | 22,063; 2026-09-09 22:00Z–2026-09-21 20:59:30Z (Sep 9 18:00–Sep 21 16:59:30 ET) | `4c33476b6ce4a18ff992147ae4acbd68109df2b566f60b41a2573073058868e1` | Sparse time bars; same bytes as `full_candles.zip` `CME_MINI_DL_NQ1!, 30S.csv`. Overlaps 1m sample. |
| `/workspace/user_nq_tick_exports/NQ_10s.csv` | NQ1! 10-second OHLC | 24,506; 2026-09-16 22:00Z–2026-09-21 20:59:50Z (Sep 16 18:00–Sep 21 16:59:50 ET) | `d94d4050b7a39f688a3689b7877544c84f78d3cc76abd601038754e6acf23d36` | Same bytes as `full_candles.zip` `CME_MINI_DL_NQ1!, 10S 2.csv`; overlap only. |
| `/workspace/user_nq_tick_exports/NQ_1s.csv` | NQ1! 1-second OHLC | 51,828; 2026-09-20 22:00Z–2026-09-21 20:59:58Z (Sep 20 18:00–Sep 21 16:59:58 ET) | `e6324fff59bf31916a7620e0de2711da815585d6cfa36e7e176dff8a8e074aca` | Same bytes as `full_candles.zip` `CME_MINI_DL_NQ1!, 1S.csv`; one RTH session, with gaps (about 44–60 observations per minute). OHLC is not a continuous transaction feed. |
| `/workspace/user_nq_tick_exports/NQ_1000tick.csv` | NQ1! 1000-tick bars | 26,113; 2026-06-14 22:00:00.131Z–2026-09-22 06:01:50.389Z (Jun 14 18:00:00.131–Sep 22 02:01:50.389 ET) | `f2c2452d8d45768bb5b32ef752b8706415b9f5ba7cac7cabe4099ca4fddcda3d` | Same bytes as `tick_profiles.zip` NQ `1000T.csv`; longer calendar reach, but not time bars. The ZIP has additional variants through Sep 22 06:27Z. |
| `/workspace/user_nq_tick_exports/NQ_100tick.csv` | NQ1! 100-tick bars | 40,003; 2026-09-03 14:31:35.523Z–2026-09-22 06:05:57.166Z (Sep 3 10:31:35.523–Sep 22 02:05:57.166 ET) | `ec0cc7561c5d64522927565e631cb84e3b2e1f6aac08e72d619a8c0291597b12` | Same bytes as `tick_profiles.zip` NQ `100T.csv`; tick-count bars, mostly overlapping dates. |
| `/workspace/user_nq_tick_exports/NQ_1tick.csv` | NQ1! 1-tick chart, close-only | 672; 2026-09-22 05:48:54.157Z–05:54:06.427Z (Sep 22 01:48:54.157–01:54:06.427 ET) | `4e667289eabaf0eaa98a777c52a591d34da38cedf3ed795e2e91f31619ef81a5` | Same bytes as `tick_profiles.zip` NQ `1T.csv`; only about 5m, one close per row, no depth/queue data. |
| `/workspace/nq_yahoo_NQF_1m_2026-12-22_refresh.csv` | Yahoo Finance `NQ=F`, 1m OHLCV | 8,355; 2026-12-14 05:00Z–2026-12-22 07:39Z (Dec 14 00:00 ET–Dec 22 02:39 ET) | `d5eb4179ef02a0c9748efb080b42d3d3fbec17538cd15f63f89159d09f4afc45` | Six complete RTH sessions plus Dec 22 premarket only; the refresh added 57 premarket bars and no RTH validation date. Roll construction unverified. |
| `/workspace/nq_yahoo_5m_recent.csv` | Yahoo Finance `NQ=F`, 5m OHLCV (median interval 300s) | 13,528; 2026-10-12 04:00Z–2026-12-22 00:51:40Z (Oct 12 00:00 ET–Dec 21 19:51:40 ET) | `0f74cdb978199ad4a518a563de6af6a081c938169e850a080beb98743767c483` | Recent post-MNQ-period coarse-bar sample. Use for 5m/HTF analysis; not exact 1m fills. |
| `/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv` | MNQ 5m OHLCV | 140,609; 2024-09-20 04:05Z–2026-09-18 21:00Z (Sep 20 00:05 ET–Sep 18 17:00 ET) | `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486` | Exact duplicate of `/workspace/mnq_5m_through_oct23.csv` and of the local Git object at `icarus-engine` HEAD `data/mnq_5m_full.csv`. The “through oct23” filename is stale; actual last bar is Sep 18. |
| `/workspace/archive_market_data/NQ_20m.csv` | NQ1! 20m OHLC | 20,194; 2025-07-31 22:00Z–2026-09-22 01:20Z (Jul 31 18:00 ET–Sep 21 21:20 ET) | `3a41602f65f1ddd08a0769d4283996fcae3a28135821078184655080297ed7f0` | Same bytes as `user_nq_chart_exports/NQ1!_20.csv`; context only, not additional 1m outcomes. |
| `/workspace/archive_market_data/ES_20m.csv` | ES1! 20m OHLC | 20,194; 2025-07-31 22:00Z–2026-09-22 01:20Z (Jul 31 18:00 ET–Sep 21 21:20 ET) | `52bb84fec6e0946a53d259a493fbdf97b72aeacf9db1fa06e3794b44b351bfa7` | Manifest says source is TradingView-style `CME_MINI_DL_ES1!, 20.csv`; cross-asset HTF context, no 1m execution path. |

`/workspace/icarus-engine/data/mnq_20m_full.csv` is another MNQ context tape: 35,161 rows, median interval 20m, 2024-09-20 04:20Z–2026-09-18 21:00Z (Sep 20 00:20 ET–Sep 18 17:00 ET), SHA-256 `97df2ad2cfcc3fb26a1f1956dd8de50bcb3b966416ff09dd0fccda7293a04cfd`.

## ES cross-asset additions inside ZIPs

`/workspace/chart_types.zip` member `Csv files for different chart types/CME_MINI_DL_ES1!, 1.csv` is ES1! 1m OHLC, 22,049 rows, 2026-08-30 22:00Z–2026-09-22 01:32Z (Aug 30 18:00–Sep 21 21:32 ET), SHA-256 `b66c5e93c463ed569b27d72a04f2abfe65be54380a5808c6b151ec52192dd24e`. This is an ES-only temporal copy of the NQ date window and can provide cross-asset validation if held out from all tuning.

`/workspace/full_candles.zip` also has ES1! 1-second (43,864 bars; Sep 20 22:00Z–Sep 21 20:59:59Z; SHA-256 `ebb3d3bc652813eb070070c5104bc7ed3aafa24a664e0b65ce75071d0152933f`), 10-second (24,163 bars; Sep 16 22:00Z–Sep 21 20:59:50Z; `391e19b5d6b49ea58ad3666bbda86797b2bb88202e35d10402946000c84cafef`), and 30-second (22,047 bars; Sep 9 22:00Z–Sep 21 20:59:30Z; `4db5ecbfb7ccaf66f2576205adf10b4e65b3af74f1b15a076bcbe60703b1739a`) OHLC. `tick_profiles.zip` has ES 100T (40,003 rows, Sep 4–Sep 22; `7d234b23c34872cacbf5520a3fbe79a01853235a418dd444e06e28554c44cf81`) and 1000T (29,630 rows, Jun 14–Sep 22; `5a1c03c16b1b0a06044f8c05c1f2de187db97163a6e7ec0d9764d35e35d0d7ad`). These add cross-asset detail but remain the same short calendar window / tick-count limitation.

## Repository manifests and archive duplication

- `/workspace/replay_dataset_manifest.json` identifies the MNQ source as `reppiks490/Icarus-engine`, commit `83808a80d83de484ba08be4ac3de8c64cf1933ca`, path `data/mnq_5m_full.csv`, 140,609 bars, Sep 20 2024–Sep 18 2026, SHA-256 matching the local file above. `icarus-engine` HEAD contains that 9,266,088-byte Git blob; the working-tree path is absent, but the duplicate workspace CSV is available.
- `/workspace/icarus-engine/automation_intelligence/cl_lab/feeds_manifest.json` was generated 2026-12-21 21:50:51Z. Its `databento_nq_5m`, `databento_mnq_5m`, `databento_es_5m`, and `databento_mes_5m` entries each claim 151,909 rows, 2024-09-01 22:00Z–2026-10-23 20:55Z, but have `source: null`, `selected: false`, `status: cached`, and error `root not in CL_DATABENTO_ROOTS`; `selected_roots` is empty. Listed SHA-256 values are NQ `80c147c31d64350ef233fa8d0c0d19839b037876cc40cfba0561711af66c26f9`, MNQ `fa735da713c744da537bda581792924a1ddf9be10471d3c79262ef67fab03eff`, ES `07b1c0023ebc131fb54edf292fbd306e6cc8aa9f1299dabf3ab4a83c712a8e00`, MES `22ad0cb454901879d6e0ca0ade3b668103c548ad97fe8ae9fbe41ce7e153a0b2`. No local CSV/Parquet with those hashes or those 151,909-row contents was found. Do not treat these manifest claims as replayable evidence yet; no Databento request was made.
- Three chart-type ZIP names are byte-identical: `chart_types.zip`, `multi-level-csv-chart-types.zip`, `user_multi_chart_exports.zip` (SHA-256 `f003a8f6b045adecc1c89e44ce02b2154a98734f1b34d56f1e34a44c014a1444`). Three full-candles ZIP names are byte-identical: `full_candles.zip`, `full_csv_candles_only.zip`, `multi-level-csv-full-candles.zip` (SHA-256 `dbdbfe9553fddc37c1bde95adf9458c5e192b411ff962b5df4b3074a0a81fd24`). `csv_indexes.zip` and `csv-data-multi-chart-type-indexes.zip` are identical and contain no NQ/ES price CSVs. `second60.zip` has no NQ/ES futures members. Do not count alias ZIPs as additional tapes.
- The Icarus Git tree also has a `data/depth_vault/manifest.json` and hash-named opaque `.bin` objects, but those objects were not inspected or decoded; this inventory cannot establish any NQ/MNQ/ES date coverage from that vault.

## Practical next use

1. If the candidate needs a cross-asset challenge, hold ES1! 1m out of all tuning and replay it with ES-specific tick value/fees/slippage.
2. For NQ timing/overnight studies, tick-count data can support sensitivity work on June–September dates, with conservative resampling and no claims of exact queue/fill order.
3. For a newer temporal check, use the Yahoo 5m file only for coarse-bar/HTF evaluation; it cannot establish 1m stop/target sequencing.
4. Before claiming the Databento extension to Oct 23, locate and hash the actual files. The current manifest alone does not make those bars accessible.
