# NQH7 post-roll 1-minute stress — 2026-12-23

## Scope

Check the frozen Pine candidate after the front-month switch from NQZ6 to NQH7. The screen uses the saved 20m HA gate, TP20, risk cap80, and 360-minute cooldown. It does not change defaults.

## Data and execution

- Provider: Massive futures aggregates, `/futures/v1/aggs/NQH7`, resolution `1min`.
- Query window: `window_start >= 2026-12-12` and `< 2026-12-23`; returned session_end_dates 2026-12-14 through 2026-12-22.
- Local raw file outside the repository: `/workspace/nq_validation_data/nqh7_postroll_1m_2026-12-14_to_2026-12-23.csv`.
- Rows: 9,329; duplicate timestamps: 0; median gap: 60 seconds; maximum gap: 176,460 seconds (weekend).
- The Dec 22 session ends at 11:28 ET in this export. Exclude its 1,049 bars from completed-session metrics; the 8,280 eligible bars cover six complete RTH dates (Dec 14–18 and Dec 21).
- File SHA-256: `3d5bd69985a650d335ce1edab74437e877a648cdce16afdb9905e3d6e7ecf420`.
- Costs: two ticks adverse slippage on market/stop fills, $2.50 commission per side, $20 per NQ point.

## Results

| Window | RTH sessions | Trades / wins | Win rate | PF | Net | Trade-close DD |
|---|---:|---:|---:|---:|---:|---:|
| Full, complete sessions only | 6 | 6 / 5 | 83.33% | 1.223 | +$360 | $1,615 |
| First 70% split | 4 | 4 / 3 | 75.00% | 0.734 | -$430 | $1,615 |
| Later split | 2 | 2 / 2 | 100.00% | undefined | +$790 | $0 |

The complete ET week of Dec 14 had five trades. The Dec 21 week had one complete RTH session and one partial session, so it is excluded from the weekly minimum. Six trades do not support the 92% accuracy threshold or any long-run claim. The six-session aggregate metrics equal the saved Yahoo NQ=F sample, but the trade ledgers differ on three of six trades, including a direction/time difference on Dec 15 and a price-basis difference on Dec 14. Treat this as a post-roll feed stress comparison, not fill parity or an untouched temporal holdout.

## Reproduction

Run `python -B research/massive_nq_front_month_1m_stress.py --csv /workspace/nq_validation_data/nqh7_postroll_1m_2026-12-14_to_2026-12-23.csv --ticker NQH7 --start-session 2026-12-14 --end-session 2026-12-21 --out /workspace/nq_validation_data/nqh7_postroll_stress.json`.

Raw NQ bars remain outside this repository. TradingView compilation, native broker-emulator parity, and an untouched final holdout remain open.
