# User Icarus screen recording review — 2026-12-22

## Source and coverage

Reviewed the three user-attached TradingView screen recordings, each 1170 × 2532 at about 60 fps. Their durations are 35.71 s, 16.34 s, and 18.89 s. The Video Understanding tool sampled each complete timeline at 0.5 frames per second (one frame every two seconds), including the final available frame. The audio track was not analyzed; these are settings screens, and the user said audio is not needed for these clips.

The app title visible in all clips is `THE PULSE OF ICARUS X AGENT…`. These clips show indicator inputs and in-progress edits, not executed trades or a backtest report. Several fields are actively being edited with the phone keyboard open, so a partially typed value is not treated as the saved final setting.

## Visible inputs

These are values legible in sampled frames, not a claim that every field was saved. The clips include active edits and the TradingView dialog is not visibly confirmed at the end of each clip.

### Clip 1 — targets, RATE and cycle settings

- The stable visible TP/SL values at the beginning and again around 26–30 seconds are TP1 **100 NQ points**, TP2 **150 NQ points**, and SL **50 NQ points**.
- The video shows edits in progress: SL is typed as **20** around 10 seconds, then visibly returns to **50** around 12 seconds. TP2 is cleared and partially typed around 14–24 seconds (the field briefly shows `1`, and the keyboard suggestion shows `120`); TP1 also becomes blank/partially typed before returning to **100**. TP2 is visibly back at **150** around 26 seconds. These intermediate values are not treated as saved settings.
- RATE fields visibly read ATR length **6**, ADX length **14**, ADX smoothing **10**, ATR fast **5**, ATR slow **35**, efficiency lookback **30**, minimum ATR multiple **2**, and maximum ATR multiple **5**. At 30–34 seconds, ATR Length is reopened, blank while editing, then shows `1` in the focused field; no confirmation is visible, so the final ATR length is unresolved by this clip.
- FDI length **30** and FDI EMA smoothing **5**. Cycle phase modifier is unchecked; cycle EMA smoothing is **5**.
- Market Profile Modifier is unchecked in the visible section; bin-size ATR divisor is **4**.

### Clip 2 — rate, gate, session controls, structure and Pulse panel

- The ATR Length field is blank while focused at the first frame, then reads **6** from about 2 seconds onward. Other visible RATE values match clip 1: ADX **14**, ADX smoothing **10**, ATR fast **5**, ATR slow **35**, efficiency lookback **30**, minimum ATR multiple **2**, and maximum ATR multiple **5**.
- Cooldown bars **3**; Daily Loss Breaker unchecked; max daily loss field **−$5,000**.
- SuperTrend line, entry signals, TP/SL levels, HUD table, and S/D zone boxes are checked. HUD position is **Top Right**. Regime background is unchecked.
- Confluence gate, adaptive vote weights, and adaptive threshold are checked. Manual minimum votes **7**; CCI length **10**; family confluence is checked; minimum families for discount **4**; family agreement discount **0.8**.
- Bias weight **0.3**; Hour-Breach Timing Modifier unchecked; its displayed weight is **0.5**.
- Min Wick Size **0.12 ATR**. Liquidity Sweep Detection and Show Sweep Boxes are checked; minimum spacing **6 bars**.
- Order Blocks are enabled; displacement trigger **5 ATR**, max OBs per side **8**, invalidation buffer **0.2 ATR**. Premium/Discount Zones and P/D Bands are checked.
- Midday handling is **Penalize**, **11:30–13:00 ET**. FOMC-Day Blackout is checked; the visible date field begins `2025-01-29,…` (remaining dates clipped); blackout window **12:45–15:30 ET**.
- CPI/NFP-Day Open Block is checked; its visible date field begins `2026-01-01…` (remaining dates clipped); open block **09:30–10:00 ET**.
- TP1 share of position is shown as **70%**.
- Pulse display is enabled, position is bottom, confluence weight **0.8**, and component breakdown is enabled. Conviction-based size scaling is unchecked; minimum size multiplier **0.4**, conviction floor **0.35**, ceiling **0.85**.

### Clip 3 — Po3/TIDE, data source, gates, HTF, and exits

- Pulse values repeat clip 2. The partially cropped Power of Three section shows its state machine checked, an accumulation-related ATR value **3**, max regime score **0.7**, max ADX **20**, and “Require Manipulation State for Rejection Clusters” checked.
- TIDE is checked: confirm bars **1**, confirmation strictness **Strict**, show entry markers checked, market profile POC as mid-target checked, TIDE contracts **2**, key range lines checked, and “Extra Caution During Strong Trend” unchecked. A TP2 extension field is only partly visible.
- `Use Real OHLC for Calculations` is unchecked; Signal OHLC source is shown as **Heikin…**; causal LTF intrabar arrays are checked.
- ATR percentile/shock entry gate is unchecked; displayed settings are lookback **240**, minimum percentile **15**, maximum **95**, reject a signal bar above **4× ATR**, shock Z-score trigger **2.5**, shock decay **8 bars**, and shock boost **1.35**.
- Require room to opposing structure is checked with minimum **0.8 ATR**. OHLCV-derived CVD proxy alignment is unchecked.
- Cyber Cycle is unchecked (alpha **0.07**). Permutation Entropy is unchecked (lookback **30**); amplitude-weighted PE is checked, ordered threshold **0.75**, TRC FDI upper bound **1.35**, TRC Hurst lower bound **0.52**.
- Composite Divergence Veto is checked: lookback **20**, adaptive lookback checked, sensitivity **0.75**, and minimum divergences to veto **2**.
- Higher-timeframe connections are **20 minutes, 1 hour, 4 hours, 1 day, and 1 week**; minimum bullish HTFs for the MTF vote is **5**.
- Adaptive Measurement Noise is unchecked; adaptive R blend **0.5**, KF process-noise base **0.05**. MAMA + FAMA are enabled; fast limit **0.5**, slow limit **0.05**.
- The visible time controls repeat clip 2: midday penalty 11:30–13:00 ET, FOMC blackout checked with 12:45–15:30 ET window, and CPI/NFP open block checked with 09:30–10:00 ET window.
- SMC agreement discount **0.9**, confirmation window **5 bars**. Trailing TP2 is unchecked; distance **2.5 ATR**, Kalman buffer **0.3 ATR**, tighten on LTF weakness checked, weak threshold **0.45**, tighten multiplier **0.7**.
- Arming window after RATE flip is unchecked; arming window **3 bars**, max chase **0.75 ATR**. Restricting entries to the visible **09:30–15:30 ET** window is unchecked. Pullback limit entry is unchecked; pullback depth **0.35 ATR**, wait **3 bars**, fallback to market if unfilled unchecked.

## Relevance to the current research

The screenshots show why the signal-source setting needs explicit treatment: this configuration selects Heikin Ashi for the signal OHLC and disables `Use Real OHLC for Calculations`. That can make a historical HA-chart result diverge from standard-OHLC execution. The current research candidate explicitly uses standard OHLC for entries and treats confirmed 10m/20m Heikin Ashi Supertrend as context; the screenshot's 20m/1h/4h/1D/1W vote is a separate, stricter context design and has not been proven better.

The recorded TP/SL values and active gate combinations are parameter candidates only. The recordings contain no entry/exit ledger, no sample size, and no evidence that any displayed setting meets the requested accuracy, PF, point capture, drawdown, or weekly trade count. Do not promote a screenshot configuration to Pine defaults without chronological, costed replay.

The current source [`PULSE_10m_researched_profile_v1.pine`](../pine/PULSE_10m_researched_profile_v1.pine) implements many of these controls, but its saved defaults differ in several visible places (for example TP1/TP2/SL, RATE ATR settings, HTF connections, FOMC window, adaptive threshold, and the real-OHLC source). Future experiments should take a full settings snapshot and record every enabled feature alongside the tested code revision.

## Attachment checksums

| Clip | SHA-256 |
|---|---|
| 1 | `18b03b9039a0e30f6f09806836e5d2a8e12b2d5f42cf9cdbbe5a9336d13b0428` |
| 2 | `97b85fd83699792d8244037bfafb957ec916ac488d1753dd3fc58b02c7473b94` |
| 3 | `d90dc53a601429194e1256fec14a71dc8ea96c5115c68a24e051b0b022fcbb54` |
