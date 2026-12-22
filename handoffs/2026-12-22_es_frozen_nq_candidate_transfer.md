# Frozen NQ profile transferred to ES 1m

**Status:** fixed no-tuning transfer study. This does not change the Pine candidate.

## What was held fixed

Applied the current NQ saved profile unchanged to the TradingView-style continuous ES1! standard 1m bars: confirmed Supertrend(ATR 14, factor 3.5) flips, confirmed 20m Heikin-Ashi Supertrend(14, 3.5) agreement, 20-point target, 80-point maximum initial risk, and 360-minute spacing. Entries are RTH only; one position at a time; opposite flips close at the next available RTH open and reverse only when the gate and cooldown pass; stops trail from completed 1m bars; open trades flatten on the last observed RTH bar. Only the 20m HA gate was used, matching the saved candidate default. No 10m or 60m gate was added.

For the ES baseline, the same 1m Supertrend and bracket/execution rules were replayed with the 20m HA gate disabled. The ES candidate differs from this baseline only by the frozen 20m HA direction gate. The NQ row is a source-reference parity control, not an ES result.

**Costs:** ES point value $50/point and tick size 0.25 ($12.50/tick); one contract; $2.50 commission per side; 2 ticks adverse slippage on entry and market/stop exits; no slippage on target limit fills. The same fee/slippage assumptions were used in the NQ reference, with NQ at $20/point ($5/tick). Costs are explicit model assumptions, not a broker quote.

The local Python OHLC simulator is used: next-open market entry; stop-first when both bracket prices fit in one 1m bar; protective stop capped at 80 points and trailed only after a completed 1m close; RTH close flatten. It is not TradingView’s broker emulator and does not resolve queue position or unobserved intrabar price order.

## Data and parity

Inputs were read directly from `/workspace/chart_types.zip`; no CSV member was extracted. The ZIP SHA-256 is `f003a8f6b045adecc1c89e44ce02b2154a98734f1b34d56f1e34a44c014a1444`.

- ES standard 1m member `Csv files for different chart types/CME_MINI_DL_ES1!, 1.csv`: 22,049 OHLC rows, 2026-08-30 22:00Z–2026-09-22 01:32Z (Aug 30 18:00–Sep 21 21:32 ET), SHA-256 `b66c5e93c463ed569b27d72a04f2abfe65be54380a5808c6b151ec52192dd24e`.
- ES 20m HA member `.../CME_MINI_DL_ES1!, 7.csv`: 20,196 rows, 2025-07-31 22:00Z–2026-09-22 02:00Z, SHA-256 `351494ad7781cf1fc39781c70f86e2d0b2d7d9ef28f5e22d2d60848eccd15622`. Its 20,194 common timestamps with standard 20m `.../CME_MINI_DL_ES1!, 20.csv` match the causal HA transform on 20,193 rows; the single mismatch has a 1.5-point maximum OHLC difference.
- NQ reference uses standard 1m `.../CME_MINI_DL_NQ1!, 1 3.csv` (22,068 rows; SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`) and NQ 20m HA `.../CME_MINI_DL_NQ1!, 9.csv` (20,196 rows; SHA-256 `791b48fbe0c50397537d39c25a91fd509093fb722ba4835cc3abc739c8f6817c`). This reproduces the prior NQ candidate’s 16/15 result exactly.
- NQ and ES have identical 16 observed RTH dates: Aug 31–Sep 4, Sep 7–11, Sep 14–18, and Sep 21. Sep 7 has 210 bars through 12:59 ET (the candidate’s recorded 13:00 early close); all other days have 390 bars.

The split is the same chronological 11/5 observed-session split used in the NQ work: train Aug 31–Sep 14 (11 sessions); holdout Sep 15–Sep 21 (5 sessions). The later slice is already viewed in the NQ and ES context research, so it is not an untouched holdout.

## Results

Full sample (16 sessions):

| Replay | Trades | Wins | Win % (Wilson 95%) | PF | Net USD | Trade-close DD USD | Session-close DD USD | Trades / 5 sessions | Weeks with 3+ / observed | Sharpe / Sortino / Calmar* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ES baseline, no HTF gate | 23 | 11 | 47.83% (29.24–67.04) | 1.176 | +785.00 | 2,542.50 | 2,277.50 | 7.19 | 3 / 4 | 1.34 / 2.35 / 5.83 |
| **ES frozen 20m HA candidate** | **18** | **11** | **61.11% (38.62–79.69)** | **2.467** | **+3,535.00** | **1,840.00** | **1,840.00** | **5.63** | **3 / 4** | **5.88 / 14.30 / 41.25** |
| NQ frozen candidate reference | 16 | 15 | 93.75% (71.67–98.89) | 16.929 | +5,575.00 | 350.00 | 350.00 | 5.00 | 3 / 4 | 29.60 / 62.87 / 407.25 |

First 11 sessions:

| Replay | Trades | Wins | Win % | PF | Net USD | Trade-close DD USD | Trades / 5 sessions | Weekly counts W36 / W37 / W38 | Sharpe / Sortino / Calmar* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ES baseline | 16 | 7 | 43.75% | 0.833 | -605.00 | 2,522.50 | 7.27 | 7 / 8 / 1 | -1.50 / -2.18 / -5.77 |
| **ES frozen candidate** | **13** | **9** | **69.23%** | **3.119** | **+3,247.50** | **1,345.00** | **5.91** | **5 / 7 / 1** | **7.50 / 18.63 / 83.64** |
| NQ reference | 11 | 10 | 90.91% | 11.286 | +3,600.00 | 350.00 | 5.00 | 5 / 5 / 1 | 23.17 / 49.43 / 369.53 |

Last 5 sessions:

| Replay | Trades | Wins | Win % (Wilson 95%) | PF | Net USD | Trade-close DD USD | Trades / 5 sessions | Weekly counts W38 / W39 | Sharpe / Sortino / Calmar* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ES baseline | 7 | 4 | 57.14% (25.05–84.18) | 2.630 | +1,390.00 | 647.50 | 7.00 | 5 / 2 | 6.63 / 22.88 / 268.20 |
| **ES frozen candidate** | **5** | **2** | **40.00% (11.76–76.93)** | **1.328** | **+287.50** | **877.50** | **5.00** | **4 / 1** | **1.64 / 3.95 / 17.79** |
| NQ reference | 5 | 5 | 100.00% (56.55–100.00) | undefined | +1,975.00 | 0.00 | 5.00 | 4 / 1 | not meaningful / undefined / undefined |

ES candidate weekly counts across the observed sample are W36 5, W37 7, W38 5, W39 1; W39 contains only one observed session. The holdout spans four days of W38 and one of W39, so it is not two full weeks. The candidate’s overall ES win rate is far below the requested 92% level; in the five-session later slice it drops to 40% and its PF drops to 1.328. In that same slice the ungated ES baseline is higher at 57.14% / PF 2.630, with a smaller trade-close drawdown. The 20m HA gate’s full-sample advantage is driven by the first 11 sessions and does not transfer to the later five as a stable improvement.

`*` Sharpe, Sortino and Calmar are annualized from daily trade PnL booked to entry session, with zero-trade sessions included and session-close equity marks. They are arithmetic diagnostics only: 16 sessions overall and 5 in the later slice are far too few to estimate stable risk ratios; close marks omit intraday floating drawdown.

## Prior exposure and limits

The ES data is not a blind or entirely new asset test. The prior [NQ cross-asset gate screen](/workspace/nq_1m_cross_asset_gate_screen_2026-12-22.md) already used ES 20m HA direction as an extra NQ entry gate over this same Sep 2026 date window. That NQ+ES context case had 15 trades, 86.7% wins, PF 4.63, +$4,025, and $760 trade-close drawdown (10/11 in the first slice; 4/5 later). It tested ES context for NQ, not ES as the traded instrument, but it exposed this ES context tape before the present transfer study. No parameters were tuned on ES for this replay, yet it cannot be called an untouched cross-asset holdout.

The ES1! continuous-contract roll construction is unverified; the 1m input has no volume column. Results do not establish a 160–200 trade annual sample, a 92% long-run hit rate, 9:1 profit quality, or live fills. No 10m/60m gate was tested. The observed weekly frequency and ratios should not be projected beyond these same short, previously screened dates.

## Artifacts

- Reproduce from this shared workspace with `python -B research/nq_1m_es_transfer_study.py`. The source ZIP remains outside the repository.
- Runner: `research/nq_1m_es_transfer_study.py`; SHA-256 `a5b1637105c0e9d768f624f7215358ad9228d42227e38177e40c921da56a688c`
- Machine-readable results and individual trades: `research/nq_1m_es_transfer_study_2026-12-22.json`; SHA-256 `a4f06a2ac3b62688577e576d11be413f5948a3eca2dd728fcb326ee0cddb305a`
- Frozen Pine source SHA-256: `5269fbd2de0d12ef8121fc7da9d8ca6ba3afb3ed7699f63ae9001148d110c0d1`
- Shared replay simulator SHA-256: `e6b7bf5b0c0cffc7986cf94a58f7bf320bff42e31774f78c9c43c562189c3249`
