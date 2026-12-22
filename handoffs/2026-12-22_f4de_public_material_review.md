# F4DE / Ka1zen public material review — 2026-12-22

## Scope and source

The user supplied [ka1zen.site](https://ka1zen.site/) as F4DE's official website and asked that its material inform this strategy research. The public home page and [/trades](https://ka1zen.site/trades) page were fetched on 2026-12-22 UTC. Saved page copies and linked screenshot samples are in the temporary workspace at `/workspace/work/handoffs/f4de-public-site/`; no TradingView or member account was accessed.

The site's YouTube link resolves to the public channel [`@drf4de`](https://www.youtube.com/@drf4de), channel ID `UCWhITi9HKvAaDnHOnvKR1Hw`. The channel's public Videos page and `/trades` page show the same 12 uploads, totaling 101 minutes and 1 second. Shorts, Streams, and Playlists pages exposed no distinct additional video IDs in the captured text.

To get public metadata past the workspace's direct YouTube proxy 403, the channel page was fetched through Jina Reader. That exposed titles, durations, and channel/video IDs only. Individual watch pages still showed YouTube's sign-in anti-bot prompt and `Transcript NaN / NaN` (or a transcript section with no timed text). A follow-up caption-track check queried YouTube's `timedtext?type=list` endpoint for all 12 IDs; all returned an empty track list through at least one of the `www.youtube.com`, `m.youtube.com`, or `www.youtube-nocookie.com` routes. Several `www.youtube.com` requests were rate-limited with HTTP 429; the mobile or no-cookie route returned empty for those IDs. The public transcript-reader Firestore path also had zero caption documents for each ID. Direct workspace playback is blocked by the YouTube proxy with 403; a `yt-dlp` metadata attempt failed at the same proxy. The previous embed attempt returned `EMBEDDER_IDENTITY_DENIED` / unavailable (152-18). Therefore no audio/video stream or caption text was obtained, and the videos have **not** been watched. The obstacle is media access, not just audio perception; changing the model alone will not bypass the blocked stream. Do not attribute a video-only rule to F4DE without a playable source or transcript.

| Date on channel/site | Public video title | Duration | Video ID |
|---|---|---:|---|
| Dec 17 | LOD called to the exact minute | 7:35 | `BiDP_2rEMvQ` |
| Dec 15 | 60RR HOD TimeXprice | 2:27 | `StzJQryLbLI` |
| Dec 12 | 8 Figure trader predicts 1000 points | 6:18 | `eBws5InIbzQ` |
| Dec 11 | F4ding togis FOMC fullport | 14:08 | `C1U6AxvTSQQ` |
| Dec 10 | 500 points, exact minute called. | 3:40 | `O5pDiXzxTxI` |
| Dec 7 | 8 Figure trader passes his communities evals | 4:56 | `wsDxeZOCe4k` |
| Dec 3 | Trader calls 400+ points | 8:57 | `yEqvuU-kGsQ` |
| Dec 1 | 8 figure trader predicts HOD and LOD | 19:36 | `gKxM2xCO8a0` |
| Nov 28 | 6 figure trade with bart simpson pattern | 3:51 | `bBGrmscq1Nc` |
| Nov 26 | 8 Figure trader predicts the entire day by time and price live. | 11:21 | `uBtt4F9S-NU` |
| Nov 21 | How a 8 figure trader handles entering 20 contracts | 5:46 | `WoDoBo5xmfU` |
| Nov 12 | How i made 250.000 in one trade | 12:26 | `FMbzR_A57d0` |

## What the site publishes

- The home page displays **85% accuracy over 20 trading days**, **$12,888** under “Verified profits,” and **$150K+** total P&L. It also promotes “3x ROI in under 30 days.” The site itself says past results do not guarantee future results and individual results vary. These are publisher claims; the source ledger, denominator, account statements, and independent audit are not provided in the fetched pages.
- The home page's structured “days” list contains 16 records with 13 marked accurate and 3 marked inaccurate by the publisher. One record covers the whole week of Nov 9–13, so 13/16 is not a comparable per-trading-day accuracy estimate and does not validate the 85% marketing statistic. The misses include Dec 15 (“Bad day”), Dec 7 (“Longs played out overnight”), and Dec 17 (low probability / de-risked).
- `/trades` contains an empty structured `trades` array and a video list, not an entry/exit ledger. Video titles and selected dates are not enough to reconstruct fills, risk, or a win-rate denominator.

## Concrete public-method clues

These are high-level statements visible in screenshots on the public site, not a complete rulebook:

- **Nov 9–13 forecast:** F4DE writes “value time>price calls,” says marked price zones and singular levels matter, and describes stops changing with price action and partial exits based on time. The forecast includes base and bullish scenarios rather than one unconditional direction.
- **Nov 18 post:** F4DE claims to call intraday direction and time together, then map price levels to time.
- **Nov 25 post:** F4DE claims an exact high and low by time and price, and says limited pullback kept contract size small.
- **Nov 26 post:** a public forecast says bearish around 9:30, then a likely reversal and consolidation; the same post discusses low-liquidity holiday trading.
- **Nov 27 post:** F4DE explicitly says time-based stops are superior to price-based stops.
- **Dec 15 and Dec 17 posts:** the author publicly labels calls inaccurate, which is useful evidence against treating the public examples as a perfect-win track record.
- **Dec 17 screenshot:** an earlier note mentions a “10-9-9 sequenced low” and an undefined “OVM” statistic. Their definitions are not supplied; these terms cannot be implemented without guessing.

Image evidence hashes (public site paths):

| Path | SHA-256 |
|---|---|
| `/results/2026-11-18.png` | `c7531ec4077431e7b8a72aabc073d4e40762b454476b4c9d65a91c5195a033ce` |
| `/results/2026-11-25-a.png` | `c8d59d84fb8490b00804a59f279a6fb8ddeca991fe35a38fee7882d209fb1298` |
| `/results/2026-11-25-b.png` | `e21b3a55906c883a076f769fdab88d66ba0a41950e12bd662ec0c871a6e5fec8` |
| `/results/2026-11-26.png` | `5db0b8390ca3cb25f9512fcea464721a8a8bd5c6940045e7d4a9a600b7030a56` |
| `/results/2026-11-27.png` | `48c403fcc993d0f432a784aa14466cd6e4478bc69de2f7b7773f83f8c654e932` |
| `/api/img/18` | `53578e48cbebe0a9e9091ff422bd2f222f2246ceb600d7ec7b26ed589cd30b3c` |

## How this can inform the Pine research

The material supports testable hypotheses, not a faithful F4DE port:

1. **Time × price confluence:** test whether a predeclared time window adds value when a confirmed regular-OHLC signal reaches a key level mapped only from already completed bars. Compare each condition with the frozen baseline and keep level-distance and time-window rules fixed before replay.
2. **Time-managed exits:** hold the entry logic fixed and compare a predeclared maximum-hold/time exit with the current price bracket. Report the full trade ledger, expectancy, PF, drawdown, and trade frequency; do not count an intraday level touch as an exit unless the execution model could fill it.
3. **Scenario-based direction:** if an exact public rule for switching between base and alternate forecasts becomes available, encode it as a causal state transition and test it separately.

The public material does not define the exact time-cycle calculation, key-level formula, “10-9-9,” OVM, stop adjustment, or partial-exit schedule. Until those are specified from watchable video/transcript material, the hypotheses above must be labeled F4DE-inspired and cannot be called his strategy. No F4DE rule has been added to the Pine defaults. A separate [maximum-hold ablation](2026-12-22_f4de_time_exit_ablation.md) tests one time-exit hypothesis on the existing short NQ development tape; its result is not evidence from F4DE's videos and does not qualify as validation.

## YouTube access follow-up

The full public upload inventory, transcript-page hashes, and exact video IDs are in [`f4de_youtube_video_inventory_2026-12-22.json`](f4de_youtube_video_inventory_2026-12-22.json). Public watch-page chapter labels are metadata only, not captions. A higher audio-capable model would help only after an accessible video/audio file is supplied; it does not resolve the current workspace's YouTube stream block. If full spoken-rule extraction is required, the needed source is the MP4s or exported caption files (VTT/SRT) for these uploads.

## Reproducibility hashes

| Fetched page/asset | SHA-256 |
|---|---|
| `/` SSR page | `d16cd63f5726955521d243fc2a14508c4959a06862e50028e791b6ea4da364a4` |
| `/trades` SSR page | `1cce427a50529b66ae5802e6dc71e71181b8388835c5a0f7b51f216699fb70c0` |
| `VideoWall-DpFBLRt3.js` | `bfae64159916cb6aa045a0e4147b4d65871fff59feead34224a87b793f086272` |
| `routes-DWmewqa9.js` | `c83467abc6a49aeabe413e75defa1b1f7031c1676c316417b5081cac53747ae2` |
| `trades-B9jfrMD2.js` | `ad21215f93ae10a849a714ff9a988ec4767b106da4f4bf567d7d251614b7a9c6` |
| Jina Reader capture of `@drf4de/videos` | `593e7b4d403951e641bf96f627933a0863dbdea6002a82827fc67542ccb94258` |
| Jina Reader capture of first watch page (`BiDP_2rEMvQ`) | `c698eca5ba09385305d68042722d63d0d5484f2a67fc176cbe9905ecf58399ce` |
| Jina Reader timed-text request (HTTP 429) | `17f4f9b3f8816522207fd923e5fd83fca7d43fa7c2ea6be91cde68990407d42c` |
| Full public video inventory with caption-track audit | `0ff8d02ee600285512b5ba17d046f5d5c08c4c1f2b93d19f3941fbfe3f7ea161` |
