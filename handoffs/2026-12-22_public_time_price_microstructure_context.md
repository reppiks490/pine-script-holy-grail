# Public time-price and microstructure source handoff — 2026-12-22

## Scope

This note adds a distinct public GitHub microstructure comparison and records public-source access limits. No Pine code was changed, and no private Discord or authenticated source was accessed.

## New public GitHub source angle

**Source:** [GeoCodeCrafter/futures-microstructure-lab](https://github.com/GeoCodeCrafter/futures-microstructure-lab), pinned public `main` commit [`5537135b9883897bd74650063bda69e9c370b3e2`](https://github.com/GeoCodeCrafter/futures-microstructure-lab/tree/5537135b9883897bd74650063bda69e9c370b3e2). Its code is MIT-licensed; exchange data are not committed because the data are licensed.

The README asks: “Given tick data with an aggressor-side flag, is there a statistically real and economically tradeable edge in index futures?” Its answer is “mostly no” ([README lines 11–17](https://github.com/GeoCodeCrafter/futures-microstructure-lab/blob/5537135b9883897bd74650063bda69e9c370b3e2/README.md#L11-L17)). It labels the recorded results as findings, not market data.

- **Opening range direction vs range size:** With a 30-minute cash-session opening range, the report says “Opening-range direction does not predict the rest of the day” (signed continuation `t` from −1.58 to 0.49; [FINDINGS lines 96–111](https://github.com/GeoCodeCrafter/futures-microstructure-lab/blob/5537135b9883897bd74650063bda69e9c370b3e2/FINDINGS.md#L96-L111)). Separately, opening-range width correlates with the absolute remainder-of-day move out-of-sample for both instruments (`r=.355, t=2.08`; `r=.548, t=2.78`). Wide-range terciles show 49.9 bp / 49.7 bp absolute remainder moves vs 23.0 bp / 16.3 bp in narrow terciles ([FINDINGS lines 115–143](https://github.com/GeoCodeCrafter/futures-microstructure-lab/blob/5537135b9883897bd74650063bda69e9c370b3e2/FINDINGS.md#L115-L143)). Its interpretation is sizing/stop/target scaling or deciding whether to trade, “not direction.” A separate MNQ diagnostic in [`2026-12-22_opening_range_width_volatility_diagnostic.md`](2026-12-22_opening_range_width_volatility_diagnostic.md) found weaker but positive association in its later date slice and modest incremental forecast value from opening and overnight ranges.
- **Plain OR breakout:** The tested rule entered on the first trade outside the 30-minute range and exited at cash close without a stop. Reported results are 95/97 breakouts on A at +4.09 bp mean (`t=.74`, 54% wins), and 58/58 on B at −12.63 bp (`t=−2.07`, 45% wins). The report says “no edge found” and cautions that the 58-session B sample is small, OOS `t=−.87`, and the setup has no stop/bracket/session-close handling ([FINDINGS lines 147–168](https://github.com/GeoCodeCrafter/futures-microstructure-lab/blob/5537135b9883897bd74650063bda69e9c370b3e2/FINDINGS.md#L147-L168)). This is not a universal ORB result.
- **Time-of-day conditioning:** Exact wording: “No time-of-day window clears cost in either instrument; the best is 0.29x at 5-second bars” ([FINDINGS lines 212–224](https://github.com/GeoCodeCrafter/futures-microstructure-lab/blob/5537135b9883897bd74650063bda69e9c370b3e2/FINDINGS.md#L212-L224)).
- **Order-flow continuation claim:** Study 01 tests `(ask_vol - bid_vol) / volume` and reports a negative relation to forward returns in that sample ([FINDINGS lines 13–44](https://github.com/GeoCodeCrafter/futures-microstructure-lab/blob/5537135b9883897bd74650063bda69e9c370b3e2/FINDINGS.md#L13-L44)). Its gross best OOS effects are below its stated costs.

**Limits:** The source reports about 4.4M ticks and 59 overlapping dense sessions, but uses MES/YM, not NQ. The repository contains no market data, so its figures are not independently reproducible from that repo. Its method splits by session, omits slippage, and notes low session-level power ([METHOD](https://github.com/GeoCodeCrafter/futures-microstructure-lab/blob/5537135b9883897bd74650063bda69e9c370b3e2/METHOD.md)). Treat it as a falsifiable context and hypothesis source, not evidence for an NQ strategy.

## F4DE / Ka1zen claims and access status

The public Ka1zen screenshot feed contains claims useful only as hypotheses:

- [Nov 9–13 post](https://ka1zen.site/results/2026-11-09-13.png): “stop will be adjusted based on price action partials will be exited based on time.” It also says “value time>price calls as always.”
- [Nov 18 post](https://ka1zen.site/results/2026-11-18.png): “Its crazy how i can call the entire intraday price action by direction AND time, then call price levels that are perfectly docile to time…”
- [Nov 27 post](https://ka1zen.site/results/2026-11-27.png): “time based stop losses are superior to price based stop losses.”

These are public creator claims, not independently audited results. The site advertises 85% accuracy over 20 trading days, `$12,888` as “Verified profits,” `$150K+` total P&L, and “3x ROI in under 30 days,” without a broker-statement ledger, reproducible denominator, or independent audit in the captured pages. Exact time-cycle, level, “10-9-9,” OVM, stop-adjustment, and partial-exit formulas are unspecified. Do not code a guessed rule as F4DE's strategy.

The public TikTok pages linked by Blackbox exposed only metadata/hashtags, no playable media or captions. The existing [F4DE / Ka1zen public-material review](2026-12-22_f4de_public_material_review.md) and [caption/transcript sweep](2026-12-22_f4de_caption_transcript_sweep.md) document the complete YouTube checks. No video-derived rules are available from the checked public routes.

## Kolos / Blackbox and Reddit boundary

The existing [Blackbox / F4DE / Kolos source inventory](2026-12-22_source_inventory_blackbox_f4de_kolos.md) found no source-backed public algorithm or backtest attributable to “Kolos”; exact-name GitHub searches in Blackbox materials returned no match, and broader hits were unrelated. Do not infer an identity or method from a similar handle. Blackbox's accessible public material remains clean-room geometry and a retrospective level benchmark, not a validated entry/exit strategy.

Reddit's public search/JSON routes returned HTTP 403 in this environment; no account login or developer token was used. No Reddit post is quoted or relied on here.

## Practical use

The narrow, testable public-source hypothesis is that a causally measured opening-range width adds information about remaining-day volatility and may improve risk scaling. Keep it separate from directional entry logic and F4DE attribution. The cited source uses other instruments, has limited sessions, and does not provide data; the related MNQ diagnostic does not establish better net trading results.
