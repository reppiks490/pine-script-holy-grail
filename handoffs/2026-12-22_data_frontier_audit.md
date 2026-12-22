# Data frontier audit: holdout dates, cross-asset bars, and volume fragments

Audit date: 2026-12-22. This is a read-only archive/workspace inventory, not a strategy replay. ZIP members were read in memory; no archive payloads were extracted or changed.

## Finding

The accessible user data does **not** contain a verified later, high-resolution NQ/MNQ execution holdout after the Icarus project’s FORWARD start (2026-10-05). The multiweek NQ/ES/YM 1-minute exports end in September 2026, and the available 1s/5s/10s/30s Volume exports are sparse fragments around the Sunday reopen and premarket of 2026-09-20/21. The later NQ=F data are separate Yahoo Finance snapshots: 1m bars cover Dec 14–22, with only Dec 14–18 and Dec 21 complete RTH sessions; 5m bars extend Oct 12–Dec 22 but cannot resolve 1m stop/target order.

The archives do contain volume-bearing NQ seconds and minutes that were easy to miss because most canonical chart exports omit `Volume`. They still do not supply signed aggressor side, quotes, queue position, or a continuous 1s feed. Their timestamps and gaps make them unsuitable as an independent full-session tick/flow holdout.

## Core bars and date overlap

Full row counts, hashes, source labels, and archive provenance for the core files are already recorded in [accessible NQ/MNQ/ES inventory](2026-12-22_accessible_nq_es_data_inventory.md) and [cross-asset data inventory](2026-12-22_cross_asset_data_inventory.md). The relevant boundary facts are:

| Input | Available range | Relationship to tested data | Validation use |
| --- | --- | --- | --- |
| User NQ1!/ES1!/YM1! 1m chart exports | 2026-08-30 to 2026-09-22 UTC | Same 16 RTH sessions, Aug 31–Sep 21 ET, already used in screening; duplicate/variant exports overlap | Development/cross-asset transfer only; not Icarus forward period |
| NQ 30s / 10s / 1s OHLC exports | 2026-09-09 to Sep 21; Sep 16 to Sep 21; Sep 20 to Sep 21 UTC | Nested subsets of the NQ 1m calendar window; 1s has one RTH session and material gaps | Execution-order sensitivity, not independent directional validation |
| NQ/ES/YM event-count bars | June–September 2026 for some 1000T feeds; shorter for 100T/1T | Same pre-FORWARD period; not uniform time bars, and 1T files are close-only | Timing/microstructure sensitivity only |
| MNQ-labelled 5m OHLCV | 2024-09-20 to 2026-09-18 UTC | Historical research tape; ends before FORWARD | Long historical proxy tests; not current NQ execution data |
| Yahoo NQ=F 1m snapshots | 2026-12-14 to Dec 22 UTC | Dec 14–18 and Dec 21 RTH were already replayed; Dec 22 snapshot is partial-session | Recent same-feed descriptive replay; not a clean later holdout |
| Yahoo NQ=F 5m OHLCV | 2026-10-12 to Dec 22 UTC | Post-MNQ date coverage, but no 1m intrabar sequencing | Coarse-bar / higher-timeframe stress only |
| Databento manifest entries | Manifest claims through 2026-10-23 | `selected_roots=[]`, `source=null`; the claimed raw payloads are absent locally | Not replayable evidence until files and provenance are found |

All user chart archives and candle archives remain within the repo’s TUNE/HOLD windows; they are not a new forward set under the cited Icarus split. The archive aliases are exact duplicates, not additional observations: `chart_types.zip`, `multi-level-csv-chart-types.zip`, and `user_multi_chart_exports.zip` have SHA-256 `f003a8f6b045adecc1c89e44ce02b2154a98734f1b34d56f1e34a44c014a1444`; `full_candles.zip`, `full_csv_candles_only.zip`, and `multi-level-csv-full-candles.zip` have SHA-256 `dbdbfe9553fddc37c1bde95adf9458c5e192b411ff962b5df4b3074a0a81fd24`.

## Newly enumerated NQ Volume fragments

The following members are in `/workspace/full_candles.zip`, SHA-256 `dbdbfe9553fddc37c1bde95adf9458c5e192b411ff962b5df4b3074a0a81fd24`. They have OHLC plus a `Volume` column. The 1m members repeatedly cover selected portions of Sep 16–21 ET, with a weekend gap between Friday and Sunday. The seconds variants are repeated, sparse samples in the same Sunday-night / premarket interval, ending at or before 00:57 ET Monday.

| Archive member | Rows | UTC first → last | SHA-256 | Note |
| --- | ---: | --- | --- | --- |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1.csv` | 383 | Sep 18 20:50 → Sep 21 04:12 | `f1571ae435b3c07225b9839ecf32cba22004a77b7841c00f98cb0de545596ae8` | 1m; sparse across weekend; 10 Fri, 360 Sun, 13 Mon rows |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1 2.csv` | 1,159 | Sep 18 08:08 → Sep 21 04:26 | `dcfed59ea5721f07461add8e8003db39bb988aa5f3243d2beccbffe93512eaf7` | 1m; 772 Fri, 360 Sun, 27 Mon rows |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1 3.csv` | 1,772 | Sep 17 22:00 → Sep 21 04:31 | `55268af69bf5d6115fa81595db7e7e459ab2e029126f79267cb63f284dfa1aee` | 1m; 360 Thu, 1,020 Fri, 360 Sun, 32 Mon rows |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1 4.csv` | 1,782 | Sep 17 22:00 → Sep 21 04:41 | `3a570fc29a2f7ffb3c11aa9a4fda23e12ce720d2e24a9b6542356d7e52f2a742` | 1m; same broad window with different cutoff / rows |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1 5.csv` | 1,110 | Sep 16 22:25 → Sep 21 04:50 | `8f22e3f06499cfa21937bb0a0a76c8b93511f0423b2362fc9795307451dee99a` | 1m; partial late-week and reopen/premarket coverage |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1S 2.csv` | 907 | Sep 21 03:41:04 → Sep 21 04:24:16 | `48d8fc85a6fceb938e84da59eb66124c15ccc95a2a9e362f8ea463b3aa9e02f4` | 1s label; median timestamp step 2s, max gap 27s; Volume total 2,976 |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1S 3.csv` | 2,183 | Sep 21 02:47:53 → Sep 21 04:28:42 | `2c485df88161d17d5f43e0173ebc90ab5dcef6ab48ce0a5dd66af0d3dcdbba36` | 1s label; median step 2s, max gap 27s; Volume total 6,966 |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1S 4.csv` | 2,184 | Sep 21 02:50:32 → Sep 21 04:35:18 | `b99e198c426bec132de947974d9db9550975d2c06b9a13ab6e5fd7ec05945097` | 1s label; median step 2s, max gap 34s; Volume total 6,941 |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1S 5.csv` | 1,836 | Sep 21 03:04:49 → Sep 21 04:37:09 | `192d427115101c2d87baacef543c106931bc89b1b5570d91e1bc149cfd9db102` | 1s label; median step 2s, max gap 34s; Volume total 5,543 |
| `Full csv candles only/CME_MINI_DL_NQ1!, 1S 6.csv` | 2,204 | Sep 21 02:31:10 → Sep 21 04:07:39 | `95d63cc0ab6db128b8eb55df5a05d08bfaa1e01391ecbadaecfbfdb08ac55d45` | 1s label; median step 2s, max gap 27s; Volume total 7,388 |
| `Full csv candles only/CME_MINI_DL_NQ1!, 5S.csv` | 645 | Sep 21 03:05:35 → Sep 21 04:11:55 | `b582620add23a2927c5aeb97baaf0862f1e5039a70b69a426d8a3b6ed2554821` | 5s label; median step 5s, max gap 25s; Volume total 4,238 |
| `Full csv candles only/CME_MINI_DL_NQ1!, 10S.csv` | 300 | Sep 21 01:04:30 → Sep 21 04:56:10 | `6b591ea9c3f90d3d58cadd51ed2dd914dc911939f0170bbe603d29dcfcda277e` | 10s label; median step 30s, max gap 260s; Volume total 18,015 |
| `Full csv candles only/CME_MINI_DL_NQ1!, 30S 2.csv` | 300 | Sep 21 01:28:00 → Sep 21 04:57:30 | `dcac0c008abd42f85260fe4d2f3750b5c2deea1e13ff957904e522bc8065caae` | 30s label; 30s median/max step; Volume total 9,922 |

The short OHLCV files are not continuous NQ depth or tick records. The 1s/5s/10s/30s labels describe chart intervals; the timestamps have gaps and volume is bar volume without aggressor-side tags. The five 1m OHLCV members are overlapping snapshots, not five independent tapes. None adds complete RTH 1m+Volume coverage.

ES and YM have analogous short `1S`/`30S` Volume fragments, generally on Sep 20–21, and not a synchronized, complete NQ/ES/YM RTH order-flow panel. For full multiweek synchronized OHLC bars, the NQ/ES/YM 1m files share the same 16-session calendar window but omit Volume; synchronized 30s data are not available for all three symbols.

## Other market-data fields and provenance limits

- Canonical chart-type NQ/ES/YM 1m series are OHLC only. Their continuous-futures ticker label does not establish the contract-roll construction or original vendor.
- Tick-profile files (1T/100T/1000T/range) are aggregated bars with OHLC or close only. They do not include a full exchange tick/quote tape or queue state.
- The Yahoo NQ=F files include OHLCV but use a different provider/symbol construction from TradingView NQ1! and are short recent snapshots, not a continuous futures history.
- User-supplied 20m/60m and longer timeframe files add context for multiple assets, not finer-grained execution labels.
- GitHub `feeds_manifest.json` records inaccessible encrypted/manifest-only payloads. A manifest’s dates and hashes do not establish a local source file or usable bar history.
- Weekly CFTC, daily settlement/OI snapshots, macro calendars/manifests, and company fundamentals do not provide intraday NQ signed flow. The archived options/depth data are not available as decoded, source-verified tables in this workspace.

## Implication for research

The data can support more development screens on the user’s NQ 1m, multi-asset 1m/20m, MNQ 5m, and recent Yahoo 5m bars. It can also support a narrow lower-timeframe collision study on the September NQ/ES/YM fragments. Those sources cannot independently establish the requested long-run accuracy, 160–200 trades/year, ratios, or post-HOLD forward performance. The next genuinely stronger validation step needs a source-verified newer intraday bar set, preferably synchronized RTH and overnight multi-asset 1m with volume; an aggressor/order-flow hypothesis additionally needs signed trade data.
