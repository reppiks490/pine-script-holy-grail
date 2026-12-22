# 240-case 5m bracket and spacing screen — 2026-12-22

This screen crosses eight targets, ten stop caps and three cooldowns for the frozen 5m MNQ Supertrend(14, 3.5) / 20m extended-session HA gate. All 240 rows use NQ-equivalent economics and are reported; the same 2025-10-01 split is used. It is a 5m proxy, not a 1m NQ validation.

Full-period net-positive/PF>1 rows: **56/240**. Later-split net-positive/PF>1 rows: **78/240**.

Rows meeting 90% wins, PF 2.1, and 3 trades/week: **0/240 full** and **0/240 later**. 9/240 rows were net-positive with PF>1 in both train and later; the best minimum split PF was 1.046 at TP50/risk60/240m, with 54.1%/54.9% wins.

The highest later win rate was 90.77% at TP13/risk120/480m, but later PF was 1.206, pace 2.58/week, and full-period win rate 87.84%.

## Top training-split rows

| Target | Risk cap | Gap min | Train trades | Train wins | Train PF | Train net | Later trades | Later wins | Later PF | Later net |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 60 | 240 | 133 | 72 (54.1%) | 1.073 | $4,590 | 144 | 79 (54.9%) | 1.046 | $3,345 |
| 13 | 120 | 240 | 133 | 114 (85.7%) | 1.046 | $1,275 | 144 | 128 (88.9%) | 1.175 | $4,850 |
| 50 | 60 | 360 | 125 | 67 (53.6%) | 1.042 | $2,530 | 134 | 74 (55.2%) | 1.061 | $4,080 |
| 50 | 60 | 480 | 125 | 67 (53.6%) | 1.042 | $2,530 | 130 | 73 (56.2%) | 1.075 | $4,910 |
| 13 | 80 | 240 | 133 | 112 (84.2%) | 1.039 | $1,075 | 144 | 116 (80.6%) | 0.735 | $-10,675 |
| 50 | 80 | 240 | 133 | 76 (57.1%) | 1.035 | $2,420 | 144 | 86 (59.7%) | 1.001 | $120 |
| 50 | 40 | 240 | 133 | 61 (45.9%) | 1.033 | $1,835 | 144 | 70 (48.6%) | 1.163 | $9,420 |
| 50 | 30 | 240 | 133 | 53 (39.8%) | 1.028 | $1,350 | 144 | 59 (41.0%) | 1.095 | $4,885 |
| 40 | 60 | 240 | 133 | 77 (57.9%) | 1.019 | $1,125 | 144 | 83 (57.6%) | 0.950 | $-3,415 |
| 50 | 80 | 360 | 125 | 71 (56.8%) | 1.018 | $1,160 | 134 | 80 (59.7%) | 0.995 | $-375 |

## Top later-split rows

| Target | Risk cap | Gap min | Later trades | Later wins | Later PF | Later net | Full PF | Full net |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 25 | 120 | 480 | 130 | 110 (84.6%) | 1.456 | $17,045 | 1.110 | $9,700 |
| 25 | 120 | 240 | 144 | 119 (82.6%) | 1.440 | $18,010 | 1.116 | $10,995 |
| 25 | 120 | 360 | 134 | 111 (82.8%) | 1.414 | $16,095 | 1.097 | $8,750 |
| 20 | 120 | 480 | 130 | 112 (86.2%) | 1.338 | $11,175 | 1.103 | $7,680 |
| 20 | 120 | 240 | 144 | 121 (84.0%) | 1.307 | $11,240 | 1.104 | $8,355 |
| 20 | 120 | 360 | 134 | 113 (84.3%) | 1.293 | $10,125 | 1.087 | $6,630 |
| 18 | 120 | 480 | 130 | 113 (86.9%) | 1.289 | $8,985 | 1.058 | $4,085 |
| 30 | 120 | 480 | 130 | 104 (80.0%) | 1.281 | $13,575 | 1.076 | $7,935 |
| 30 | 120 | 360 | 134 | 105 (78.4%) | 1.256 | $12,725 | 1.067 | $7,085 |
| 18 | 120 | 240 | 144 | 122 (84.7%) | 1.251 | $8,690 | 1.054 | $4,120 |

## Reproduction and limits

Run `python -B mnq_5m_supertrend_bracket_grid.py`. The JSON contains all 240 parameter rows, full/train/later metrics, weekly counts, risk ratios and source hashes. The stop-first assumption remains sensitive to five 5m entry bars with dual touches; the NQ 1,000-tick cross-feed check only covers two of those events and cannot establish exact MNQ order. This same historical period has already been used in development, so none of the displayed later rows is a fresh validation.
