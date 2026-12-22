# Frozen 1m candidate replay on refreshed Yahoo NQ — 2026-12-22

## Result

I replayed the saved Free-plan candidate defaults on `/workspace/nq_yahoo_NQF_1m_2026-12-22_refresh.csv` without tuning. The profile is standard 1m Supertrend(14, 3.5) flip entries, confirmed 20m Heikin-Ashi Supertrend(14, 3.5) direction gate, 20-point target, 80-point maximum initial risk, and 360-minute entry spacing.

The refreshed snapshot produced **5 wins out of 6 trades (83.33%)**, **PF 1.223**, **+$360 net**, and **$1,615 maximum trade-close drawdown**. The winning trades netted $395 each; one stop lost $1,615. The 5-day week had five trades, four wins (80%) and −$35 net. The following week contains just one completed RTH session, so its single winning trade does not establish weekly frequency.

This replay does not meet the requested accuracy or profit-quality targets. The sample contains one complete five-session week and is far too small to support a long-run estimate.

## Snapshot comparison

The refreshed file has 8,355 rows from 2026-12-14 05:00 UTC through 2026-12-22 07:39 UTC. It contains six complete RTH sessions, each with 390 one-minute bars: Dec 14–18 and Dec 21. Dec 22 has only premarket bars.

Compared with the prior snapshot, the refresh adds 57 later bars. All 8,298 overlapping timestamps have identical OHLC values. The exact replayed trade details and all metrics are unchanged. The new rows arrive after the last completed RTH session and do not add an RTH validation session.

The CSV has no duplicate or non-monotone timestamps, no OHLC ordering violations, and no off-quarter-point values. SHA-256: `d5eb4179ef02a0c9748efb080b42d3d3fbec17538cd15f63f89159d09f4afc45`.

## Trades

| Side | Entry ET | Exit ET | Exit | Net USD |
|---|---|---|---|---:|
| Short | Dec 14 09:59 | Dec 14 10:02 | Stop | -1,615 |
| Long | Dec 15 10:24 | Dec 15 10:24 | TP20 | +395 |
| Long | Dec 16 10:06 | Dec 16 10:06 | TP20 | +395 |
| Long | Dec 17 12:42 | Dec 17 12:49 | TP20 | +395 |
| Long | Dec 18 10:23 | Dec 18 10:24 | TP20 | +395 |
| Short | Dec 21 11:16 | Dec 21 11:18 | TP20 | +395 |

## Method and limits

- Entries occur at the next regular 1m open after a confirmed flip, with two ticks of adverse market slippage. Commission is $2.50 per side and point value is $20.
- The 20m HA series is reconstructed from the 1m OHLC data using UTC-epoch-aligned 20m buckets. Only completed 20m values are applied to a 1m signal bar.
- Targets are resting limits. Same-minute stop/target conflicts are scored stop-first. Market and stop exits receive two ticks of adverse slippage.
- Python fills are not TradingView broker-emulator parity. In particular, the first-entry bar uses a relative protective bracket in Pine and its stop ticks can differ from the simplified absolute-stop model in this replay. One-minute OHLC cannot show exact intrabar touch order.
- Yahoo NQ=F contract and continuous-roll construction are unverified. Recent NQ=F data is not a substitute for a long NQ futures tape.

Re-run with `python -B /workspace/nq_yahoo_refresh_frozen_replay.py`. Full source hashes, diagnostics, trades, weekly counts, and prior-snapshot replay are in `/workspace/nq_yahoo_refresh_frozen_replay_2026-12-22.json`.
