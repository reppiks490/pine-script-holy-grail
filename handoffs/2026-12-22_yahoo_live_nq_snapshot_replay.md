# Public Yahoo NQ snapshot replay — 2026-12-22

## Snapshot

At 2026-12-22 15:27 UTC (10:27 ET), the public Yahoo Finance `NQ=F` 1-minute chart endpoint returned bars through **10:22:31 ET**, about five minutes behind the wall clock. The final returned bar was flat at 27,816.00 OHLC. This is a public continuous-front-contract proxy; it is not the user's TradingView `NQ1!` feed or an exchange real-time execution feed.

The retrieved 8-day series contains 8,819 rows. Local CSV SHA-256: `8a3e40bd0bc22f1e0fb0f7aa34071db80ac5b92319b533256d51b0919bc0d9aa`. Raw data is kept locally at `/workspace/nq_yahoo_NQF_1m_live_asof_2026-12-22.csv`.

## Frozen candidate replay

No inputs were tuned. The replay uses the saved 1m regular-OHLC Supertrend(14, 3.5) flip, last completed 20m Heikin-Ashi Supertrend(14, 3.5) direction gate, 20-point TP, 80-point risk cap, 360-minute spacing, RTH entries, session flattening, two adverse ticks on market-side fills, $2.50 commission per side, and stop-first same-bar collision handling.

| NQ=F sample through returned bar | Trades | Wins | Win rate | PF | Net | Max trade-close DD |
|---|---:|---:|---:|---:|---:|---:|
| Full 8-day capture | 7 | 6 | 85.71% | 1.467 | +$755 | $1,615 |
| 2026-W51, five observed RTH sessions | 5 | 4 | 80.00% | — | -$35 | — |
| 2026-W52, two observed RTH sessions | 2 | 2 | 100.00% | — | +$790 | — |

The latest simulated entry is a short at 09:31 ET on Dec 22; the 20-point target is touched in that minute in the OHLC model. Because the source ended at 10:22 ET and is delayed/possibly stale, this is a historical replay diagnostic, not a live execution signal.

## Interpretation

This small recent source snapshot did not pass the user's 92% accuracy or PF≥2.1 targets, and the week with five trades was net slightly negative because one 80-point-cap loss outweighed four target wins. The seven-trade result has wide uncertainty and does not demonstrate a stable 3-trades/week rate. The prior NQ1! sample and this Yahoo NQ=F snapshot are separate feeds and contract constructions; combining them into one performance claim would conceal that distinction.

Machine-readable metrics and trade rows: `/workspace/nq_yahoo_live_snapshot_replay_2026-12-22.json`.
