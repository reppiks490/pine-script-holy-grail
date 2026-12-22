# Frozen Globex-direction filter: Yahoo NQ=F replay

## Result

Applied the previously specified `globex_net_direction_agrees` filter to the same completed Yahoo `NQ=F` 1-minute CSV used for the fixed 20m-HA lead replay. The filter and all trading inputs remained frozen. The filter requires the direction from the previous 18:00 ET Globex open to the 08:30 ET close to agree with the 1-minute signal, in addition to the existing 20m-HA gate. A neutral or missing direction blocks entries and reversals; an opposite 1-minute flip can still exit an open position.

The replay took **3 RTH trades, all 3 winners**, with **+$1,185 net**. Profit factor is undefined because there were no losing trades; maximum trade-close drawdown was $0. The three trades were all 20-point target exits. This result covers only three trades on three complete Globex-context sessions. The exact-open rule found complete context on just 3 of the 6 observed RTH sessions; it blocked the other three sessions because Yahoo lacked the exact 18:00 ET opening bar (Dec 14 also predates the saved range). The apparent 100% result is therefore sparse and does not establish weekly accuracy or frequency.

## Frozen setup and execution

- Standard 1m OHLC Supertrend(ATR 14, factor 3.5) flips enter at the next RTH 1m open.
- The 20m-HA Supertrend(ATR 14, factor 3.5) direction must agree. As in the preceding Yahoo replay, 20m standard candles are rebuilt from the same 1m data in UTC-aligned 20-minute bins, converted to causal Heikin-Ashi, and used only after each 20m interval closes.
- The additional gate is `sign(08:30 close − prior date 18:00 open)` and must match the entry direction. The feature is unavailable unless both the exact 18:00 ET starting bar and exact 08:29 ET final bar are present.
- TP 20 points; initial risk cap 80 points; 360-minute minimum spacing. 1m Supertrend trails from completed bars. Trade RTH 09:30–16:00 ET, flatten at the last observed RTH bar, and resolve a stop/target touch in one 1m bar stop-first.
- One NQ contract, $20/point, $2.50 commission per side. Market entries and stop/flip/session-close exits receive two ticks adverse slippage. TP is a resting limit at target with no exit slippage.
- Listed times are the 1m bar opening timestamps in ET. Target/stop timestamps indicate the bar in which the touch occurred, not the exact intrabar fill time.

## Source and context coverage

Yahoo Finance Chart API, `NQ=F`, 1m, `range=8d`; no credentials or paid data. The exact raw CSV remains in the local research workspace and is not committed to this public repository., with 8,298 rows from Dec 14 05:00 UTC to Dec 22 06:42 UTC. SHA-256: `0dfa8911343390c89ea82b1e904981b4f5118519ac6a9b878bfe61a7c30d9ed0`. OHLC is quarter-point aligned, with no duplicates or OHLC ordering errors. Yahoo's contract identity/roll methodology is not independently verified; this is a separate recent sample from the user's September `NQ1!` tape.

| RTH session ET | Exact Globex context | Direction | Trades |
|---|---|---:|---:|
| Dec 14 | Missing exact prior 18:00 start; range begins at 00:00 ET | unavailable | 0 |
| Dec 15 | Complete 18:00–08:30 | +1 | 1 |
| Dec 16 | Complete 18:00–08:30 | +1 | 1 |
| Dec 17 | Complete 18:00–08:30 | +1 | 1 |
| Dec 18 | Missing exact 18:00 start | unavailable | 0 |
| Dec 21 | Missing exact Sunday 18:00 start | unavailable | 0 |

## Trade detail

| Side | Entry bar ET | Exit bar ET | Exit | Gross points | Net points | Net USD |
|---|---|---|---|---:|---:|---:|
| Long | Dec 15 10:24 | Dec 15 10:24 | TP 20 | +20.00 | +19.75 | +$395 |
| Long | Dec 16 10:06 | Dec 16 10:06 | TP 20 | +20.00 | +19.75 | +$395 |
| Long | Dec 17 12:42 | Dec 17 12:49 | TP 20 | +20.00 | +19.75 | +$395 |

## Calendar weeks

| ISO week | RTH sessions in capture | Trades / wins | Win rate | Net | Notes |
|---|---:|---:|---:|---:|---|
| 2026-W51 (Dec 14–18) | 5 | 3 / 3 | 100% | +$1,185 | Three sessions had complete exact Globex context; two were blocked for missing start bars. |
| 2026-W52 (Dec 21–22 capture) | 1 completed | 0 / 0 | n/a | $0 | Dec 21 context lacked the exact 18:00 start; Dec 22 had premarket only at capture. |

The rule produced 2.5 trades per five observed sessions, but this is not a stable weekly rate estimate. The prior unfiltered replay on this exact source had 6 trades, 5 wins, PF 1.223, +$360, and $1,615 close drawdown. The filter withheld the Dec 14 stop, but it also blocked Dec 18 and Dec 21 when the feature could not be computed under its predeclared exact-boundary rule.

See the [machine-readable replay](/research/nq_yahoo_1m_globex_filter_replay_2026-12-22.json). The filter definition came from the earlier local context ablation; it was not tuned against the December Yahoo bars, but its prior development-sample history and this tiny eligible sample limit what can be inferred.
