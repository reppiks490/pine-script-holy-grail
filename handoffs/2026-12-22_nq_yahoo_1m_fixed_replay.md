# Frozen 20m-HA Supertrend lead: Yahoo NQ=F short holdout

## Result

I ran the fixed `1m Supertrend(14, 3.5)` entry profile with a causal `20m Heikin-Ashi Supertrend(14, 3.5)` direction gate, TP 20 points, initial risk cap 80 points, and 360-minute entry spacing. This is a separate recent Yahoo `NQ=F` source window, not a continuation of the user's September `NQ1!` tape, and the profile was not tuned on it.

The replay produced **5 winners out of 6 trades (83.33%)**, **PF 1.223**, **+$360 net** on one NQ contract, and **$1,615 maximum trade-close drawdown**. Five trades reached the 20-point target; one stopped for -$1,615. That single loss almost erased the five $395 net target wins. The profile did not reach a 90% win rate or demonstrate dependable weekly frequency.

## Fixed method and fills

- Standard 1-minute OHLC drives 1m Supertrend flips. A flip is confirmed at that bar's close and enters at the next 1m open.
- Rebuild standard 20-minute candles from the same 1m bars using UTC epoch-aligned 20-minute bins. Convert those bars to causal HA OHLC and calculate the 20m Supertrend with the same ATR length and factor. The most recent 20m direction is used only after its interval has closed and must agree with the entry direction.
- TP is 20 points from the actual entry fill. Initial stop is capped at 80 points and can be tighter at the Supertrend line. The 1m Supertrend trails from completed-bar state for the next bar.
- Trade only 09:30–16:00 America/New_York and flatten at the last observed RTH bar. At least 360 minutes must pass between entries. If a 1m OHLC bar touches both stop and target, the stop is assumed first.
- One NQ contract at $20 per point; $2.50 commission per side. Market entries and stop/flip/session-close exits receive two ticks (0.5 point) of adverse slippage. The resting TP limit has no exit slippage. The reported PF and PnL are after fees and the simulator's adverse fill treatment.
- Times below are 1-minute bar opening timestamps in ET. A bracket exit is an intrabar touch in that bar, so its exact fill time is not recoverable from 1-minute OHLC.

## Source and coverage

Yahoo Finance chart API, `NQ=F`, `1m`, `range=8d`; no login, paid data, or credentials. Saved completed minute-aligned rows: the local NQ=F 1m CSV (not committed here), 8,298 rows from 2026-12-14 05:00 UTC through 2026-12-22 06:42 UTC. CSV SHA-256: `0dfa8911343390c89ea82b1e904981b4f5118519ac6a9b878bfe61a7c30d9ed0`. Raw API response SHA-256: `6097e3b9f91a4029d936aa275401a85e83153c9b6896698e3507327515476557`. OHLC is quarter-point aligned with no duplicate timestamps or OHLC ordering errors. Yahoo's contract-roll construction is not established here.

The RTH sessions present are Dec 14, 15, 16, 17, 18, and 21, 2026. Dec 22 had only premarket bars at capture time, so it is not counted as a session. This yields five completed sessions in ISO week 51 and one completed session in week 52.

## Trade detail

| Side | Entry bar ET | Exit bar ET | Exit | Gross points | Net points | Net USD |
|---|---|---|---|---:|---:|---:|
| Short | Dec 14 09:59 | Dec 14 10:02 | Stop | -80.50 | -80.75 | -$1,615 |
| Long | Dec 15 10:24 | Dec 15 10:24 | TP 20 | +20.00 | +19.75 | +$395 |
| Long | Dec 16 10:06 | Dec 16 10:06 | TP 20 | +20.00 | +19.75 | +$395 |
| Long | Dec 17 12:42 | Dec 17 12:49 | TP 20 | +20.00 | +19.75 | +$395 |
| Long | Dec 18 10:23 | Dec 18 10:24 | TP 20 | +20.00 | +19.75 | +$395 |
| Short | Dec 21 11:16 | Dec 21 11:18 | TP 20 | +20.00 | +19.75 | +$395 |

## Calendar-week outcome

| ISO week | RTH sessions available | Trades / wins | Win rate | Net | Read |
|---|---:|---:|---:|---:|---|
| 2026-W51 (Dec 14–18) | 5 | 5 / 4 | 80.00% | -$35 | One large stop outweighed four targets. |
| 2026-W52 (Dec 21–22 capture) | 1 completed | 1 / 1 | 100.00% | +$395 | Only Monday had an RTH session; no weekly pace conclusion. |

Across the full six-session sample: 6 trades, 5 wins, 1 loss, net +$360, PF 1.223, expectancy +$60 per trade, and max trade-close drawdown $1,615. These two sparse calendar weeks do not establish a 3–4 trades/week pace or stable accuracy. The run's JSON and full timestamps are in [machine-readable replay](/research/nq_yahoo_1m_20mha_fixed_replay_2026-12-22.json).
