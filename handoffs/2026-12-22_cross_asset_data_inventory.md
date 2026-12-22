# Cross-asset data inventory — 2026-12-22

Read-only inventory of accessible workspace exports, manifests and repository branch tips. No provider requests, credentials, paid endpoints or raw vault payloads were accessed. UTC values below are decoded from epoch timestamps or stated in the source; ET conversions use the applicable U.S. daylight-saving offset. Archive member hashes are hashes of uncompressed CSV members.

## Direct price bars

`/workspace/chart_types.zip` (SHA-256 `f003a8f6b045adecc1c89e44ce02b2154a98734f1b34d56f1e34a44c014a1444`) contains standard OHLC bars labeled as continuous futures (`NQ1!`, `ES1!`, etc.). These canonical 1m members share the late-August/September 2026 window, with small end-time differences. All have `time,open,high,low,close` and no volume field:

| Contract label | Exact archive member | Rows | UTC start → end | Member SHA-256 |
|---|---|---:|---|---|
| NQ1! | `Csv files for different chart types/CME_MINI_DL_NQ1!, 1 3.csv` | 22,068 | 2026-08-30 22:00 → 2026-09-22 01:47 | `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d` |
| ES1! | `Csv files for different chart types/CME_MINI_DL_ES1!, 1 3.csv` | 22,065 | 2026-08-30 22:00 → 2026-09-22 01:48 | `edddf4a53f19f65697b65f084f7035d5e2a169ebc33b93f76433c6fc0f3168e4` |
| YM1! | `Csv files for different chart types/CBOT_MINI_DL_YM1!, 1 3.csv` | 21,203 | 2026-08-30 22:00 → 2026-09-22 01:48 | `45c41ecfa01a244c642561773d8f6adae802e0f0ac9ac8ec1d80e5c98f9bd91e` |
| GC1! | `Csv files for different chart types/COMEX_DL_GC1!, 1 3.csv` | 22,133 | 2026-08-30 22:00 → 2026-09-22 01:48 | `890ae450c579103cb812dc0ea021a96b19c5f08c2dde57f3405076c6226d2a25` |
| SI1! | `Csv files for different chart types/COMEX_DL_SI1!, 1 3.csv` | 21,408 | 2026-08-30 22:00 → 2026-09-22 01:48 | `c3b5c6c142d8bbcffc5b1aeb1e882e6f2720b33e20e09338ffe4df14050693c0` |
| PL1! | `Csv files for different chart types/NYMEX_DL_PL1!, 1 3.csv` | 24,511 | 2026-08-23 22:00 → 2026-09-22 01:48 | `2757d9914e93cfdf5db313e03f0afdaf884da5ba8249d14c86b4d09781bba939` |
| PA1! | `Csv files for different chart types/NYMEX_DL_PA1!, 1 3.csv` | 21,160 | 2026-08-09 22:00 → 2026-09-22 01:49 | `17864c299f97535babc4b15913fca614a06b96814b6737885191fdd3464ff2fe` |
| CME BTC1! | `Csv files for different chart types/CME_DL_BTC1!, 1.csv` | 22,067 | 2026-08-21 21:10 → 2026-09-21 21:35 | `2d68af953cac56905251d6d84abcd8b35fc359322daed2de15decdac25747076` |

These source filenames and real epoch times identify the symbol and bar timestamps, but the CSVs do not independently prove the original vendor or contract-roll construction. The archive also has a scatter of 2–11m, 60m, 120m and 240m bars for some assets; coverage and start dates vary. Several alternate 1m exports overlap the same dates, and they are duplicate/variant downloads, not separate holdouts. The aliases `multi-level-csv-chart-types.zip` and `user_multi_chart_exports.zip` are byte-identical to `chart_types.zip` (same SHA above).

The requested markets **MNQ and RTY have no accessible 1m/seconds CSV members** in the chart archives. MNQ has separate 5m/20m repository files (below). RTY appears only in a one-session aggregate snapshot and in a manifest-only 5m cache index. A two-year array of 20m files also exists at `/workspace/archive_market_data/{NQ,ES,YM,GC,SI,PL,PA,BTC}_20m.csv`; all are standard OHLC. Its manifest `/workspace/archive_market_data/manifest.json` lists 20,180–21,272 bars per asset, approximately 2025-07-31 22:00Z through 2026-09-22 01:20Z (PA starts 2025-06-30; BTC ends 2026-09-21 21:20Z). The individual CSV hashes are recorded in that manifest and confirmed against the files. Example NQ 20m SHA: `3a41602f65f1ddd08a0769d4283996fcae3a28135821078184655080297ed7f0`.

## Seconds and event-count bars

`/workspace/full_candles.zip` (SHA-256 `dbdbfe9553fddc37c1bde95adf9458c5e192b411ff962b5df4b3074a0a81fd24`; `full_csv_candles_only.zip` and `multi-level-csv-full-candles.zip` are identical) adds short, late-September lower-timeframe exports. Key continuous-session 1s OHLC members:

| Symbol | Member | Rows | UTC start → end | SHA-256 |
|---|---|---:|---|---|
| NQ1! | `Full csv candles only/CME_MINI_DL_NQ1!, 1S.csv` | 51,828 | 2026-09-20 22:00:00 → 2026-09-21 20:59:58 | `e6324fff59bf31916a7620e0de2711da815585d6cfa36e7e176dff8a8e074aca` |
| ES1! | `Full csv candles only/CME_MINI_DL_ES1!, 1S 5.csv` | 43,864 | 2026-09-20 22:00:00 → 2026-09-21 20:59:59 | `ebb3d3bc652813eb070070c5104bc7ed3aafa24a664e0b65ce75071d0152933f` |
| YM1! | `Full csv candles only/CBOT_MINI_DL_YM1!, 1S.csv` | 39,292 | 2026-09-17 22:00:01 → 2026-09-21 20:59:59 | `1b8aacbf882bae7be611f2165bdb0f6d2e8f174f71b666de3f3dff298bb3371e` |
| GC1! | `Full csv candles only/COMEX_DL_GC1!, 1S 5.csv` | 29,822 | 2026-09-20 22:00:00 → 2026-09-21 20:59:59 | `6f5e480dbe151e87ef437a691bebea157ef6206f450cdfdf0eda28d90b03da9d` |
| CME BTC1! | `Full csv candles only/CME_DL_BTC1!, 1S.csv` | 11,656 | 2026-09-17 22:09:29 → 2026-09-21 21:35:16 | `ff327fcad8ea2330bc1c7730b0f92cd2438e3a65c2950d2146e111cd31d55820` |
| BTCUSD spot | `Full csv candles only/BITSTAMP_BTCUSD, 1S.csv` | 25,976 | 2026-09-21 00:00:01 → 2026-09-21 22:06:03 | `6ec1cd3a911bc8e62c3695b1e1ab64388aa286fad33b6fc12d2f13d838cf0a91` |

NQ seconds also exist at 10s (24,506 records; Sep 16–21) and 30s (22,063; Sep 9–21), both OHLC-only. SI/PL/PA 1s exports are short fragments, not multi-session histories. Some alternate one-minute fragments include volume, but the main multiweek exports above do not. These are sampled bar files, not a tick-by-tick tape; 1s OHLC bars do not establish every underlying trade or quote.

`/workspace/user_nq_tick_exports/` contains these exact NQ chart-export files:

| File | Rows | UTC start → end | SHA-256 | Meaning/limitation |
|---|---:|---|---|---|
| `NQ_1s.csv` | 51,828 | 2026-09-20 22:00:00 → 2026-09-21 20:59:58 | `e6324fff59bf31916a7620e0de2711da815585d6cfa36e7e176dff8a8e074aca` | 1s OHLC bars, no volume |
| `NQ_10s.csv` | 24,506 | 2026-09-16 22:00:00 → 2026-09-21 20:59:50 | `d94d4050b7a39f688a3689b7877544c84f78d3cc76abd601038754e6acf23d36` | 10s OHLC bars |
| `NQ_30s.csv` | 22,063 | 2026-09-09 22:00:00 → 2026-09-21 20:59:30 | `4c33476b6ce4a18ff992147ae4acbd68109df2b566f60b41a2573073058868e1` | 30s OHLC bars |
| `NQ_100tick.csv` | 40,003 | 2026-09-03 14:31:35.523020 → 2026-09-22 06:05:57.166001 | `ec0cc7561c5d64522927565e631cb84e3b2e1f6aac08e72d619a8c0291597b12` | 100-tick bars |
| `NQ_1000tick.csv` | 26,113 | 2026-06-14 22:00:00.131001 → 2026-09-22 06:01:50.389001 | `f2c2452d8d45768bb5b32ef752b8706415b9f5ba7cac7cabe4099ca4fddcda3d` | 1000-tick bars |
| `NQ_1tick.csv` | 672 | 2026-09-22 05:48:54.157026 → 2026-09-22 05:54:06.427002 | `4e667289eabaf0eaa98a777c52a591d34da38cedf3ed795e2e91f31619ef81a5` | close-only sample spanning about five minutes |

Other event bars reside in `/workspace/tick_profiles.zip` (SHA-256 `082f21886d30c6287f2a3ae5d02c6afbce65d79da5849ffe8600926261f7f5cf`): NQ, ES, YM, GC, SI, PL and PA have some tick/range variants, but not MNQ or RTY; BTC event bars are Coinbase BTCUSD, not CME BTC. These files are aggregated bars with timestamps, not raw transactions, MBO, or a complete quote tape. `/workspace/second60.zip` (SHA `f077c37ccdda2a4cc76a6673ff63baf555151259c0f4c276e9e9f7e8aa8b0ef7`) is stock-only for this inventory.

## MNQ and later NQ data

- `/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv`: 140,609 OHLCV bars, `ts` UTC from 2024-09-20 04:05 through 2026-09-18 21:00; SHA-256 `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486`. Source commit is `83808a80d83de484ba08be4ac3de8c64cf1933ca` in `icarus-engine`, path `data/mnq_5m_full.csv`. `/workspace/mnq_5m_through_oct23.csv` has identical bytes: its name is stale; its last bar is Sep 18. `/workspace/icarus-engine/data/mnq_20m_full.csv` has 35,161 bars over the same range; SHA `97df2ad2cfcc3fb26a1f1956dd8de50bcb3b966416ff09dd0fccda7293a04cfd`. The file/repo does not record the original upstream market-data provider.
- `/workspace/nq_yahoo_NQF_1m_2026-12-22_refresh.csv`: Yahoo Finance `NQ=F`, 8,355 OHLCV rows, 2026-12-14 05:00Z–2026-12-22 07:39Z (Dec 14 00:00 ET–Dec 22 02:39 ET); SHA `d5eb4179ef02a0c9748efb080b42d3d3fbec17538cd15f63f89159d09f4afc45`. Its six completed RTH sessions, Dec 14–18 and Dec 21, are the already-used recent Yahoo sample; Dec 22 is only premarket, not a completed independent session. The earlier 8,298-row file ends 06:42Z and is a stale refresh of the same interval (SHA `0dfa8911343390c89ea82b1e904981b4f5118519ac6a9b878bfe61a7c30d9ed0`).
- `/workspace/nq_yahoo_5m_recent.csv`: 13,528 OHLCV records, 2026-10-12 04:00Z–2026-12-22 00:51:40Z; SHA `0f74cdb978199ad4a518a563de6af6a081c938169e850a080beb98743767c483`. This extends coarse NQ context but cannot validate 1m intrabar fills.

`/workspace/icarus-engine/automation_intelligence/cl_lab/feeds_manifest.json` (SHA `ec2c4c401aa20c018498759ad82744ed1c4ac3da236fa61f333293a468b28ce4`) **claims** cached 5m Databento series through 2026-10-23 20:55Z for NQ/MNQ/ES/MES/YM/MYM/RTY/M2K/GC/MGC/SI/SIL/PL/PA and others (NQ and MNQ each claim 151,909 bars). However the entries have no source path (`source: null`), the manifest has `selected_roots: []`, and the claimed payload files are not present among accessible non-vault files. I did not open the opaque vault. These hashes/ranges are manifest metadata only; do not use them as replay inputs until the actual source files and provenance are available.

## Volume, order flow, and cross-asset context

- `/workspace/Icarus/docs/icarus/research/microstructure_sensor_grid/snapshots/CME_PRIOR_DAY_OI_20260925.csv` (10 contract rows; SHA `eff7d951aa8d04dfc4e48f0db0aa5ef754cf7990f0cc1fd08fbc05f3da7cb6e0`) provides trade-date Sep 25 estimated volume and prior-day OI for NQZ6, MNQZ6, ESZ6, MESZ6, YMZ6, MYMZ6, RTYZ6, M2KZ6, GCZ6 and MGCZ6. CME settlement URLs are included in the rows.
- `CME_SETTLEMENT_20260925.csv` (10 rows; SHA `0baf8cacda2d051aca39a2d7654b3abb9e266882bb23d4d160583061e210ea20`) has official-contract daily OHLC, transactions, volume, dollar volume and settlement for Sep 25. `CME_TARGET_SESSION_20260928.csv` (10 rows; SHA `296078a49849e5df7264470fd0a281e388b62880bcf6424d280295933fe181e6`) has one provisional Sep 28 session aggregate and nanosecond `window_start_ns`, but no minute path, settlement or OI. It includes NQ/MNQ/ES/YM/RTY/GC contracts. These are daily/context snapshots, not intraday replay.
- Binance snapshots in `.../microstructure_sensor_grid/snapshots/` are dated Sep 28 and are short/sampled. `BINANCE_AGGTRADES_1000_SUMMARY_20260928T1820Z.json` (SHA `ff1c5d874815033e47280f9cbf04e7f4969f48706a584e17399ebe0924ae7014`) summarizes 1,000 aggregate trades each for BTCUSDT and ETHUSDT over 87.877s and 93.849s with ID continuity; SOL has only a previous 100-trade tape. `BINANCE_OI_FUNDING_TAPE_20260928T1730Z.json` (SHA `96cbaad68c7931fc3e86e799d1e374c50b79be0e44b7f83f2d54ac20d64be312`) has 12 five-minute OI points and 10 funding records per BTC/ETH/SOL. Binance/Bybit snapshots also include BBO and price-level depth (not MBO), but not a historical futures tape or complete liquidation record. The ETF 1m snapshots are QQQ/SPY-family reference fragments only; their provider-local timestamps have no timezone field.
- Other event/context listings are represented by manifests, not local raw tables. The `feeds_manifest.json` summarizes CFTC reports (188,998 disaggregated rows; 47,993 TFF rows, 1,072 report dates through Dec 16) and CBOE daily volatility/index series. CFTC is weekly positioning, not intraday flow; availability/release time must be lagged past the report date for causal features.

## Macro and fundamentals

- `/workspace/icarus-engine/automation_intelligence/cl_lab/fred_alfred_manifest.json` (SHA `f6b97dbad5499d9d5679d49ab2e51bc0401f8d4e5c3316c3bcda8f182f8828d0`) records 39 FRED/ALFRED series across rates, inflation, growth, labor, liquidity, credit and risk; 10 series are marked point-in-time with vintage counts. Coverage ranges from decades of daily/weekly/monthly observations through Dec 18, 2026 (some monthly indicators end Oct/Nov). The manifest hashes and metadata are visible, but the corresponding raw series payload files were not found as accessible tables.
- `economic_events_manifest.json` (SHA `2aeefd7d27d0cf8ba31364d21f8f8458a758edf44d87901da58b32f922c6bb69`) and `economic_events_upcoming.json` (SHA `ec3e7fcaaab62f27c03c8e5a8ecf6f716f2a5d66a8e4f4482e8e257edc2afe3d`) are generated Dec 21: 249 scheduled current events, 474 schedule versions, 64 upcoming; 241 current entries have known times. This is schedule timing, not actual historical surprises or consensus. BLS is degraded to an official snapshot as of Oct 6; BEA/Census/FOMC schedule sources report OK. `/workspace/Icarus/history/events/macro.example.csv` (SHA `7fe28605648f93065c8089da27960a3e0831ee579dd1baba5dd34e74263edfb3`) is explicitly an example file with four illustrative rows, not a verified release dataset.
- `sec_edgar_manifest.json` (SHA `e8b7db873cc878385751856000759e004b92dbb104eea2ca8c414f6b923d7231`) records 2,410 filings and 16,180 company-fact rows for eight large tech tickers. It states that `acceptanceDateTime` is the availability timestamp. The manifest does not expose a local row-level filing/fact table. Even if made available, fundamentals would be slow-moving, equity-company context rather than direct NQ/MNQ intraday order flow.
- The attached `native-five-50964386936-1.zip` contains macro/flow research receipts, not a new bar feed. Its macro receipt says it measured four dated release headlines and three daily series but has no consensus/surprise; the flow receipt explicitly says no direct NQ/MNQ, metals or historical depth/trade/OI/funding tape was acquired.

## Holdout and replay conclusion

There is enough accessible data to replay and compare bar-based rules on the existing 1m NQ/ES sample (16 observed RTH dates, Aug 31–Sep 21, 2026), test broad same-period cross-asset transfer on 1m and 20m exports, and inspect NQ execution collisions on a single 1s session. MNQ also supports a long 5m/20m historical study. The key limitation is provenance and independent sample depth: the chart archives are short, overlapping export windows; most direct bars lack volume; second bars cover a day or a few sessions; order-flow snapshots are sparse and primarily crypto; and the later NQ Yahoo 1m sample is already used on its six completed sessions.

**No genuinely later untouched completed-session NQ/MNQ 1m-or-finer holdout is available in accessible files.** There is only a partial Dec 22 premarket NQ Yahoo 1m tail after the already-used Dec 14–21 sessions. The apparent Oct 23 Databento 5m continuation is manifest-only here, and MNQ’s locally present 5m bars actually stop Sep 18. So further high-quality direct replay is possible on existing historical bars, but a clean, source-verified later NQ/MNQ high-resolution holdout is not currently available from this workspace alone.
