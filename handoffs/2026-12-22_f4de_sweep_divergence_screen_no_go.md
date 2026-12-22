# F4DE time-window / NQ-ES-YM sweep screen: no-go handoff

**Decision:** Do not run the proposed replay as a new holdout. The joint rule has not been identified as an exact prior Icarus test, but its sweep, cross-asset, time-of-day, and lead-lag ingredients substantially overlap families the public Icarus research log closed as negative or untradeable. The available Aug–Sep 2026 bars are within that project's HOLD interval, not its FORWARD interval. No trade simulation or outcome metrics were produced here.

## Public Icarus evidence checked

Primary sources (public GitHub; read 2026-12-22):

- [RESEARCH_LOG.md](https://github.com/reppiks490/Icarus-engine/blob/main/docs/RESEARCH_LOG.md), sections F-004, N-002, N-004 and N-005.
- [tools/premise.py](https://github.com/reppiks490/Icarus-engine/blob/04c8636e2df941c79bec63fc08a6281f497c46e1/tools/premise.py) and [tools/run_premise.py](https://github.com/reppiks490/Icarus-engine/blob/04c8636e2df941c79bec63fc08a6281f497c46e1/tools/run_premise.py), the underlying sweep definition and grid runner at commit `04c8636e2df941c79bec63fc08a6281f497c46e1`.
- [ICARUS_STATE.md](https://github.com/reppiks490/Icarus-engine/blob/main/ICARUS_STATE.md) and [docs/CL_LAB.md](https://github.com/reppiks490/Icarus-engine/blob/main/docs/CL_LAB.md), for project status and the registered time split.
- [docs/CL_PREREG_R2.md](https://github.com/reppiks490/Icarus-engine/blob/main/docs/CL_PREREG_R2.md), for subsequent crypto taker-flow results.

### F-004: sweep premise

The log describes its premise as: “a liquidity sweep -- price taking out a prior extreme and reclaiming it -- is followed by a move in the REVERSAL direction.” The runner defines the event as a strict penetration of a prior rolling high/low, then a close back inside within 1–3 bars (including the penetration bar); grid values are lookback 10/20/40 bars, penetration threshold 0/0.25 ATR(14), and reclaim wait 1/2/3 bars. It measures signed forward close-to-close returns in ATR units at configured horizons from the reclaim bar. Controls are stratified by 30-minute ET bucket and five ATR-volatility buckets. Each market is split into early/late halves; effects are tested within strata and adjusted with Benjamini–Hochberg across the whole grid. The runner includes the 5-minute panel and MNQ 5/10/20-minute tapes; this is not an NQ 1-minute test.

The 10-market report had 1,692 cells and four FDR survivors, all negative and from one span at the longest lookback/horizon; the apparent IWM reversal cells vanished after proper stratification. The later 16-market replication had 2,772 cells, 245 raw p<0.05 versus about 139 expected, and only one FDR survivor (the earlier single-span SPY cell). Half-to-half sign agreement was 46.5% pooled and 50.0% at the median market. Its verdict says the premise “reversal OR continuation” is unsupported on that panel. That is direct overlap with any strategy whose direction comes from an extreme sweep/reclaim, even if a peer-market condition is added.

### N-002, N-004, N-005: adjacent conditioners

- **N-002 cross-asset context:** QQQ, NVDA, TLT and NDX cash were aligned causally to MNQ; feature tercile spreads versus MNQ forward 4-hour returns were compared across two adjacent six-week halves. Seven of nine features reversed sign, including NVDA lead from −14.42 to +8.59 points. Realized volatility kept sign but was judged too short to trust. This is not the same exact event rule as NQ/ES/YM extreme divergence, but it covers the broader premise that related-asset context carries stable direction.
- **N-004 time of day:** the project's `commitment entry` trigger at a 0.5 ATR threshold, with a 60-minute HTF, was split across 23 ET hourly buckets and two spans. Two buckets were positive in both spans versus 5.75 expected; both positives were described as hollow. This does not test the exact F4DE windows, but it is a negative result for clock-time conditioning of that trigger.
- **N-005 lead-lag:** each ordered pair in a 13-market panel had the lagging market's own past return subtracted from both predictor and target; pairs were split at their own median shared timestamp. Sign agreement was 52%, 56%, and 47% for 15-, 30-, and 60-minute lags. Repeated same-exposure pairs were not treated as independent tradable leads. Aggregate verdict: no tradeable lead-lag structure.

`ICARUS_STATE.md` summarizes F-004 as “Sweep premise as a direction signal | Fails on 16 markets” and N-002/4/5 as “Cross-asset context, time of day, lead-lag | Noise or untradeable.” `CL_LAB.md` also reports that 492 pre-registered rules and 2,160 explorer attempts were rejected. The grammar explicitly included prior-day/overnight sweep reversal versus continuation, but this is not proof that every possible cross-market interaction has been tested.

## Archive coverage and split status

Source archive: `/workspace/user_multi_chart_exports.zip`

- Whole archive SHA-256: `f003a8f6b045adecc1c89e44ce02b2154a98734f1b34d56f1e34a44c014a1444`.
- NQ member `Csv files for different chart types/CME_MINI_DL_NQ1!, 1 3.csv`: 22,068 rows; SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`; 2026-08-30 22:00 to 2026-09-22 01:47 UTC; 6,060 RTH bars over 16 dates (Aug 31–Sep 21 ET).
- ES member `Csv files for different chart types/CME_MINI_DL_ES1!, 1 3.csv`: 22,065 rows; SHA-256 `edddf4a53f19f65697b65f084f7035d5e2a169ebc33b93f76433c6fc0f3168e4`; 2026-08-30 22:00 to 2026-09-22 01:48 UTC; 6,060 RTH bars over the same dates.
- YM member `Csv files for different chart types/CBOT_MINI_DL_YM1!, 1 3.csv`: 21,203 rows; SHA-256 `45c41ecfa01a244c642561773d8f6adae802e0f0ac9ac8ec1d80e5c98f9bd91e`; 2026-08-30 22:00 to 2026-09-22 01:48 UTC; 6,048 RTH bars over the same dates.
- Exact three-way timestamp intersection: 21,199 all-session rows, including 6,048 RTH bars across 16 sessions. There are no paired 30-second ES/YM files in the inspected workspace; the only matching high-resolution NQ export is not a synchronized three-market execution dataset.

The Icarus protocol defines TUNE before 2025-10-01, HOLD from 2025-10-01 through 2026-10-04, and FORWARD beginning 2026-10-05. All these exports fall inside HOLD. They are therefore not forward evidence under the cited protocol. The Icarus log notes its committed MNQ tapes end 2026-09-18. The archive extends four days past that committed tape endpoint, but remains before FORWARD. This does not establish that the TradingView exports use identical vendor bars; it does mean the archive is not forward evidence under the project calendar.

## What remains open

1. **The exact joint interaction:** a causal NQ-versus-ES/YM asymmetry in overnight-extreme sweeps, restricted to frozen F4DE clock windows, is not established as an exact tested rule in the cited Icarus files. This archive could support a small descriptive calculation after an unambiguous event definition is frozen, but it has only 16 sessions and is not a new forward holdout. A result would be exploratory and should not be called replication of a public F4DE method; the public material does not provide enough exact rules to claim fidelity.
2. **NQ futures order flow:** the log calls aggressor-side volume/tick data a remaining price-formation input. Crypto taker-buy imbalance was later tested on BTC/ETH 5-minute bars in R2 and rejected; ETH's selected open-30 continuation also failed HOLD confirmation (t=0.84 on 98 trades). This does not test NQ aggressor flow, which the log says needs a tick feed.
3. **Options positioning:** per-strike aggregates were described as reachable, with a volume-weighted proxy proposed because open interest was unavailable. No options-positioning validation was identified in the cited files.

Cross-sectional lead-lag was listed as open in the N-004 section before the later N-005 study; N-005 closes it as untradeable in aggregate, so it is not listed above as an open family. N-003's capture-geometry result is a distinct execution/shape result, not evidence of direction and not support for this divergence rule.

**Recommended handling:** preserve this archive as a coverage source only for the present decision. If the user wants a future test of the new joint interaction, register one precise event, fixed windows, entry/exit/cost model, and control before inspecting outcomes, then use strictly post-2026-10-05 bars (or another untouched period). Do not present the current 16-session export as an out-of-sample validation.
