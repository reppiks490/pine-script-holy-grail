# Goal and Validation Contract

## Strategy design

1. Primary deployment chart: 1-minute NQ, with entries and exits derived from regular OHLC.
2. Confirmed higher-timeframe context includes 10-minute and 20-minute Heikin Ashi Supertrends, plus higher-timeframe Supertrend direction. HA values may inform direction; executable prices remain standard OHLC.
3. Compare RTH-only indicators, overnight-informed RTH rules, and overnight execution separately. Include overnight action through 08:30 ET as a researchable context.
4. Use causal signal timing: no pivot backdating, intrabar lookahead, or fills at unavailable prices. Confirmed signals enter at the next executable price.
5. Use 1-minute or finer data to resolve exits when available. Measure entry/exit precision against the local price extremes; OHLC touch alone does not establish a top- or bottom-tick fill. Label 5-minute fills as coarser proxies; tick-chart OHLC is not full market depth or queue-position data.
6. Compare futures and other assets with instrument-normalized risk/targets. Do not apply 13 NQ points unchanged to unrelated contracts.
7. Consider timestamped macro/fundamental, volume, session, volatility, and cross-asset relative-value inputs only in causal, predeclared tests. A factor must improve later-period net results and risk metrics before it becomes a gate.
8. Keep the deliverable within TradingView Free's Pine limits and compile it in TradingView before calling it deployable.

## Performance targets

- Long-run accuracy goal: 95%; minimum acceptance threshold: 92% on enough trades to support the estimate. Report Wilson intervals and chronological split counts with every headline rate.
- Frequency: at least three completed trades in every full ET calendar week, with a working annual target of 160–200 trades. A high pooled average does not pass if individual full weeks fall below three.
- Target leg: at least 13 NQ points per trade; pursue larger targets when the accuracy requirement cannot be supported at 13 points.
- Profit factor: at least 2.1, with 2.1–3.7 as the practical target band and PF 9 as the stretch goal. Calculate after the stated commissions and slippage.
- Same-day spacing: do not enter a second trade on the same ET date within four hours of the previous entry. The current frozen candidate uses a six-hour gap.
- Drawdown: keep peak-to-trough drawdown low and report dollars, points, and percentage of equity, including trade-based and session/equity-based marks.
- Risk quality: report net expectancy, average win/loss, payoff ratio, weekly trade distribution, loss streaks/tails, Sharpe, Sortino, and Calmar. Treat ratios from short samples as unstable.
- A high win rate with losses many times larger than wins is not a pass; every threshold must clear together in chronological and cross-asset checks.

## Validation rules

- Freeze chronological train/holdout boundaries before tuning. Historical studies use 2025-10-01 UTC; the 1-minute export has a short, separate 70/30 session split.
- Report train, development holdout, and separate recent stress windows individually. Once candidate selection sees a holdout, it cannot be called an untouched final test.
- Apply realistic costs. Current futures research stress uses $2.50 commission per side and two ticks adverse slippage. Report instrument point value separately; MNQ and NQ dollar P&L differ by 10× per point.
- Resolve stop/target collisions conservatively; stop wins same-bar ties unless finer data proves otherwise.
- Track equity drawdown, not only trade outcomes.
- Treat cached bracket sweeps as screening only. Fully replay finalists because exit timing changes future signal eligibility.
- Record data hash, range, timeframe, session boundaries, source, contract-roll treatment, and point scaling.
- Publish code and derived aggregates only; keep raw proprietary bars out of the public repository.
- Pine code must be independently compiled and checked in TradingView; Python parity is not Pine compilation or live-fill certification.

## Evidence labels

- **Measured**: full replay on named data, instrument scaling, costs, and settings.
- **Screening**: cached/reduced replay used to rank possible configurations.
- **Unverified**: Pine compilation, live execution, or parity has not been checked for that claim.
