# F4DE / Ka1zen public caption and transcript sweep — 2026-12-22

## Result

No caption track or transcript text was obtainable for any of the 12 public uploads listed below. “None returned” describes the checked public routes; it is not a claim that no captions could exist in an unobserved track, language, or future state. The site’s player embed returned YouTube Error 153 on every checked video. No audio was reviewed, and no video was watched.

## Per-video evidence

For every row, the following checks returned the same outcome: YouTube’s public `youtube-nocookie.com/api/timedtext?type=list&v={ID}` returned HTTP 200 with an empty body; YouTube Transcript’s public Firestore-backed English transcript collection returned HTTP 200 with zero chunk documents; the public `youtube-nocookie.com/embed/{ID}?autoplay=0&rel=0` page returned an Error 153 player configuration error, with no `captionTracks` field. Saved YouTube watch-page captures show zero transcript time cues and no transcript text (11 display `NaN / NaN`; `FMbzR_A57d0` has an empty transcript area without that literal).

| Date | Public title | Video ID | Caption/transcript status |
|---|---|---|---|
| 2026-12-17 | LOD called to the exact minute | `BiDP_2rEMvQ` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-12-15 | 60RR HOD TimeXprice | `StzJQryLbLI` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-12-12 | 8 Figure trader predicts 1000 points | `eBws5InIbzQ` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-12-11 | F4ding togis FOMC fullport | `C1U6AxvTSQQ` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-12-10 | 500 points, exact minute called. | `O5pDiXzxTxI` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-12-07 | 8 Figure trader passes his communities evals | `wsDxeZOCe4k` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-12-03 | Trader calls 400+ points | `yEqvuU-kGsQ` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-12-01 | 8 figure trader predicts HOD and LOD | `gKxM2xCO8a0` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-11-28 | 6 figure trade with bart simpson pattern | `bBGrmscq1Nc` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-11-26 | 8 Figure trader predicts the entire day by time and price live. | `uBtt4F9S-NU` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-11-21 | How a 8 figure trader handles entering 20 contracts | `WoDoBo5xmfU` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |
| 2026-11-12 | How i made 250.000 in one trade | `FMbzR_A57d0` | No text returned; timed-text list empty, provider 0 chunks, embed Error 153 |

## Methods and sources

- **Public inventory / IDs:** F4DE channel `UCWhITi9HKvAaDnHOnvKR1Hw`, [@drf4de/videos](https://www.youtube.com/@drf4de/videos). Video titles and IDs match the public Ka1zen `/trades` list. The previously captured inventory is [`f4de_youtube_video_inventory_2026-12-22.json`](f4de_youtube_video_inventory_2026-12-22.json).
- **YouTube page transcript UI:** Read Jina Reader captures of each public watch URL `https://www.youtube.com/watch?v={ID}` under `/workspace/work/handoffs/f4de-public-site/remote-assets/youtube_watch_{ID}.md`. Captures have public metadata, an anti-bot/sign-in prompt, and transcript UI scaffolding, but no caption cue text. Chapter headings are metadata and were not treated as a transcript.
- **Official YouTube caption-track listing:** Requested `https://www.youtube-nocookie.com/api/timedtext?type=list&v={ID}` for each ID. All 12 responses were HTTP 200 and zero bytes. The earlier public audit also tried `www.youtube.com` / `m.youtube.com` routes via Jina; some were rate-limited (429) while the fallback route returned an empty list.
- **Ka1zen website video source:** [ka1zen.site/trades](https://ka1zen.site/trades). Its public page and `VideoWall-DpFBLRt3.js` open videos in `https://www.youtube-nocookie.com/embed/{ID}?autoplay=1&rel=0`; the page does not ship a separate transcript/caption file. The embed’s public HTML check returned Error 153 for every video.
- **Alternate transcript provider:** [YouTube Transcript](https://youtubetranscript.com/?server_vid2=BiDP_2rEMvQ) is a public JavaScript page. Its loaded client code reads Firestore documents from `youtubeVideos/{ID}/en/transcript/chunks`. An unauthenticated, read-only collection listing through that public provider path returned HTTP 200 with `{}` (zero documents) for each of the 12 IDs. The provider page itself returned only its JS shell when fetched without browser execution.
- **Playback / review boundary:** Prior direct YouTube requests and a `yt-dlp` metadata attempt failed at the workspace YouTube proxy (403). The public embed check failed with Error 153. No playable stream or transcript was obtained, so there are no excerpts or video-derived rules to report. Do not describe the uploads as watched.

## Handoff conclusion

For strategy research, mark these videos **not assessable from captions/transcripts in the current public-access environment**. Do not attribute a video-only rule to F4DE based on titles, chapter labels, site claims, or other material. An actual caption export (VTT/SRT) or a legitimately accessible transcript/source would be required for transcript-based extraction.


## Second independent check — 2026-12-22 14:34 UTC

- **Official caption-list routes:** Rechecked every ID in the table above with `https://www.youtube-nocookie.com/api/timedtext?type=list&v={ID}`; all 12 returned HTTP 200 with 0 bytes. The corresponding `https://www.youtube.com/api/timedtext?type=list&v={ID}` request failed before reaching YouTube with `Tunnel connection failed: 403 Forbidden` for all 12. That 403 is an access limit, not evidence about captions.
- **yt-dlp subtitle listing:** The CLI is unavailable in this workspace: `yt-dlp --version` returned `/bin/bash: yt-dlp: command not found`. No `--list-subs` result is claimed.
- **Direct Ka1zen site text:** A fresh unauthenticated GET of `https://ka1zen.site/trades` returned HTTP 200, 27,989 bytes (SHA-256 `058d8f770608c7e6cf922d4af3ce9a0bb8c99454fc000ab90b4d1d7c5566c7e0`). Extracted visible page text is 1,557 characters and contains no `transcript`, `caption`, or `subtitle` terms. It lists the same 12 titles and dates with short card labels such as “Recorded live” / “Watch it play out”; it does not include spoken-video text or caption links.

This recheck found no additional caption or transcript evidence. The public `www.youtube.com` route was blocked by the workspace tunnel, while the privacy-enhanced YouTube route returned an empty track list. These results do not establish that captions could not exist through an unobserved or differently authorized route.
