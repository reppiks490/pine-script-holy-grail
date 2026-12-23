# NQ 1m relative-volume gate screen — 2026-12-23

## Method

Apply causal relative volume to the frozen NQ 1m Supertrend lead (14/3.0, 10m+20m HA and 60m standard direction gate, TP13, risk cap100, 480-minute cooldown, strict 09:30 boundary guard). The ratio is the confirmed signal bar's 1m volume divided by the arithmetic mean volume of the previous 20 observed 1m bars. The lookback runs continuously over available extended-session bars, including overnight data. Each filtered signal map is fully replayed with two adverse ticks per market side, $2.50 commission per side, and $20 per NQ point.

The predeclared gates were low/high at ratios 0.75, 1.0, 1.25, 1.5, and 2.0, plus the all-signals baseline. The 2025 full sample has 249 sessions, split into 174 training and 75 later sessions.

For pooled disjoint windows, only calendar weeks with at least three observed RTH sessions are counted as full; weeks at data-window edges with zero or two observed sessions are excluded.

## Results

No gate passed the joint 92% win, PF2.1, three-trades-per-five-sessions, and every-full-week criteria in the 2025 full, train, or later periods, or in the 2026 available-volume transfer.

| Gate | 2025 full trades / wins | Win rate (Wilson 95%) | PF | Net | Trades per 5 sessions | Weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|
| All signals | 221 / 169 | 76.47% (70.46–81.58%) | 1.003 | +$135 | 4.44 | 0 |
| Low, ratio ≤0.75 | 54 / 38 | 70.37% (57.17–80.86%) | 1.238 | +$1,860 | 1.08 | 46 |
| High, ratio ≥0.75 | 220 / 165 | 75.00% (68.88–80.26%) | 0.931 | -$3,095 | 4.42 | 0 |
| Low, ratio ≤1.0 | 116 / 82 | 70.69% (61.85–78.20%) | 0.827 | -$4,360 | 2.33 | 30 |
| High, ratio ≥1.0 | 212 / 159 | 75.00% (68.76–80.35%) | 0.973 | -$1,125 | 4.26 | 2 |
| Low, ratio ≤1.25 | 163 / 119 | 73.01% (65.72–79.23%) | 0.866 | -$4,710 | 3.27 | 8 |
| High, ratio ≥1.25 | 197 / 144 | 73.10% (66.51–78.80%) | 0.973 | -$1,005 | 3.96 | 5 |
| Low, ratio ≤1.5 | 184 / 128 | 69.57% (62.57–75.76%) | 0.773 | -$9,590 | 3.69 | 5 |
| High, ratio ≥1.5 | 173 / 125 | 72.25% (65.15–78.39%) | 0.918 | -$2,830 | 3.47 | 11 |
| Low, ratio ≤2.0 | 205 / 149 | 72.68% (66.21–78.32%) | 0.891 | -$4,670 | 4.12 | 2 |
| High, ratio ≥2.0 | 107 / 73 | 68.22% (58.90–76.28%) | 0.755 | -$5,980 | 2.15 | 34 |

The low ≤0.75 gate had the best 2025 full PF among the tested gates, but its average pace was only 1.08 trades per five sessions and 46 full weeks had fewer than three trades. High ≥0.75 preserved pace while reducing both hit rate and PF.

For all four 2026 windows (225 sessions), the baseline returned 164/188 wins (87.23%, Wilson 95% 81.71–91.27%), PF1.443, +$12,830, and 4.18 trades per five sessions; two full weeks were below three. The best pooled-PF volume gate was high ≥1.0: 145/164 wins (88.41%, Wilson 95% 82.61–92.46%), PF1.813, +$16,585, and 3.64 trades per five sessions, but seven full weeks were below three. No gate passed the joint requirements.

## Volume coverage and reproduction

The standardized NQH6 Q1 and NQM6 Q2 OHLC files do not contain volume. Separate sidecars were fetched from the Massive 1m aggregate endpoint and matched every active OHLC timestamp before use. NQH6 Q1 has 75,238 rows and SHA-256 `07465b63d14d9da9fcc42169cf3a039931bda23c922cf2a6d4c7992e360d0b31`; NQM6 Q2 has 77,023 rows and SHA-256 `3c9d67ae9039473f2ee72628266069964044e3b230d6b5663ccde80648fba5ff`. NQU6 Q3 and NQZ6 Q4 use existing aggregated OHLCV files. The final artifact records all price and volume source paths/hashes; no periods are skipped.

The first attempt to retrieve the NQH6/NQM6 sidecars hit the provider's rate limit. It was retried after the rate window reset; the final sidecars were checked against the active OHLC timestamps.

Run `python -B research/massive_nq_volume_participation_screen.py` when the 2025/2026 Massive files and the two volume sidecars exist under `/workspace/nq_validation_data`. It writes `research/massive_nq_volume_participation_screen.json` with all gate results, splits, weekly counts, costs, and price/volume provenance.

These datasets were already inspected; this is not an untouched holdout. Volume is aggregated trade volume, not full order-book or queue data. No Pine source change was made, and the replay does not establish TradingView compilation or broker-emulator parity.
