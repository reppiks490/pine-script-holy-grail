# Six-stock BATS breadth replay audit

This is a short-sample replay of the specified rule, not a claim of durable edge.

## Data and timing

- NQ 1m: `/workspace/user_nq_chart_exports/NQ1!_1_3.csv`, 22,068 bars, 2026-08-30T22:00:00+00:00 to 2026-09-22T01:47:00+00:00.
- RTH sample: 16 sessions, 2026-08-31–2026-09-14 train and 2026-09-15–2026-09-21 holdout.
- Stock bar times below are UTC bar-open timestamps. Momentum is sign(close minus prior close) from the latest completed 5m bar at the NQ 1m signal close; no freshness cutoff is used.

| Symbol | Rows | First 5m open UTC | Last 5m open UTC | CSV SHA256 |
|---|---:|---|---|---|
| AAPL | 40,322 | 2024-08-26T13:30:00+00:00 | 2026-09-22T15:05:00+00:00 | `2c1f4bb770152c88d093cd7f9351c6d3e7c24f48dabe6c1729ce102cee49a797` |
| MSFT | 40,321 | 2024-08-26T13:30:00+00:00 | 2026-09-22T15:00:00+00:00 | `e222380c01e4dab3e9158a7781751592819806dc144e4f24fcef6dcbdbdf6763` |
| GOOGL | 40,323 | 2024-08-26T13:30:00+00:00 | 2026-09-22T15:10:00+00:00 | `3e0e339409e1a4e906605dc560e89ffae32f90e08d383173cad2eb6c6d2fa36b` |
| TSLA | 40,323 | 2024-08-26T13:30:00+00:00 | 2026-09-22T15:10:00+00:00 | `6e35ee7f0b0827a44cb8068aa440e8b45bb46aa6e48e2d4464d9302ceb998e43` |
| INTC | 40,324 | 2024-08-26T13:30:00+00:00 | 2026-09-22T15:15:00+00:00 | `53c3bbe47100382db0dcce6852561e652f025f113d8e9f22e946df544362b755` |
| AMD | 40,311 | 2025-11-17T09:00:00+00:00 | 2026-09-22T15:40:00+00:00 | `9d8239beb20c4a41c63b8d6a27bbbf3cd5f3c764cd83b162d0b2e25554d32b2e` |

- NQ: regular 1m Supertrend flip, previous-confirmed standard 60m gate, next RTH 1m open. Breadth gates new entries and reversals; any opposite NQ flip still closes an open trade.
- Exits: target 13 points, initial risk cap 80 points with active Supertrend stop, 360-minute (six-hour) cooldown, one NQ contract, $2.50 commission per side, two ticks adverse market-side slippage. Intrabar 1m stop/target conflicts resolve stop first.
- 581 base flips were evaluated. Qualifying flips before cooldown/position rules: 3-of-6 = 172 (142 train, 30 holdout); 4-of-6 = 100 (85 train, 15 holdout). Max realized entries on any RTH day: 2 and 1 respectively.
- At base flips, the oldest of the six latest completed stock bars had median age 9.58h, 95th-percentile age 67.52h, and maximum age 89.48h. NQ had 09:30–12:59 ET bars on 2026-09-07 while the stock exports had no holiday bars, so Sep 8 premarket stock states carry Friday closes.

## Results

| Breadth | Split | Trades | Wins | Win rate (Wilson 95%) | PF | Net USD | Max close-to-close DD USD | Trades / 5 sessions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3-of-6 | train | 12 | 9 | 75.0% (46.8–91.1%) | 0.941 | -145.00 | 1890.00 | 5.45 |
| 3-of-6 | holdout | 5 | 5 | 100.0% (56.6–100.0%) | n/a | 1275.00 | 0.00 | 5.00 |
| 3-of-6 | all | 17 | 14 | 82.4% (59.0–93.8%) | 1.463 | 1130.00 | 1890.00 | 5.31 |
| 4-of-6 | train | 10 | 6 | 60.0% (31.3–83.2%) | 0.544 | -1280.00 | 2300.00 | 4.55 |
| 4-of-6 | holdout | 5 | 5 | 100.0% (56.6–100.0%) | n/a | 1275.00 | 0.00 | 5.00 |
| 4-of-6 | all | 15 | 11 | 73.3% (48.0–89.1%) | 0.998 | -5.00 | 2300.00 | 4.69 |

## Calendar-week counts

- 3-of-6 train: 6/5/1 trades across observed calendar-week bins.
- 3-of-6 holdout: 4/1 trades across observed calendar-week bins.
- 4-of-6 train: 4/5/1 trades across observed calendar-week bins.
- 4-of-6 holdout: 4/1 trades across observed calendar-week bins.

## Interpretation limits

- The holdout is only five observed NQ sessions and may already have been inspected during the prior threshold search. Treat it as a reused development holdout if so.
- Calendar-week bins at the train/holdout boundary contain partial weeks; 5 trades per five sessions does not mean every observed calendar-week bin reached three trades.
- The six-stock universe and 3/4 thresholds are selected choices. Breadth may be stale across the overnight closure; exact staleness summaries are in the JSON.
- Each threshold has only 5 holdout trades; 5/5 wins yields a Wilson 95% interval of 56.6%–100%, so it is weak evidence for high accuracy.
- Results are a causal bar replay under the stated convention, not live execution evidence. They do not establish the user's desired long-run win rate, weekly count, PF, or drawdown.
- `eligible_base_flip_events` counts qualifying NQ flips before cooldown/position state; trade counts are the actual simulator outcomes.

Reproduce with: `python /workspace/nq_1m_bats_breadth_audit.py`. The script verifies pinned archive and CSV member hashes; raw bars remain outside `/workspace`.
