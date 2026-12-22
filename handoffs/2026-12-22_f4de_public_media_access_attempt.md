# F4DE public media access attempt — 2026-12-22

## Outcome

No video or audio bytes were obtained. A standard no-cookie `yt-dlp` listing failed for all 12 official public watch URLs at the workspace YouTube tunnel with `403 Forbidden`. A full download attempt on the newest upload failed before receiving player metadata or a media stream. The public Ka1zen embed had separately returned YouTube player Error 153. I did not use login, cookies, credentials, private Discord, mirrors, or alternate accounts, and did not review audio or claim to have watched any upload.

## Per-upload metadata attempt

For each URL below, `PYTHONPATH=/tmp/f4de_yt_dlp python -m yt_dlp --quiet --no-warnings --socket-timeout 15 --skip-download --list-subs <public watch URL>` exited 1 with `Unable to download API page: <urlopen error Tunnel connection failed: 403 Forbidden>` (proxy error). Because extraction stopped there, these are not subtitle-absence results.

| Public title | Video ID | Metadata/subtitle listing |
|---|---|---|
| LOD called to the exact minute | `BiDP_2rEMvQ` | Tunnel 403 before YouTube API response |
| 60RR HOD TimeXprice | `StzJQryLbLI` | Tunnel 403 before YouTube API response |
| 8 Figure trader predicts 1000 points | `eBws5InIbzQ` | Tunnel 403 before YouTube API response |
| F4ding togis FOMC fullport | `C1U6AxvTSQQ` | Tunnel 403 before YouTube API response |
| 500 points, exact minute called. | `O5pDiXzxTxI` | Tunnel 403 before YouTube API response |
| 8 Figure trader passes his communities evals | `wsDxeZOCe4k` | Tunnel 403 before YouTube API response |
| Trader calls 400+ points | `yEqvuU-kGsQ` | Tunnel 403 before YouTube API response |
| 8 figure trader predicts HOD and LOD | `gKxM2xCO8a0` | Tunnel 403 before YouTube API response |
| 6 figure trade with bart simpson pattern | `bBGrmscq1Nc` | Tunnel 403 before YouTube API response |
| 8 Figure trader predicts the entire day by time and price live. | `uBtt4F9S-NU` | Tunnel 403 before YouTube API response |
| How a 8 figure trader handles entering 20 contracts | `WoDoBo5xmfU` | Tunnel 403 before YouTube API response |
| How i made 250.000 in one trade | `FMbzR_A57d0` | Tunnel 403 before YouTube API response |

## Actual-media download and viewing attempts

- **Direct download:** Attempted a normal public download of `https://www.youtube.com/watch?v=BiDP_2rEMvQ` with `yt-dlp` (no login/cookies; output target `/tmp/f4de-public-test.%(ext)s`). It logged `Downloading webpage`, then repeated `Tunnel connection failed: 403 Forbidden`; the subsequent initial data API JSON request also failed the same way. Final error: `Unable to download API page: <urlopen error Tunnel connection failed: 403 Forbidden>`. No media file was created. This attempt did not reach a player response or media URL.
- **Official website embed:** Ka1zen’s public `/trades` video wall points to `https://www.youtube-nocookie.com/embed/{ID}?autoplay=1&rel=0`. The embed page returned Error 153 (“Video player configuration error”) across all 12 IDs in the companion caption handoff, [`2026-12-22_f4de_caption_transcript_sweep.md`](2026-12-22_f4de_caption_transcript_sweep.md). No actual media was present in that page response.
- **Browser:** Attempted the CUA browser entry point for public playback. Initialization returned `the gaas-browser node_repl sandbox cannot be disabled`; the browser surface was not available for playback.
- **Video Understanding:** The Video Understanding deployment reported ready (`video_view`, `get_metadata` capabilities). Its `get_metadata`/`video_view` workflow requires a local MP4/WebM or an authorized uploaded-file reference. No file/reference was available after the public download failed, so there was no source to submit and no media analysis result to report.

## Scope and limits

The 12 IDs above come from F4DE’s public channel `UCWhITi9HKvAaDnHOnvKR1Hw` and Ka1zen’s public trade page. The result is an access failure in this workspace, not evidence that the videos are private or that captions do not exist. No formulas, timing rules, or other video-derived claims were extracted. A playable public stream, downloadable owner-provided file, or authorized MP4/WebM upload would be needed before Video Understanding could inspect frames or audio.
