# NQ transaction replay and one-minute execution audit

**A one-minute bar can misclassify the exit.** With no added delay and a 30-minute cap, both levels were reached in the first exit minute for 10 probes. The transaction sequence put the target first in 7 of those cases. A 500 ms delay changed the entry price for 287 of 360 minutes.

These are overlapping probes on a single development day. They measure execution assumptions. They cannot establish a strategy’s win rate, profit factor, drawdown or forward edge.

## Design

On 2026-08-24, test both sides at every minute from 09:30 through 15:29 ET. Each holding-period and delay combination has 360 minutes × 2 directions × 4 targets (13, 20, 50, 100 points) × 3 stops (20, 40, 80 points) = 8,640 probes. No position or spacing filter applies.

Use the first transaction at or after the signal plus the stated entry delay. Order prints by UTC event nanoseconds then source row. Brackets activate after the entry print. Rebuild the first minute using only the eligible suffix, excluding prices before a delayed entry.

One NQ contract uses $20 per point and $5 per 0.25-point tick. Market entries, stops and timed exits incur two adverse ticks. Charge $2.50 per side. Targets and stops are measured from the slipped entry. The main limit model fills at the target only after one tick of penetration. The sensitivity permits a touch.

The tick stop uses the first crossing price. Minute OHLC uses the worse of the stop and the minute open. Both then incur stop slippage. The OHLC comparison uses stop first on same-minute ties.

The 30- and 60-minute caps run from the scheduled signal, ending no later than 16:00 ET. Cancel the bracket at the deadline and exit on the first print at or after it. Only entry latency varies. Net positive means above zero after all costs, with scratches counted as nonpositive.

## Entry delay

The baseline takes the first available transaction at or after the scheduled minute. The move is the absolute difference from this baseline, counted once per minute across both directions. Wait measures the additional time from simulated order arrival to the first available print. Percentiles use the nearest-rank method.

| Delay (ms) | Changed prices / minutes | P50 move (ticks) | P95 move (ticks) | P50 wait (ms) | P95 wait (ms) |
|---:|---:|---:|---:|---:|---:|
| 0 | 0/360 | 0 | 0 | 40.62 | 523.98 |
| 100 | 202/360 | 1 | 5 | 68.68 | 512.51 |
| 250 | 268/360 | 1 | 7 | 80.11 | 614.95 |
| 500 | 287/360 | 2 | 8 | 86.39 | 576.51 |

## Exit ordering and price sensitivity

The main comparison requires one tick of target penetration in both models. A collision means both levels qualified within the first exit minute. The OHLC model assigns every collision to the stop. Different stop prices count cases where both models stopped out but the transaction crossed the stop at a different price.

| Cap (min) | Delay (ms) | Collisions | Target first in collision | Different stop prices | Exit reason changed vs 0 ms | Net positive status changed vs 0 ms |
|---:|---:|---:|---:|---:|---:|---:|
| 30 | 0 | 10 | 7 | 301 | 0 | 0 |
| 30 | 100 | 10 | 6 | 298 | 39 | 24 |
| 30 | 250 | 11 | 7 | 293 | 68 | 50 |
| 30 | 500 | 11 | 7 | 251 | 83 | 72 |
| 60 | 0 | 10 | 7 | 328 | 0 | 0 |
| 60 | 100 | 10 | 6 | 335 | 36 | 35 |
| 60 | 250 | 11 | 7 | 330 | 66 | 54 |
| 60 | 500 | 11 | 7 | 277 | 87 | 78 |

## Target touch and deadline sensitivity

The last two columns count touch-only target fills that became stops or timed exits when penetration was required. The prior close comparison uses the last print before the deadline, with identical slippage.

| Cap (min) | Delay (ms) | Targets | Stops | Timed | Timed price differs from prior close | Touch → stop | Touch → timed |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 0 | 3429 | 2760 | 2451 | 1997 | 14 | 17 |
| 30 | 100 | 3430 | 2772 | 2438 | 1985 | 12 | 14 |
| 30 | 250 | 3431 | 2769 | 2440 | 1989 | 13 | 9 |
| 30 | 500 | 3432 | 2770 | 2438 | 1986 | 20 | 16 |
| 60 | 0 | 4072 | 3392 | 1176 | 1005 | 16 | 8 |
| 60 | 100 | 4063 | 3403 | 1174 | 1001 | 13 | 5 |
| 60 | 250 | 4061 | 3407 | 1172 | 1000 | 15 | 9 |
| 60 | 500 | 4051 | 3410 | 1179 | 1003 | 24 | 14 |

For 29 of the 360 entry minutes, the 60-minute horizon ends early at 16:00 ET. With no added delay, 171 timed exits used the first print 23.299 microseconds after that boundary. This relies on continued futures trading past the RTH window.

## Source and reproduction

The [NQU6 source](https://www.kaggle.com/datasets/fqdavv36xw6738/cme-nq-futures-order-book-mbo-1-day) contains 368,559 transactions for one contract. Reaggregation matched all 1,380 supplied minute bars on OHLC and volume. Of 266,864 RTH transactions, 28,086 shared their timestamp with the previous RTH transaction. Exchange time and source order resolve ties. Transaction prices alone cannot establish queue priority, actual available size, latency or broker fills. The source terms restrict redistribution. Keep the inputs local.

Run from the repository root with the prepared CSVs and manifest.

```sh
python -B -m unittest discover -s research -p 'test_tick_execution_audit.py'
python -B research/tick_execution_audit.py --data-dir ../nq-public-research/mbo_0824
```

The [JSON](../research/tick_execution_audit.json) stores input and runner hashes, plus breakdowns by side and bracket. For subsequent signals, pass an ordered `Tape` of UTC event nanoseconds and integer NQ ticks to [`Window`](../research/tick_execution_audit.py). Call `tick_fill` with a fixed deadline, side, target and stop. The calling portfolio must enforce session eligibility, position state, cooldowns and contract changes.
