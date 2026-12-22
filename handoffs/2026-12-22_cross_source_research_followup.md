# Cross-source Pine follow-up — 2026-12-22

## Current candidate

The saved research profile is standard-OHLC NQ 1m Supertrend(14, 3.5) flips, gated by confirmed 20m Heikin Ashi Supertrend(14, 3.5), TP20 points, Supertrend-based initial stop capped at 80 points, a completed-bar Supertrend trail, 360-minute spacing, and RTH-only entries. Simulations use one NQ contract, $20/point, $2.50 commission per side, two adverse ticks per market side, stop-first 1m OHLC collision handling, and RTH flattening.

The profile was selected from a 14,400-row search on only 16 observed RTH sessions. Its headline is 15/16 wins, PF 16.929, +$5,575 and $350 trade-close drawdown. The 11-session earlier slice is 10/11, PF 11.286; the five later sessions are 5/5. The Wilson 95% interval for 15/16 is 71.7–98.9%. The later slice has already been used in selection. Three of four observed ISO weeks had at least three entries; the last week is one Monday only. This does not establish 92% long-run accuracy, 160–200 trades/year, or PF≈9.

The frozen profile does not carry to the separate recent Yahoo NQ=F feed: 5/6 wins, 83.33%, PF 1.223, +$360, and $1,615 trade-close drawdown. Dec 14–18 had four wins in five trades and −$35 net; Dec 21 had one trade. A 20-point risk cap raises PF to 4.759 and cuts drawdown to $415 on those six sessions, but the same fixed signals return 9/16 wins and PF 1.224 on the already-screened September tape. No cap is promoted. This is direct evidence that the apparent PF and accuracy depend strongly on data window and stop distance.

## Overnight context ablation

The 1m signal history and 20m HA gate history were separated using fixed settings and identical RTH execution:

| 1m Supertrend history | 20m HA history | Trades | Wins | PF | Net USD | Max close DD USD |
|---|---|---:|---:|---:|---:|---:|
| ETH | ETH | 16 | 15 | 16.929 | 5,575 | 350 |
| RTH | ETH | 17 | 14 | 1.986 | 2,745 | 1,995 |
| ETH | RTH | 16 | 14 | 4.686 | 4,350 | 795 |
| RTH | RTH | 18 | 16 | 3.657 | 4,370 | 895 |

The full ETH cell exactly matches the native-export 15/16 trade signatures. The 1m flip sets have 102 same-direction timestamps in a 135-timestamp union. Overnight history materially changes which trades the candidate takes in this sample. It does not prove a causal, durable overnight edge: the 16-session data was screened already and the ratios annualized over 5–16 sessions are unstable.

A separate direction-agreement filter against the 18:00–08:30 ET Globex move retained 11/11 trades and averaged 3.44 trades per five sessions. It was selected on the same short development tape; the result is a hypothesis only. The refreshed Yahoo source adds 57 premarket bars but no new completed RTH date, so it cannot independently test this filter.

## Cross-asset gates

The NQ 1m candidate was held fixed while completed 20m HA states from ES, YM, GC, SI, PL, and PA were tested as filters. The five predeclared cases gave:

| Gate | Trades / wins | Win rate | PF | Net USD | Max close DD USD |
|---|---:|---:|---:|---:|---:|
| NQ 20m HA baseline | 16 / 15 | 93.75% | 16.93 | 5,575 | 350 |
| Add ES 20m HA | 15 / 13 | 86.67% | 4.63 | 4,025 | 760 |
| Add YM 20m HA | 13 / 10 | 76.92% | 2.12 | 2,090 | 760 |
| Add ES + YM | 13 / 10 | 76.92% | 2.12 | 2,090 | 760 |
| Two of ES/YM/GC/SI/PL/PA | 15 / 13 | 86.67% | 4.63 | 4,025 | 760 |

No added cross-asset gate improved the baseline point estimates. The exact timestamp intersection across all eight symbols including BTC is 3,612 NQ RTH minutes; the seven-symbol NQ plus six-voter gate uses 3,814 common NQ RTH minutes. Missing or stale contexts are excluded, not counted as confirming votes. The five-date later split was already observed during screening and is not a final test.

## Higher-resolution evidence

On exact overlapping development dates, the same candidate outcomes were preserved on 8/8 trades with 30-second bars, 3/3 with 10-second bars, and 1/1 with 1-second bars. The 100-tick audit confirmed 11 target touches among 12 trades; 1,000-tick bars corroborated 8 of 15 target touches. The separate 1-tick file is outside the RTH trade window. These bars can refine some touch timestamps; they do not establish queue position, top-tick/bottom-tick execution, or a fresh holdout. The 1-minute candidate had 16 trades, while only a subset had exact smaller-bar coverage.

## Risk ratios and frequency

The companion [daily risk-ratio report](2026-12-22_nq_1m_daily_risk_ratio_diagnostic.md) computes daily session-close equity from net trade PnL, retains observed zero-trade sessions, compounds against prior-session equity, and annualizes at 252 sessions. For the 16-session NQ1! TP20/risk80 row it reports Sharpe 29.60, Sortino 62.87 and Calmar 407.25; for the six-session Yahoo row it reports 1.21, 1.51 and 10.12. These extreme, incompatible short-window values are not stable account-level risk estimates. Daily-close drawdown misses intraday floating losses.

The NQ1! candidate made five trades per five observed sessions on the development sample, but only three of four observed ISO weeks had at least three trades. The refreshed Yahoo tape contains one full five-session week with five trades and a one-session partial week with one trade. Neither sample establishes the requested recurring 3–4 trades/week. More complete independent 1m data is needed before annual trade count, drawdown, Sortino, Calmar, or PF can be judged.

## Pine changes for session parity

The Pine now calculates 1m Supertrend and its flip flag inside a standard-OHLC `request.security()` call on the explicit extended-session ticker. This makes the overnight 1m state independent of whether the chart displays RTH-only or ETH bars. The 10m/20m HA and 60m standard context requests remain confirmed completed-bar series. There are four unique security calls and eight plot/marker outputs. The revised source exposes a semicolon-separated ET early-close schedule initialized with the 2026-09-07 13:00 close in the research tape. Future early-close dates require manual maintenance; this is not automatic exchange-calendar detection. Post-patch source SHA-256: `5269fbd2de0d12ef8121fc7da9d8ca6ba3afb3ed7699f63ae9001148d110c0d1`.

The parser now validates exact zero-padded ET dates/times and halts on malformed entries; duplicate dates use the earlier close. New entry orders are blocked one minute before the configured close, and the end-of-session branch cancels orders even while flat before closing any open position. This covers the observed 2026-09-07 13:00 close corresponding to 210 RTH-window bars through 12:59 ET. Users must maintain the override list. Pine has no market-order time-in-force field, so a multi-minute chart data gap spanning the close can still delay the next script calculation and fill a queued order after the boundary. The first `session.islastbar_regular` approach was rejected after reviewing TradingView futures session semantics: NQ’s `regular` session label may refer to ETH. The 7 static checks pass. No default-profile entry was within one minute of the close on the 16-session development replay, so its existing 15/16 outcomes were unchanged by the buffer. A TradingView compiler or broker-emulator run was not available; Pine syntax and real exchange-session fills remain unverified.

The research source tree contains only code and derived results, not raw OHLC CSVs. No provider calls, credentials, broker state, or shared Icarus Engine files were changed.

## Reproduction

- NQ TP/risk sensitivity: `python -B research/nq_1m_20mha_cap_sensitivity.py`
- Overnight context ablation: `python -B research/overnight_context_ablation_followup.py`
- Cross-asset gate screen: `python -B research/nq_1m_cross_asset_gate_screen.py`
- Daily risk ratios: `python -B research/nq_1m_daily_risk_ratio_diagnostic.py`
- Free-plan Pine static checks: `python -m unittest research/test_free_pine_candidate_static.py -v`
- Higher-resolution execution audit: `python -B research/nq_1m_multires_execution_audit.py`
- Refreshed Yahoo replay: `python -B research/nq_yahoo_refresh_frozen_replay.py`


## Recent Yahoo feed availability

The one-shot 30-calendar-day public request returned HTTP 429 (`text/html`, body prefix `Edge: Too Many Requests`) and produced no bars. It was not retried; response attribution is unresolved. The previous six-session snapshot stays at 5/6, PF 1.223, +$360, and $1,615 trade-close DD. No new replay/sensitivity rows exist. See the [availability probe](2026-12-22_nq_yahoo_30d_availability_probe.md).

## Scheduled macro releases

The official-calendar screen uses fixed 15-minute windows after scheduled BLS/BEA/Fed releases and classifies frozen entry/exit bar timestamps. It found no endpoint match in the 16-session NQ tape; one Yahoo trade matched the 2026-12-16 ECI window. The exclusion subset is descriptive, not a tested executable filter. See the [macro-calendar handoff](2026-12-22_nq_1m_macro_calendar_stress.md).
