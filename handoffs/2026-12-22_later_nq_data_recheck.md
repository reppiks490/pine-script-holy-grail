# Later NQ/MNQ data recheck

**Result:** No source-verifiable, untouched NQ/MNQ 1-minute, seconds, or tick holdout after 2026-10-23 was found. One later 5-minute Yahoo NQ=F tape is present locally, but prior research already scored configurations on it. It can support coarse 5-minute or higher-timeframe robustness checks; it cannot establish 1-minute fill sequencing or serve as a new blind holdout.

## Verified available tapes

| Path | Rows / interval / cadence | SHA-256 | Source/commit and status |
| --- | --- | --- | --- |
| `/workspace/nq_yahoo_5m_recent.csv` | 13,528 rows; 2026-10-12 04:00Z–2026-12-22 00:51:40Z; median 300s | `0f74cdb978199ad4a518a563de6af6a081c938169e850a080beb98743767c483` | Workspace file outside Git; source described as Yahoo Finance `NQ=F`; roll construction not independently established. Already used by `research/pulse_finalists_yahoo_recent_replay.py` (Pine repo commit `ea2e7eded818c5ecbff81c443cd410d9195c4cf7`), with the result recorded in `research/pulse_finalists_yahoo_recent_2026-12-22_summary.json`. Not blind now. |
| `/workspace/nq_yahoo_NQF_1m_2026-12-22_refresh.csv` | 8,355 rows; 2026-12-14 05:00Z–2026-12-22 07:39Z; median 60s | `d5eb4179ef02a0c9748efb080b42d3d3fbec17538cd15f63f89159d09f4afc45` | Workspace Yahoo `NQ=F` file, not a Git blob. It adds Dec 22 premarket only; the completed RTH sessions are Dec 14–18 and Dec 21. It is already used by multiple Pine replay/sensitivity artifacts at repo HEAD `786c8d97612cd7e9ced03aba7ae46bdb7e25b178`. |
| `/workspace/nq_yahoo_NQF_1m_2026-12-14_to_latest.csv` | 8,298 rows; 2026-12-14 05:00Z–2026-12-22 06:42Z; median 60s | `0dfa8911343390c89ea82b1e904981b4f5118519ac6a9b878bfe61a7c30d9ed0` | Older snapshot of the same recent interval; already used in Pine research. |
| `/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv` and `/workspace/mnq_5m_through_oct23.csv` | 140,609 rows each; 2024-09-20 04:05Z–2026-09-18 21:00Z; median 300s | `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486` | Both byte-identical to `reppiks490/Icarus-engine:data/mnq_5m_full.csv` at commit `83808a80d83de484ba08be4ac3de8c64cf1933ca` (Git blob `76a4a3fe8c3085809855a725af587592480c42de`). The `through_oct23` filename is stale. |
| `/workspace/user_nq_tick_exports/NQ_1s.csv` | 51,828 rows; 2026-09-20 22:00Z–2026-09-21 20:59:58Z | `e6324fff59bf31916a7620e0de2711da815585d6cfa36e7e176dff8a8e074aca` | User export; one session with gaps; seconds OHLC, not continuous transactions. Earlier than Oct 23. |
| `/workspace/user_nq_tick_exports/NQ_1000tick.csv` | 26,113 rows; 2026-06-14 22:00:00.131Z–2026-09-22 06:01:50.389Z | `f2c2452d8d45768bb5b32ef752b8706415b9f5ba7cac7cabe4099ca4fddcda3d` | User 1000-tick bars; earlier than Oct 23. |
| `/workspace/user_nq_tick_exports/NQ_100tick.csv` | 40,003 rows; 2026-09-03 14:31:35.523Z–2026-09-22 06:05:57.166Z | `ec0cc7561c5d64522927565e631cb84e3b2e1f6aac08e72d619a8c0291597b12` | User 100-tick bars; earlier than Oct 23. |
| `/workspace/user_nq_tick_exports/NQ_1tick.csv` | 672 rows; 2026-09-22 05:48:54.157Z–05:54:06.427Z | `4e667289eabaf0eaa98a777c52a591d34da38cedf3ed795e2e91f31619ef81a5` | Close-only, about five minutes; earlier than Oct 23. |

The raw Yahoo files are workspace inputs, not Git blobs. Their exact file hashes are the reproducibility identifiers. The Pine repo stores research that references them, not the raw files.

## Why the Oct 23 manifest is not replayable evidence

On current `reppiks490/Icarus-engine` main at `6bb8795eeb7c20b636c39b6dd76c926edc122aa9`, `automation_intelligence/cl_lab/feeds_manifest.json` reports both `databento_nq_5m` and `databento_mnq_5m` as 151,909 5-minute rows from 2024-09-01 22:00Z through 2026-10-23 20:55Z. But the manifest itself shows `selected_roots: []` (line 4); both entries have `error: root not in CL_DATABENTO_ROOTS`, `selected: false`, `source: null`, and `status: cached` (MNQ lines 543–564; NQ lines 612–634). It lists hashes `fa735da713c744da537bda581792924a1ddf9be10471d3c79262ef67fab03eff` (MNQ) and `80c147c31d64350ef233fa8d0c0d19839b037876cc40cfba0561711af66c26f9` (NQ).

I hashed every accessible workspace CSV/Parquet file outside `.git`, `.cl_cache`, `.databento_depth_cache`, and the opaque `data/depth_vault` path: 68 files scanned, no match for either manifest hash. The visible engine Git `data/` tree contains the committed MNQ 5/10/20/30-minute files and `data/depth_vault`, but no raw NQ or MNQ 5-minute file matching the Oct 23 claims. The only matching MNQ history is the 140,609-row tape above, ending Sep 18. `cached` without a readable source path or matching payload is metadata, not a replayable dataset.

The `data/depth_vault` directory was not opened or decoded. It is opaque and cannot be used to verify the 5-minute OHLC claim. No provider call or workflow was started.

## GitHub-native source checks

- `reppiks490/Icarus-engine` current main tree at `6bb8795e...`: committed `data/mnq_5m_full.csv` remains the Sep 18 tape; the public feed manifest supplies no NQ/MNQ payload path. The older `automation_intelligence/private_history_catalog/nq_replay_timeframe_readiness_20261001.json` reports 56 NQ archive members scanned with no true 5m/15m history; its misleading `NQ1!, 5.csv` label has 1,200-second modal spacing (20-minute bars).
- `reppiks490/multi-level-csv` current main at `a441ec1fab7f50ce9ea5e8a0f58818a855fc102a` exposes the owner’s ZIP archives, not a later standalone NQ feed. The existing audited archive inventory places the NQ 1m/seconds/tick samples no later than Sep 22 and finds no true NQ 5-minute series in those chart exports. `reppiks490/csv-data-multi-chart-type` exposes the index ZIP, not newer price bars.
- `reppiks490/icarus-csv-evidence-lab` current main at `b96ddb22708c7819867db682deb87dd7a8d749b8` has collector/liveness manifests, not raw NQ/MNQ bars. Its Nov 23 receipt `automation_intelligence/restored_five_native/receipts/advanced_csv/20261123T081500Z.json` says `FALLBACK_LIVENESS_ONLY` and `substantive_work_claimed: false`.
- GitHub Actions artifact metadata was read only. No NQ/MNQ/Databento-named raw-data artifact was found; artifact listings do not provide a source-verifiable 1m/5m tape.

## What can still be used

The local Yahoo NQ=F 5-minute file is useful for regime/HTF sensitivity and coarse 5-minute replay with explicit source-feed caveats. It is already consumed by prior research and cannot be labeled untouched. The current local 1-minute Yahoo file also is already used. For an actually untouched later-period NQ execution holdout, an accessible raw NQ/MNQ 1-minute (or finer) file with a provenance and matching hash is still missing.

**Safety/change note:** This was read-only except for this handoff. The Pine repository was not modified.
