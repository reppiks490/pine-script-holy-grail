# Original Mobius reversal script audit

Read-only audit of the user's pasted indicator and a default-only diagnostic on the supplied NQ 1m tape. The source indicator was pasted into chat; it is not a repository file.

## Sources inspected

The user's `Reversal + Mobius S/D Confluence v4.0` source is present in the conversation. The attached `att.Dkpn5RF...txt` is a different, much larger PULSE/ICARUS v4 strategy; `1-1.html` is an X page. This audit therefore refers to the pasted Mobius source.

Current Free-plan candidate reviewed: `pine/icarus_free_1m_supertrend_candidate.pine`, SHA-256 `5269fbd2de0d12ef8121fc7da9d8ca6ba3afb3ed7699f63ae9001148d110c0d1`.

Exploratory tape (kept outside this public repository): user's `NQ1!_1_3.csv`, SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`, 22,068 standard-OHLC one-minute bars from 2026-08-30 22:00 UTC through 2026-09-22 01:47 UTC, covering 16 observed RTH dates. No Yahoo data or other tape was used.

## What the Mobius source actually signals

- Confirmed local pivots use `ta.pivothigh/low(..., N, N)`, default `N=2`. The extreme becomes knowable only two bars later. The default “Confirmation Bar (Realistic)” entry uses the confirmation bar's close and begins exit scanning on the following bar. A pivot label is drawn back on the pivot bar, so its historical location is not its decision/entry time.
- “Pivot Close (Study)” enters at `close[N]` with `ATR[N]` while the pivot is only confirmed N bars later. It ignores the intervening confirmation window, so it is lookback-only and can report an unattainable entry/path.
- The S/D zones are rolling-extreme constructs, not classic pivot zones. With defaults, five-bar higher-high/higher-low or lower-low/lower-high tests start/refresh the latest supply/demand extreme. Width uses a rounded 5-bar simple average of true range times 0.7 ATR; the A+ proximity tolerance is 0.25 of that rounded SMA-TR value. `input_aplusOnly` is off by default.
- The A+ confluence test compares a just-confirmed pivot's price (two bars back) with the latest zone after the confirmation bar's zone update. It does not look forward for the signal, but it can grade a pivot against a zone first created/ratcheted after the pivot itself. Historical labels are drawn back at the pivot while zone drawings only show the latest zone on the last bar. This can make the chart look as if a historical zone caused the label when the signal was actually judged later. A test should compare “zone as known at pivot” against “zone as known at confirmation”; both must keep the signal timestamp at confirmation.
- Rollover lines, EMA bar colors, LRC, relative volume, volatility, and dashboard bias are display/context only. They do not filter entry signals in the pasted code. There is no `strategy.*`, partial-exit order, equity curve, drawdown, profit-factor, Sharpe/Sortino, or win-rate ledger in this indicator.

## Material trade-state/accounting flaws

1. Every new pivot signal rewrites the single `inTrade`, entry, stop/targets, flags, and start-bar variables, even when an earlier trade remains open. It deletes the old drawings but never closes/accounts for the old state. Alerts can therefore stack signals while the plotted trade record silently drops the prior trade. Any win rate derived from this state is not a valid portfolio/trade ledger.
2. TP1 and TP2 only set flags/alerts and update the stop; neither books a partial. The only positive terminal event is TP3. A TP1 or TP2 followed by a stop is not automatically a realized win, despite the displayed checkmarks.
3. Some same-bar paths are directionally optimistic/ambiguous from OHLC. Before TP1, stop-first is explicitly conservative. Once TP1 is touched, code moves the stop to entry before checking the same candle's opposite extreme, which assumes TP1 came first. After TP2, it uses the same candle high/low to ratchet the trail and then tests that bar's other extreme. TP3 is checked before the working stop, so a candle hitting both is recorded as TP3. One-minute OHLC cannot establish these sequences without lower-timeframe/tick data.
4. Default confirmation-close entry is not guaranteed executable after an alert fired at the confirmed bar close. A next-bar-open fill model is safer for testing. Source does not model commissions, slippage, limit queue priority, gaps, or position size.
5. `longInZone`/`shortInZone` are graded filters, not guarantees of reaction. The zone formulas can be worth testing, but “A+” is a label defined by the script, not an empirical accuracy class.

## Difference from the current Free candidate

The current Pine file is a `strategy`, not this indicator. It uses confirmed 1m Supertrend flips on standard OHLC, a selector for confirmed 10m/20m HA and 60m standard direction, next-tick/next-open market entries, a capped initial stop, fixed target, completed-bar trailing, cooldown, and RTH close handling. It requests the 1m source from an explicit extended-session ticker. Its HTF `[1]` + `lookahead_on` construction is the standard confirmed-HTF pattern; no obvious source-level HTF lookahead leak was found. This is a different signal family: none of the Mobius pivot/zone A+ logic is currently in the candidate.

The candidate has real `strategy.*` accounting unlike the indicator, but it is still OHLC-emulator-based. No Pine compile, TradingView strategy-emulator parity, tick-sequence verification, or broker fill validation was available in this audit. Same-minute stop/target ordering and gaps therefore remain unverified.

## One default-only exploratory replay on the 16-session NQ tape

I reproduced the pasted Mobius defaults on standard 1m OHLC: `N=2`, trend period 5, risk multiplier 0.7, proximity 0.25, ATR(5), SL=1 ATR, TP1/2/3=1.5/2.5/4 ATR, break-even after TP1 and 1 ATR trail after TP2. This was one diagnostic pass, not a parameter sweep or candidate tuning. Pivot plateaus were excluded when the five-bar extreme was tied because exact Pine tie handling was not independently verified. Zone calculations followed the pasted logic. RTH means weekdays 09:30–16:00 ET.

- Approximate pivot signal events: **5,420** total, including **1,519** in RTH (about 95 per observed RTH date); **2,136** were A+ by the source's zone rule, including **673** in RTH (about 42 per date).
- The source-like single-state lifecycle accepted all 5,420 events, but **3,338** live tracked records were overwritten by a later signal; among recorded terminal outcomes there were **41 TP3 exits**, **2,040 stop exits**, and one still open at tape end. In A+-only mode: 2,136 accepted, 543 overwritten, 22 TP3 exits, 1,570 stop exits, one open.
- These are not “accuracy” results: stop exits can occur after TP1/TP2 and may be breakeven or trailing-profit events; the source lacks actual PnL/partial-fill accounting. This replay also does not prove exact Pine pivot tie semantics, intrabar ordering, fills/costs, or live generalization. Its clear diagnostic is that default N=2 on standard NQ 1m creates very high alert volume and extensive state overwrites, inconsistent with a clean 2–3 trades/week ledger unless a separately validated gating/position policy is added.

## Concrete next experiments

1. Port only the A+ zone-distance condition into the strategy/research runner as a predeclared categorical filter, with all entries still timestamped at pivot confirmation and filled next bar. Keep the 20m HA candidate gate and a no-zone baseline; measure both signal counts and net trade outcomes on a walk-forward split. Do not call A+ accurate from its name.
2. Re-run the same test with zones snapshotted at the pivot bar versus current confirmation bar. This directly tests the zone-time alignment issue without parameter mining.
3. Specify one trade ledger before assessing hit rate: no overlapping position/state overwrite; define whether TP1/TP2 actually reduce size, what constitutes a win, fees/slippage, and conservative same-bar ambiguity. For 1m data, use 1-second/tick trades only to resolve touch order; OHLC alone cannot prove top/bottom-tick fills.
4. Treat the 16-session NQ tape only as a code-path/signal-volume diagnostic. It is too short and same-sample-exploratory to establish long-run accuracy or risk ratios.
