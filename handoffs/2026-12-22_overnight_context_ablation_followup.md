# Frozen NQ overnight-context ablation follow-up

## Fixed candidate

1m standard-OHLC Supertrend(14, 3.5) flips, confirmed 20m Heikin Ashi Supertrend(14, 3.5) direction gate, 20-point target, 80-point initial risk cap, and 360-minute spacing. Every variant trades the same regular 1m OHLC tape with the same costs and exits. Only the history used to calculate the 1m Supertrend and 20m HA gate changes.

The full-ETH cell uses all observed 1m bars except the 17:00–18:00 ET maintenance interval. The RTH cell uses only weekday 09:30–16:00 bars. Pine explicitly requests ETH for its 20m HA gate; its 1m Supertrend inherits the chart session, which is not recorded in the source CSV.

## Results

| 1m history | 20m HA history | Split | Trades | Wins | Win % | PF | Net $ | Avg win $ | Avg loss $ | Max close DD $ | Trades / 5 sessions | Sharpe | Sortino | Calmar |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| eth 1m | eth 20mHA | all | 16 | 15 | 93.75% | 16.929 | 5575.00 | 395.00 | -350.00 | 350.00 | 5.00 | 29.698 | 63.215 | 385.744 |
| eth 1m | eth 20mHA | train | 11 | 10 | 90.91% | 11.286 | 3600.00 | 395.00 | -350.00 | 350.00 | 5.00 | 23.129 | 49.231 | 356.692 |
| eth 1m | eth 20mHA | holdout | 5 | 5 | 100.00% | — | 1975.00 | 395.00 | 0.00 | 0.00 | 5.00 | — | — | — |
| rth 1m | eth 20mHA | all | 17 | 14 | 82.35% | 1.986 | 2745.00 | 395.00 | -928.33 | 1995.00 | 5.31 | 5.218 | 6.851 | 26.662 |
| rth 1m | eth 20mHA | train | 12 | 9 | 75.00% | 1.276 | 770.00 | 395.00 | -928.33 | 1995.00 | 5.45 | 1.821 | 2.318 | 9.630 |
| rth 1m | eth 20mHA | holdout | 5 | 5 | 100.00% | — | 1975.00 | 395.00 | 0.00 | 0.00 | 5.00 | — | — | — |
| eth 1m | rth 20mHA | all | 16 | 14 | 87.50% | 4.686 | 4350.00 | 395.00 | -590.00 | 795.00 | 5.00 | 12.522 | 19.544 | 120.188 |
| eth 1m | rth 20mHA | train | 11 | 10 | 90.91% | 10.260 | 3565.00 | 395.00 | -385.00 | 385.00 | 5.00 | 21.876 | 44.320 | 319.762 |
| eth 1m | rth 20mHA | holdout | 5 | 4 | 80.00% | 1.987 | 785.00 | 395.00 | -795.00 | 795.00 | 5.00 | 4.683 | 7.010 | 60.760 |
| rth 1m | rth 20mHA | all | 18 | 16 | 88.89% | 3.657 | 4370.00 | 375.94 | -822.50 | 895.00 | 5.62 | 11.225 | 18.012 | 107.419 |
| rth 1m | rth 20mHA | train | 13 | 12 | 92.31% | 5.913 | 3685.00 | 369.58 | -750.00 | 750.00 | 5.91 | 19.140 | 49.684 | 172.142 |
| rth 1m | rth 20mHA | holdout | 5 | 4 | 80.00% | 1.765 | 685.00 | 395.00 | -895.00 | 895.00 | 5.00 | 3.770 | 5.434 | 45.885 |

## Signal differences

The signal comparison shows how much the RTH 1m flip set changes when the 1m indicator is recomputed without ETH bars. The four trade cells separate that effect from the higher-timeframe 20m HA gate.

```json
{
  "eth_1m__rth_20mHA_vs_full_eth_baseline": {
    "baseline_only_entries": 11,
    "baseline_trade_count": 16,
    "common_entry_pnl_changed_count": 0,
    "comparison_only_entries": 11,
    "comparison_trade_count": 16,
    "same_direction_entry_timestamp_count": 5
  },
  "one_minute_signal_set_full_vs_rth": {
    "full_eth_1m_rth_flip_signals": 119,
    "full_eth_only_timestamps": 17,
    "rth_only_1m_flip_signals": 118,
    "rth_only_only_timestamps": 16,
    "same_timestamp_opposite_direction": 0,
    "same_timestamp_same_direction": 102,
    "signal_timestamp_jaccard": 0.7555555555555555,
    "union_timestamp_count": 135
  },
  "rth_1m__eth_20mHA_vs_full_eth_baseline": {
    "baseline_only_entries": 9,
    "baseline_trade_count": 16,
    "common_entry_pnl_changed_count": 0,
    "comparison_only_entries": 10,
    "comparison_trade_count": 17,
    "same_direction_entry_timestamp_count": 7
  },
  "rth_both_vs_full_eth_baseline": {
    "baseline_only_entries": 13,
    "baseline_trade_count": 16,
    "common_entry_pnl_changed_count": 0,
    "comparison_only_entries": 15,
    "comparison_trade_count": 18,
    "same_direction_entry_timestamp_count": 3
  }
}
```

## Provenance and limits

- 1m source: `/workspace/user_nq_chart_exports/NQ1!_1_3.csv` — SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`, 22068 rows.
- Native 20m HA source: `/workspace/user_nq_chart_exports/NQ1!_9.csv` — SHA-256 `791b48fbe0c50397537d39c25a91fd509093fb722ba4835cc3abc739c8f6817c`, 20196 rows.
- Sample: 16 observed RTH dates; 70/30 split is 11 train / 5 holdout, but this tape already entered a 14,400-setting search.
- This is a fixed-parameter context ablation, not evidence of a causal overnight edge or long-run profitability. The historical 20m context export and the 1m CSV do not carry the TradingView chart-session preference.
- Entry, exit, OHLC ambiguity, slippage, and commissions are simulated; queue priority and actual top/bottom-tick fills are not known.
- Annualized Sharpe, Sortino, and Calmar are unstable with only 5–16 sessions.
