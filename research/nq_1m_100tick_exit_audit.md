# NQ bracket audit for the locked ICARUS 1m candidate

Contained 100-tick bars show price trading through **11 targets**. The one losing trade remains in the comparison. Its Sep 7 exit minute had no fully contained 100-tick bar, so the 1m stop stands. The partial replay changed **0 trades** at minute precision.

| Replay | Trades | Wins | Win rate | Profit factor | Net | Max closed-trade drawdown |
|---|---:|---:|---:|---:|---:|---:|
| 1m baseline | 12 | 11 | 91.67% | 12.414 | +$3,995 | $350 |
| Contained 100-tick bars with 1m fallback | 12 | 11 | 91.67% | 12.414 | +$3,995 | $350 |

Both runs cover the same whole minutes from **Sep 3, 2026 at 10:32 ET** through the last regular session on **Sep 21 at 16:00 ET**. There are 13 observed regular-session dates, including 11 full 390-minute sessions, Sep 3's partial overlap and Sep 7's shortened session. Sep 3's trade finished before the tick export began. Both runs retain earlier indicator and cooldown history.

## How much the 100-tick export establishes

- **23,158 of 27,917 starts** in the overlapping regular hours had another start inside the same minute. All stayed inside the corresponding 1m price range. Treating timestamps as closes instead produces 1,329 range violations.
- Grouping by start minute alone includes 1,488 bars outside their assigned minute's price range. We exclude the final start in each minute, which may cross into later minutes. The retained bars cover parts of 4,466 of 4,828 minutes, including 70 of 120 minutes with live brackets.
- **0 live minutes touched both levels.** The replay always assigns the stop first on a dual touch. When contained bars miss a trigger, 1m OHLC determines the exit. The Sep 7 stop at 10:38 ET was the only fallback.
- The 100-tick export contains OHLC aggregates. It lacks trade-by-trade NQ tape, so it cannot establish the first exact touch, queue position, slippage or a broker fill. With no dual touches, the unchanged result is a consistency check. These few trades were already used in research and provide no new out-of-sample evidence.

## Frozen rules and reproduction

Standard 1m Supertrend (ATR 14, factor 3.5) uses the prior completed native 20m Heikin Ashi direction at the signal bar's open. The grid helper also computes 10m and 60m context, which do not gate trades. Confirmed flips enter at the next regular-session open with at least 360 minutes between entries. The target is 20 points and the maximum initial stop distance is 80 points. The first bar uses the Pine-relative stop, then fill-based levels trail after each 1m close. Baseline trades matched the archived grid replay. No inputs were tuned.

One NQ contract at $20 per point costs $2.50 per side plus two 0.25-point ticks of adverse slippage on market and stop fills. Target limits fill at their specified price. Drawdown uses closed trades only. This Python comparison does not establish native TradingView parity.

Run `python -B nq_1m_100tick_exit_audit.py` in the workspace. The companion JSON records source hashes, exact time boundaries, daily coverage and aggregate metrics.
