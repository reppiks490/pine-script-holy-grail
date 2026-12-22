# Overnight direction gates on the locked 5m MNQ proxy

## Finding

A predeclared overnight-direction gate did **not** improve the locked Supertrend strategy consistently. The direction-only filter reduced full-sample net loss by $870 and trade-close risk, but the later split deteriorated to PF 0.823 and -$6,455. Adding a minimum overnight-range condition reduced frequency further and remained negative in both the later split and the full period. Neither meets the user's accuracy, PF, or three-trades-per-week objective.

## Frozen comparator and rules

The baseline is the existing 5m MNQ proxy: standard Supertrend(14, 3.5), prior completed 20m Heikin-Ashi Supertrend agreement, 20-point target, 80-point initial risk cap, six-hour entry gap, two ticks of adverse slippage per market/stop fill, and $2.50 commission per side. It uses one contract with NQ-equivalent $20/point economics. Entries are next available RTH 5m opens, opposite flips close at the next available RTH open, and positions flatten at the last observed RTH close. Stop/target dual touches are scored stop first. No input search was run.

Two gates were fixed in advance:

1. **Overnight direction:** allow a RTH entry only when its direction matches the prior 18:00–08:30 ET net move. Exits are never gated.
2. **Direction plus range:** require direction alignment and an absolute overnight move at least 0.25 times the median RTH high-low range across the previous 20 completed sessions. The rolling median uses only prior sessions.

The overnight move is the last 5m close strictly before 08:30 ET minus the first 5m open at or after 18:00 ET on the prior calendar date. This is a price-only proxy; the source tape does not establish order flow or overnight contract-specific volume.

## Results

| Gate / period | Wins / trades | Win rate (Wilson 95%) | PF | Net USD | Max daily DD USD | Trades / week | Weeks below 3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline full | 196 / 259 | 75.68% (70.10–80.50) | 0.928 | -5,970 | 13,535 | 2.49 | 55 / 105 |
| Direction full | 140 / 186 | 75.27% (68.60–80.92) | 0.916 | -5,100 | 11,745 | 1.79 | 77 / 105 |
| Direction + range full | 84 / 111 | 75.68% (66.92–82.71) | 0.889 | -4,140 | 13,100 | 1.07 | 95 / 105 |
| Baseline train | 94 / 125 | 75.20% (66.95–81.94) | 0.956 | -1,710 | 13,535 | 2.33 | 32 / 55 |
| Direction train | 64 / 83 | 77.11% (66.99–84.83) | 1.057 | +1,355 | 10,720 | 1.55 | 45 / 55 |
| Direction + range train | 31 / 40 | 77.50% (62.50–87.68) | 1.013 | +155 | 5,375 | 0.75 | 54 / 55 |
| Baseline later | 102 / 134 | 76.12% (68.24–82.55) | 0.904 | -4,260 | 12,175 | 2.66 | 25 / 51 |
| Direction later | 76 / 103 | 73.79% (64.55–81.31) | 0.823 | -6,455 | 11,745 | 2.04 | 33 / 51 |
| Direction + range later | 53 / 71 | 74.65% (63.45–83.32) | 0.830 | -4,295 | 13,100 | 1.41 | 42 / 51 |

The baseline row exactly matches the archived locked proxy in trade count, wins/losses, net, and PF in both chronological splits. For the direction gate, 186 trades passed across the full window; for direction plus range, 111 passed. Trade counts change because the gate also changes when the strategy is flat and available for later signals.

## Interpretation and limits

The overnight feature may have helped the training segment, but the direction-only rule reversed in the later period, where its win rate and PF both fell below baseline. The more selective range filter is too sparse and still loses. This does not support adding either overnight gate to the 1m NQ candidate.

This is a 5m MNQ proxy with NQ-equivalent P&L, not a 1m NQ replay. The later split has already appeared in workshop research and is not an untouched holdout. Five-minute OHLC cannot resolve intrabar sequence or exact fills; the result is a development diagnostic, not a live edge claim.

## Reproduction

From the repository root:

```bash
python -B research/mnq_5m_overnight_gate_replay.py
```

The runner replays the baseline and asserts exact split parity before saving the JSON to `research/mnq_5m_overnight_gate_replay.json`. Baseline data SHA-256: `2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486`. Runner SHA-256: `1575912821e6859eef2468d93a9fa6dc0f2c1804c5d98655eef2d2824d3de496`. Result JSON SHA-256: `5df1c57cf244b3dced9d9a0389b9ef06f9c12711bcf586b6feebafce1854ddf6`.
