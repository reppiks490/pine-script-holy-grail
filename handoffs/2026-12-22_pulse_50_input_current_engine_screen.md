# PULSE 50-case one-factor replay — 2026-12-22

## Result

This current-engine rerun covered all 50 stored PULSE Evolved one-factor configurations. Every case used TP1 of at least 13 points. **No case had both positive net P&L and PF above 1.0 in the later chronological split.** The seven configurations that finished above PF 1.0 over the whole tape all lost money in the later split. No case meets the requested accuracy, risk, and frequency combination.

## Frozen replay setup

- Source: `mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv`, 140,609 MNQ-labelled 5-minute bars; source timestamps were confirmed bar closes and shifted back 300 seconds before resampling. Source SHA-256: `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486`.
- Chart/signal: PULSE Evolved on 10-minute standard OHLC; 5-minute source bars magnify brackets.
- Execution: one NQ-equivalent contract, $20/point, $2.50 commission per side, two ticks of slippage per side, conservative stop-first handling, and a 240-minute entry gap. The $20/point scaling is not literal MNQ cash P&L.
- Split: train through 2025-09-30 UTC; later period from 2025-10-01 UTC.
- Input set: 50 repository-stored one-factor variants. This is not a full Cartesian search of all PULSE input interactions.

## Baseline and top full-period rows

Baseline is the original 13/39-point target profile with six-vote threshold and 100-point initial stop. It produced 291 trades, 84.88% wins, PF 0.895, net $-7,990, max drawdown $14,025, 2.80 trades/week, and 43/105 weeks below three trades. Its later split had 140 trades, 82.86% wins, PF 0.777, and net $-9,160.

| Full-period rank | Variant | Full trades | Full win rate | Full PF | Full net | Later trades | Later win rate | Later PF | Later net |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `stop_120` | 297 | 87.88% | 1.115 | $7,415 | 141 | 85.82% | 0.919 | $-2,915 |
| 2 | `votes_7` | 242 | 86.36% | 1.063 | $3,430 | 111 | 83.78% | 0.820 | $-5,610 |
| 3 | `adaptive_weights_off` | 277 | 85.92% | 1.061 | $3,735 | 132 | 84.09% | 0.859 | $-5,005 |
| 4 | `eod_flat_off` | 293 | 86.69% | 1.041 | $2,810 | 140 | 83.57% | 0.772 | $-9,495 |
| 5 | `chase_125_atr` | 305 | 85.57% | 1.027 | $1,860 | 152 | 82.89% | 0.839 | $-6,660 |
| 6 | `entry_window_off` | 306 | 85.95% | 1.019 | $1,325 | 141 | 82.98% | 0.784 | $-8,885 |
| 7 | `family_confluence_off` | 295 | 85.76% | 1.009 | $590 | 139 | 82.73% | 0.770 | $-9,435 |

## Best later-split PF rows (all lose money)

| Variant | Later trades | Later win rate | Later PF | Later net | Later max drawdown |
|---|---:|---:|---:|---:|---:|
| `stop_120` | 141 | 85.82% | 0.919 | $-2,915 | $10,975 |
| `arming_window_off` | 107 | 85.05% | 0.867 | $-3,845 | $8,525 |
| `adaptive_weights_off` | 132 | 84.09% | 0.859 | $-5,005 | $7,960 |
| `adaptive_threshold_on` | 137 | 84.67% | 0.848 | $-5,735 | $9,500 |
| `chase_125_atr` | 152 | 82.89% | 0.839 | $-6,660 | $11,265 |
| `votes_5` | 162 | 83.33% | 0.828 | $-7,700 | $12,855 |
| `votes_7` | 111 | 83.78% | 0.820 | $-5,610 | $7,740 |
| `hour_breach_off` | 144 | 84.03% | 0.817 | $-7,445 | $12,050 |
| `tp1_18_tp2_54` | 149 | 78.52% | 0.817 | $-9,295 | $11,390 |
| `tp1_13_tp2_39` | 150 | 83.33% | 0.815 | $-7,230 | $13,080 |

## What changed and what did not

- Stop 120 was the strongest full-period row: 297 trades, 87.88% winners, PF 1.115, +$7,415, and $10,975 max drawdown. It still lost $2,915 in the later split with PF 0.919.
- Vote threshold 7 and adaptive weights off also finished positive over the full tape, but later-split PF was 0.820 and 0.859 respectively, with net losses of $5,610 and $5,005.
- All 50 later splits were net negative and had PF below 1.0. The best later PF was 0.919.
- A subset of module toggles reproduced the baseline trade outcomes exactly in this port/profile. Treat those as parity/inactivity observations, not evidence those modules never work in other settings.
- The 50 cases are one-factor variants, so they do not test interactions among input families. More importantly, full-period winners were not promoted after they failed the later split.

## Reproduction files

- Runner: [`pulse_current_engine_50_input_screen.py`](pulse_current_engine_50_input_screen.py)
- Aggregate results: [`pulse_current_engine_50_input_screen_2026-12-22.json`](pulse_current_engine_50_input_screen_2026-12-22.json)
- The JSON contains source and engine hashes plus every tested setting and full/train/later metrics. Raw market bars are not included.
- Runner syntax was checked with `python -m py_compile`; output JSON was checked for 50 rows, all TP1 targets >=13, and zero later positive-PF rows.

## Decision

Do not promote a profile from this screen. It confirms that several high-win-rate parameter choices still have negative expectancy after costs. The next useful step is independent execution-resolution analysis and a new locked candidate on untouched data; another search over the same later split should not be called validation.
