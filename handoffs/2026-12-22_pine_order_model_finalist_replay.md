# Pine-order-model replay of the saved Free-plan finalist

## Frozen profile

This replay applies the saved `pine/icarus_free_1m_supertrend_candidate.pine` defaults to the user's standard NQ 1-minute OHLC tape: Supertrend(14, 3.5), confirmed 20-minute Heikin Ashi direction gate, 20-point fixed target, 80-point initial risk cap, 360-minute spacing, one contract, $2.50 commission per side, and two ticks of market/stop slippage. The Pine early-close schedule entry for 2026-09-07 13:00 ET is included.

The simulator is separate from the legacy grid engine and follows source order timing: queued next-available-open market fills, the one-minute close buffer, signal-close cooldown, signal-relative entry-bar bracket, fill-based later bracket, and same-bar close/re-entry suppression. Python stop-first OHLC collision handling is conservative and is not asserted to match TradingView's broker emulator.

## Main RTH-chart replay

The source tape has 16 observed RTH sessions, 2026-08-31 through 2026-09-21. The split is 11 training sessions through 2026-09-14 and 5 later development sessions beginning 2026-09-15. The later period was already used by the 14,400-combination screen.

| Window | Trades / wins | Win rate | Wilson 95% interval | Trades / 5 sessions | PF | Net | Trade-close DD | Daily-close DD | Sharpe | Sortino | Calmar | Complete weeks ≥3 / complete 5-session weeks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 16 / 15 | 93.75% | 71.7–98.9% | 5.00 | 16.929 | $5,575 | $350 | $350 | 29.60 | 62.87 | 393.36 | 3 / 3 |
| Train | 11 / 10 | 90.91% | 62.3–98.4% | 5.00 | 11.286 | $3,600 | $350 | $350 | 23.17 | 49.43 | 363.74 | 2 / 2 |
| Later development | 5 / 5 | 100.00% | 56.5–100.0% | 5.00 | undefined | $1,975 | $0 | $0 | 2561.75 | undefined | undefined | 0 / 0 |

## Chart-session sensitivity

Running the full standard-OHLC archive as an extended-session chart, so a 09:29 signal and any post-close bars are executable, changes the trade count from 16 to 16; extended-chart result is 15/16 wins, PF 16.928571428571427, net $5,575. The RTH-chart result above remains the primary measurement because chart session determines which open can fill a pending order.

## Interpretation

These numbers replace the older 15/16 grid statistic for the purpose of this execution-model audit. Three complete five-session weeks each contain five trades, while the final partial week has one trade. Three complete weeks are still far too few to establish a true minimum weekly pace. These results do not constitute new out-of-sample validation: only 16 sessions are available and the later five were screened repeatedly. Daily ratios annualize a very short, selected sample and ignore intraday floating drawdown.

TradingView compilation, `request.security` alignment on the live chart, and broker-emulator fills remain unverified. Reproduce with `python -B research/icarus_pine_order_model_replay.py` after placing the three user OHLC exports under `/workspace/user_nq_chart_exports/`.

Source hashes and the complete result object are in `research/icarus_pine_order_model_replay_2026-12-22.json`.
