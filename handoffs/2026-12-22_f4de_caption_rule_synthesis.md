# F4DE public caption rule synthesis — 2026-12-22

## Evidence and limits

Reviewed all 12 cleaned English caption files in the local caption archive (excluded from Git) and used the corresponding `.vtt` files for relative video offsets. The batch was retrieved from the public Invidious caption API. These are machine captions; I did not play audio or verify wording against the uploads. Offsets below are positions within each video, not market-clock times. Spoken market times are reproduced literally; captions do not establish a timezone. No private Discord, account, login, or credential source was used.

## Recurring method described in the captions

Across the uploads, F4DE describes a discretionary **time × price** approach:

1. Mark price zones and possible paths before or around the session, often around event days. Recurrent references include overnight highs/lows, “fair value,” a zone’s midpoint, and manually drawn zones / extensions.
2. State alternative paths for a particular time window rather than a universal direction. Examples include a 9:30 move up followed by shorts, or a reversal into longs if the other scenario develops.
3. Wait for a zone touch/rejection and, in many examples, bullish or bearish divergence within a named window. He then describes taking the direction implied by that divergence.
4. Manage the position with time-based exits, partials, and scaling in or out. Some examples also use a price stop above a recent high or zone.

This is a recurring narrated pattern, not a complete rule set. The captions do not specify how to construct the zones, when each branch is valid, or how much confirmation is enough.

### Time windows and cited examples

The market-clock times below are claims in the captions. The rightmost timestamps are VTT offsets within the video.

| Video ID / caption source | Timing and rule example |
|---|---|
| [BiDP_2rEMvQ](https://www.youtube.com/watch?v=BiDP_2rEMvQ) | Mentions an 8:30 prediction and possible move lower at 9:45; later says he would wait for “950. 955” before entering. VTT 00:00:03, 00:00:22, 00:03:34–00:03:39. Much of the latter clip is music and unrelated talk. |
| [StzJQryLbLI](https://www.youtube.com/watch?v=StzJQryLbLI) | Wants divergence at highs followed by shorts; names a “sequence window at 10:52 to 11:15.” VTT 00:00:05, 00:01:52. “700 to 800” is called a possible maximum move, without an instrument/contract specification. |
| [C1U6AxvTSQQ](https://www.youtube.com/watch?v=C1U6AxvTSQQ) | Describes conditional 9:30 longs / shorts and a bearish divergence within an exact five-minute window. Later says bullish divergence could trigger an exit. VTT 00:00:05–00:00:18, 00:03:30, 00:05:59. |
| [O5pDiXzxTxI](https://www.youtube.com/watch?v=O5pDiXzxTxI) | Says a candle needs correction before a move can exceed the range at the next “quarter” open; claims a five-minute window marked the dump. VTT 00:02:15, 00:02:45. “Quarter” is not defined. |
| [eBws5InIbzQ](https://www.youtube.com/watch?v=eBws5InIbzQ) | On a CPI day, describes 9:30 longs against a macro short, then “next quarter opens, divergence, further shorts.” Also refers to a 2.0 range extension. VTT 00:02:22, 00:03:48–00:03:59. |
| [gKxM2xCO8a0](https://www.youtube.com/watch?v=gKxM2xCO8a0) | Says 9:30 could not break a range until 9:31; later says 9:45 is open and he is waiting for divergence. VTT 00:03:24, 00:09:33. |
| [uBtt4F9S-NU](https://www.youtube.com/watch?v=uBtt4F9S-NU) | Claims a low/reversal at 9:45 and a zone touch exactly at 10:00; explicitly says “my target is time based.” Also calls a 75% zone level. VTT 00:04:38, 00:05:37, 00:07:25, 00:08:19. |
| [wsDxeZOCe4k](https://www.youtube.com/watch?v=wsDxeZOCe4k) | On an NFP day, describes an 8:57 short, an alternative 9:30 path, and looking for divergence; says a long could set up after at least one asset takes overnight low and divergence appears. VTT 00:01:12, 00:01:39, 00:02:05. |
| [yEqvuU-kGsQ](https://www.youtube.com/watch?v=yEqvuU-kGsQ) | Says ES took an overnight high that NQ did not, while also showing RTY, YM, ES, and NQ overnight highs. Recommends waiting for a five-minute window and divergence before entry; mentions a 50% level for retracement. VTT 00:01:13–00:01:20, 00:04:54, 00:07:23. |
| [FMbzR_A57d0](https://www.youtube.com/watch?v=FMbzR_A57d0) | Presents a macro thesis and refers to a “consequent nine” across connected timeframes; later identifies an oil divergence as part of the higher-timeframe thesis. VTT 00:08:40, 00:10:09. The nine/cycle calculation is not defined. |
| [bBGrmscq1Nc](https://www.youtube.com/watch?v=bBGrmscq1Nc) | Says he held using a time-based stop, refers to a first target he had assigned a 70% chance, and describes partial exits. VTT 00:03:18–00:03:24. |
| [WoDoBo5xmfU](https://www.youtube.com/watch?v=WoDoBo5xmfU) | Discusses whether divergence means more shorts or longs and describes partial/contract exits. VTT 00:03:54–00:04:02, 00:05:23. |

## Intermarket divergence and price levels

The clearest intermarket example is the NQ/ES/RTY/YM comparison in `yEqvuU-kGsQ`: he shows overnight highs and describes divergence when ES takes a high but NQ does not. `wsDxeZOCe4k` frames a potential long after overnight-low taking on at least one asset plus divergence. `FMbzR_A57d0` adds a higher-timeframe oil divergence to its macro narrative and says correlations can change with economic conditions. These are descriptions of how he uses divergence, not an operational definition. No pair-selection, synchronization rule, threshold, or invalidation condition is specified.

The captions mention manually drawn zones, fair value, range midpoints / 50%, 75%, and a `2.0` extension. One clip says a “hex” or “hexagon” over a range; the captions do not explain that geometry or the inputs. Treat these as terms and levels he names, not recovered equations. The speaker also acknowledges hand-drawing inaccuracies in the FOMC clip.

## Risk and exit logic

The narration repeatedly mentions time-based stops/targets, partial exits, DCA or scaling, and sometimes a stop above a recent high/zone. These are not one consistent policy: some examples hold overnight, some exit at a time window, and some use price-based targets or limits. Position sizing is discretionary in the captions; one FOMC example mentions 22 short contracts and says a move to 27,000 could liquidate him (VTT 00:03:41). Another says to size and set stops “to your discretion” (`yEqvuU-kGsQ`, VTT ~00:07:07–00:07:33). This is not a defined risk model.

## Claims versus evidence

The captions record the speaker claiming exact highs/lows, tick-perfect levels, prior calls, 60–150 RR, large point moves, and substantial P&L (for example, `StzJQryLbLI`, `eBws5InIbzQ`, and `FMbzR_A57d0`). That verifies only that these claims were spoken in the captions. The files do not establish that forecasts were publicly timestamped before the moves, show complete entries/exits, or provide an independent P&L ledger. Those claims are not backtest evidence or a validated win rate.

## What cannot yet be encoded or tested faithfully

- A formula and causal anchor for each zone, “hex,” midpoint, extension, and “fair value” level, including timeframe, tick rounding, and when the zone is frozen or redrawn.
- A defined clock, timezone, session calendar, “quarter,” “sequence window,” and how the named times vary by instrument/event/day.
- A precise divergence definition: instruments, synchronized bars, which high/low is compared, how far through a level counts, and what cancels the signal.
- Exact entry timing, confirmation, stop placement, target selection, partial schedule, sizing, and whether time-based exits take precedence over price levels.
- A deterministic macro/event branch rule. Captions often present alternative paths and revise views while the session develops.
- Independent pre-call timestamps and clean outcome records to verify the narrated accuracy/P&L claims. Auto-caption errors also remain possible because audio was not reviewed.

A minimal research abstraction could test predeclared time windows plus mapped price levels and cross-market divergence, but it would be **F4DE-inspired**, not a faithful implementation, until those missing definitions are supplied. No strategy code was edited.
