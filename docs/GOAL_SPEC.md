# Goal and Validation Contract

## Strategy design

1. Primary deployment chart: 1-minute NQ, with entries and exits derived from regular OHLC.
2. Confirmed higher-timeframe context includes 10-minute and 20-minute Heikin Ashi Supertrends, plus higher-timeframe Supertrend direction. HA values may inform direction; executable prices remain standard OHLC.
3. Compare RTH-only indicators, overnight-informed RTH rules, and overnight execution separately. Include overnight action through 08:30 ET as a researchable context.
4. Use causal signal timing: no pivot backdating, intrabar lookahead, or fills at unavailable prices. Confirmed signals enter at the next executable price.
5. Use 1-minute or finer data to resolve exits when available. Label 5-minute fills as coarser proxies; tick-chart OHLC is not full market depth or queue-position data.
6. Compare futures and other assets with instrument-normalized risk/targets. Do not apply 13 NQ points unchanged to unrelated contracts.

## Performance targets

- Long-run accuracy goal: 95%; an earlier relaxed screen accepted 87% or 85% if trade count remained in band.
- Screening volume: 160–200 completed trades/year, about 3–4 per week.
- Minimum target leg: 13 NQ points; pursue larger targets when higher accuracy is not supported.
- Practical profit-factor goal: 2.1–3.7. Latest stretch request is approximately 9:1 gross profit-to-loss ratio (PF 9).
- Keep peak-to-trough drawdown low and report dollars, points, and percentage of equity.
- Report net expectancy, average win/loss, reward/risk, weekly trade distribution, uncertainty, and loss streak/tail exposure with every headline win rate.
- Treat a high win rate with losses many times larger than wins as insufficient evidence of a strong payoff profile.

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