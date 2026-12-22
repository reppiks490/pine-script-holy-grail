# One-minute search and exact portfolio replays

See the [design](../../docs/superpowers/specs/2026-12-22-intraday-search.md), [source builder](../market_sources/README.md) and [economic calendar](../macro_calendar/README.md). The default data root is the sibling directory `../nq-public-research`. Use the optional `--data` argument to select another root. The research jobs use Python, NumPy, pandas and Numba. TradingView requires only the separate Pine source.

## Run from the repository root

```sh
python -m pip install -r research/intraday/requirements.txt
export NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python -B -m unittest discover -s research/intraday -p 'test_*.py'
python -B research/intraday/search.py --draws 1200000 --output /tmp/rebuilt.json
cmp /tmp/rebuilt.json research/intraday/frozen.json
python -B research/intraday/replay.py --config research/intraday/frozen.json --window discovery --output /tmp/discovery.json
```

The other replay names are `development`, `transfer`, `micro`, `summer` and `later`. Only discovery is used to rank rules. Before replaying other dates, compare the selected configuration hash to the committed freeze. A rerun after changing any signal input is another experiment.

## What the program does

- [data.py](data.py) verifies monotone UTC minute starts, quarter points and OHLCV before converting dates to New York time. Context buckets start at 18:00 ET. A five-minute bar becomes observable on the following five-minute bucket. The same convention applies to the other intervals.
- [features.py](features.py) builds directional masks. The seven optional groups are phase, higher timeframe, bias, short trend, volatility or calendar, location and bar quality. Each strategy also selects an event, a trading window and an entry-spacing policy. The event names encode the calculation in the source. `Min 570-585` means minute-open times from 09:30 through 09:44 ET. The order is placed at the confirmed close.
- [engine.py](engine.py) computes regular or HA Supertrend context and conservative true-price bracket fills. All execution math uses integer ticks. Long is +1, short is −1. Prices always come from regular candles. Management codes are 0 fixed, 1 move the stop to four ticks in profit after a close at least halfway to target, 2 exit on opposing confirmed 10m HA direction, 3 exit on opposing confirmed 20m HA direction. Both trend exits use ATR 10 and factor 3. The signal bar itself is never eligible for a fill.
- [search.py](search.py) includes every event × clock × cadence combination without optional filters, then draws five interaction depths with a fixed seed. The two weekly policies are unrestricted and capped at four. Only the first eligible signal per session block is taken. Same-day entries require 240 minutes or a new date. A blocked trade is never inserted to make a week qualify. The signal schedule can be reused for these exits because each trade must be flat before the next slot, and overlapping or unresolved schedules are flagged. The slow portfolio replay independently checks this for each finalist.
- Distinct signed entry sequences need at least 40 positions to be ranked. Unlimited and capped rules are considered in fixed order within each specification. For duplicate streams the first rule in the deterministic ordering survives. Exit configurations are evaluated individually. Multiple configurations can therefore produce identical P&L. The search count is not an independent sample size.
- Ranking uses discovery data only. The primary comparator is `balanced`. It combines trade-level return relative to dispersion, win rate, positive quarter count, weekly coverage, return relative to drawdown and a worst-quarter penalty. The other roles isolate frequency, hit rate, profit quality, risk or target size. Each gets a different signed stream. No subsequent choice among these roles creates a new independent result.
- [replay.py](replay.py) scans the next executable open and subsequent bars again without using the precomputed exit table. It checks the signed entry fingerprint, wins, net profit, drawdown and weeks against the discovery record. Two- and four-tick modeled friction plus a one-minute late-entry sensitivity are separate runs. Transaction order, spread, queueing, data delivery and fill latency can differ.

## Accounting

One unit at $20/point on NQ or $2/point on MNQ, $2.50 per side on both. The target requires one tick of penetration. Favorable gaps fill conservatively at the limit. Stops include adverse slippage and gaps. A queued timed exit follows a bracket already crossed at the open. The 13-point target earns $255 on NQ, equivalent to 12.75 points after commissions. Reports distinguish a gross price move from a 13-point net result. Slippage is already embedded in entry and exit prices.

The balance starts at $100,000. Daily Sharpe and Sortino use 252 trading days and zero risk-free rate. Daily balances include every Monday to Friday, including zeros through holiday or missing dates. Calmar divides annualized compounded growth by maximum minute-close drawdown. Minute marks debit the entry fee while open and both fees at exit. They omit excursions that fully reverse within a minute. Reported weekly rates use full Monday–Friday spans, including weeks with absent dates. Missing data can undercount trading and prevent validation. The within-week bootstrap resamples full weeks 4,000 times, assuming independent weeks. Wilson intervals are nominal. Neither interval adjusts for searching many specifications.

The conservative date exclusions include Christmas, New Year, Good Friday and the 2025 national day of mourning. The [CME announcement](https://www.cmegroup.com/media-room/press-releases/2025/12/30/cme_group_announcestradinghoursforusnationaldayofmourningtohonor.html) is dated December 30, 2024 and states a January 9, 2025 halt at 08:30 CT. The initial exploratory run found that a 09:29 ET signal could wait for 18:00 ET. The revised search suppresses new orders on the entire date and retains the week. It does not delete market history.

The price and timing grids test [public caption clues](../../handoffs/2026-12-22_f4de_timing_crosscheck.md) numerically. A 22½-minute division is truncated to minute offsets 0, 22, 45, 67 inside a 90-minute block for the one-minute rules. Price bands use observed ranges. Exact private anchors are unknown.
