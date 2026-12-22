# User Icarus screen recording review — 2026-12-22

## Source and coverage

Reviewed the three user-attached TradingView screen recordings, each 1170 × 2532 at about 60 fps. Their durations are 35.71 s, 16.34 s, and 18.89 s. The Video Understanding tool sampled the complete timelines at 0.25 frames per second (one frame every four seconds), including the final available frame. The audio track was not analyzed; these are settings screens, and the user said audio is not needed for these clips.

The app title visible in all clips is `THE PULSE OF ICARUS X AGENT…`. These clips show indicator inputs and in-progress edits, not executed trades or a backtest report. Several fields are actively being edited with the phone keyboard open, so a partially typed value is not treated as the saved final setting.

## Visible inputs

### Clip 1 — targets, RATE and cycle settings

- At 0–12 seconds, the visible TP/SL fields read TP1 **100 NQ points**, TP2 **150 NQ points**, and SL **50 NQ points**.
- Around 16–24 seconds, TP2 is being edited: the field is temporarily shown as `1`, and the phone keyboard suggestion shows `120`. The clip does not establish the final saved TP2 value.
- RATE inputs shown: ATR length **6**, ADX length **14**, ADX smoothing **10**, ATR fast **5**, ATR slow **35**, efficiency lookback **30**, minimum ATR multiple **2**, and maximum ATR multiple **5**.
- FDI length **30** and FDI EMA smoothing **5**. Cycle phase modifier is unchecked; cycle EMA smoothing is **5**.
- Market Profile Modifier is unchecked in the sampled frame; bin-size ATR divisor is **4**.

### Clip 2 — gate, session controls, display and Pulse panel

- Cooldown bars **3**; Daily Loss Breaker unchecked; max daily loss field **−$5,000**.
- SuperTrend line, entry signals, TP/SL levels, HUD table, and S/D zone boxes are checked. HUD position is **Top Right**. Regime background is unchecked.
- Confluence gate, adaptive vote weights, and adaptive threshold are checked. The manual minimum vote field begins at **7** but is partly covered by the screen edge.
- Bias weight **0.3**; Hour-Breach Timing Modifier unchecked.
- Midday handling is **Penalize**, **11:30–13:00 ET**.
- FOMC-Day Blackout is checked. The visible date field begins `2025-01-29,…`; the rest is clipped. Visible blackout window is **12:45–15:30 ET**.
- CPI/NFP-Day Open Block is checked. Its visible date field begins `2026-01-01…`; the rest is clipped. Visible open block is **09:30–10:00 ET**.
- TP1 share of position is shown as **70%**.
- Pulse display is enabled, position is bottom, confluence weight **0.8**, and component breakdown is enabled. Conviction-based size scaling is unchecked; minimum size multiplier **0.4**, conviction floor **0.35**, ceiling **0.85**.

### Clip 3 — data source, gates, higher-timeframe connections and exits

- `Use Real OHLC for Calculations` is unchecked. Signal OHLC source shows **Heikin Ashi**. Causal LTF intrabar arrays are checked.
- ATR percentile/shock entry gate is unchecked; its displayed settings are lookback **240**, minimum percentile **15**, maximum **95**, and reject a signal bar above **4× ATR**.
- Require room to opposing structure is checked with a minimum of **0.8 ATR**. OHLCV-derived CVD proxy alignment is unchecked.
- Composite Divergence Veto is checked: lookback **20**, adaptive lookback checked, sensitivity **0.75**, and minimum divergences to veto **2**.
- Higher-timeframe connections are **20 minutes, 1 hour, 4 hours, 1 day, and 1 week**; minimum bullish HTFs for the MTF vote is **5**.
- The visible time controls match clip 2: midday penalty 11:30–13:00 ET, FOMC blackout checked, and CPI/NFP open block checked.
- SMC agreement discount **0.9**, confirmation window **5 bars**.
- Trailing TP2 is unchecked; trail distance **2.5 ATR**, Kalman buffer **0.3 ATR**, tighten on LTF weakness checked, LTF weak threshold **0.45**, tighten multiplier **0.7**.
- Arming window after RATE flip is unchecked; arming window field **3 bars**, maximum chase **0.75 ATR**.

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
