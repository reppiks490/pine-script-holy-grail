# NQ 1m EMA20 reclaim transfer — 2026-12-23

## Fixed entry

After the time-of-day and ATR-state gates failed to transfer, test a different confirmed 1m entry: candle closes cross back over EMA20, candle body agrees with direction, and confirmed 10m HA, 20m HA, and 60m standard Supertrends agree. Entries are RTH only, filled at the next 1m open with the common two-tick adverse slippage model. Target13, 100-point maximum initial risk, 480-minute cooldown, $2.50 commission per contract side, $20 per NQ point.

Two fixed stop references were replayed without selecting parameters on the later split:

- **EMA stop:** initial stop reference is EMA20 at the signal close; EMA20 trails while price stays on the trend side.
- **5-bar swing stop:** initial stop reference is the lowest low / highest high of the signal bar and previous four bars; EMA20 trails while price stays on the trend side.

The second case checks whether a stop beyond the pullback structure improves the EMA-stop case. Both were fully replayed; no saved trades were filtered after the fact.

## 2025 development results

Training uses the first 174 of 249 RTH sessions; later analysis uses the remaining 75 sessions.

| Stop | Split | Trades / wins | Win rate (Wilson 95%) | PF | Net | Trades per 5 sessions | Trade-close DD |
|---|---|---:|---:|---:|---:|---:|---:|
| EMA20 | Full | 232 / 77 | 33.19% (27.45–39.48%) | 0.992 | -$160 | 4.66 | $2,615 |
| EMA20 | Train | 159 / 57 | 35.85% (28.81–43.56%) | 1.142 | +$1,805 | 4.57 | $2,095 |
| EMA20 | Later | 73 / 20 | 27.40% (18.49–38.56%) | 0.722 | -$1,965 | 4.87 | $2,615 |
| 5-bar swing | Full | 232 / 121 | 52.16% (45.74–58.50%) | 1.133 | +$3,625 | 4.66 | $4,320 |
| 5-bar swing | Train | 159 / 90 | 56.60% (48.83–64.06%) | 1.466 | +$7,295 | 4.57 | $3,570 |
| 5-bar swing | Later | 73 / 31 | 42.47% (31.78–53.90%) | 0.683 | -$3,670 | 4.87 | $4,320 |

Both variants had at least three trades in each counted full 2025 ET week, but neither passed accuracy or PF in full, training, or later splits. The later transfer weakened sharply for both.

## 2026 cross-contract transfer

Across 225 disjoint sessions, the EMA-stop version scored 62/204 wins (30.39%, Wilson 95% 24.49–37.02%), PF0.662, -$8,070, and $8,965 trade-close drawdown. The 5-bar swing version scored 126/204 wins (61.76%, Wilson 95% 54.94–68.16%), PF0.947, -$1,800, and $5,855 drawdown. Both averaged 4.53 trades per five sessions. The NQU6 Q3 period had one full week below three trades; every other counted 2026 period met that weekly floor. Neither version passed the joint criteria in any 2026 contract window.

## Reproduction and limits

Run `python -B research/massive_nq_ema_reclaim_screen.py` with the standardized Massive 1m files under `/workspace/nq_validation_data`. The JSON includes per-contract results, chronological splits, weekly counts, costs, and source hashes. Raw market bars remain outside the repository.

The analogous 5m MNQ EMA20 pullback study had already been negative; this is a separate 1m NQ transfer check, not an untouched validation. Neither stop variant is promoted to Pine. Python OHLC replay does not establish TradingView compilation or native broker-emulator parity.
