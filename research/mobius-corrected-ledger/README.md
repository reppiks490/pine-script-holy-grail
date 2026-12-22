# Corrected Mobius reversal trade ledger

This folder contains one locked-default replay of the Mobius reversal logic pasted in chat. The pasted source is an indicator, so it does not define a valid portfolio trade ledger. This replay supplies the requested one-position lifecycle and executable fill model without tuning inputs.

## Artifact hashes

| Artifact | SHA-256 |
|---|---|
| mobius_reversal_ledger.py | b6c4d456357a02fd87d13f5d5220850c6254d9747594583ff8f0e75bbd64ae66 |
| results.json | 22cdeaebc1c33a2142bb6cbb8f4080e23bec109f52cd07064ca669ca774b5620 |
| run-summary.json | 27d47f79fd95026135c7799f6d9901b1e84b5ff9f5c53d7374da82b98e590c16 |
| validation.log | 5ff17cd8a869a338c3c04b3cd66df75d4861467083fd10fbeea62ebd855aa4b2 |
| trades_nq_1m_short.csv | 741be16ad2b238b05cca90f87dbe05034387c531876114f45981ee0f0acf2b61 |
| trades_mnq_5m_long_proxy.csv | 1bc3f5158bbf1c9dee4a488ded344d3562aa7cd0970c09095f33d0eedbc5d341 |
| weekly_nq_1m_short.csv | 2f81bd7d534977312ea82771c72c8a42c49ba057b57726e1aadccd391007519a |
| weekly_mnq_5m_long_proxy.csv | d2e237dafc215541d1b412c3ab9a268d7756e78e228b558ad7c720360bfd19d7 |

## Result

The default pivot reversal produces frequent trades but weak outcomes under this causal ledger. It does not approach the requested accuracy or profitable risk profile on either sample.

| Sample | Split | Sessions | Trades / terminal results | Wins | Win rate (95% Wilson) | PF after costs | Net USD | Closed-equity max DD USD | Trades / observed week |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NQ 1m short | Full | 16 | 31 / 31 | 5 | 16.13% (7.09–32.63%) | 0.520 | -3,700.00 | 4,180.00 | 7.75 |
| NQ 1m short | Train | 11 | 21 / 21 | 2 | 9.52% (2.65–28.91%) | 0.488 | -2,775.00 | 3,255.00 | 7.00 |
| NQ 1m short | Later | 5 | 10 / 10 | 3 | 30.00% (10.78–60.32%) | 0.596 | -925.00 | 1,715.00 | 5.00 |
| MNQ 5m long proxy | Full | 515 | 834 / 834 | 250 | 29.98% (26.96–33.17%) | 0.844 | -5,508.00 | 7,358.00 | 7.94 |
| MNQ 5m long proxy | Train | 360 | 586 / 586 | 176 | 30.03% (26.46–33.87%) | 0.938 | -1,325.50 | 3,694.00 | 7.92 |
| MNQ 5m long proxy | Later | 155 | 248 / 248 | 74 | 29.84% (24.49–35.81%) | 0.698 | -4,182.50 | 4,968.50 | 7.75 |

NQ weekly trades were 10, 9, 10, and 2 across four observed ET ISO weeks; three of four weeks had at least three entries. MNQ averaged 7.94 entries per observed week; 104 of 105 observed weeks had at least three. High trade count did not translate into edge. PF is gross profits of net-positive trades divided by absolute net losses of net-negative trades, after modeled costs.

Terminal exit reconciliation:

- NQ: 22 initial stops, 4 stops after TP1, 2 stops after TP2, 1 stop gap, 2 TP3 exits; 31 terminal results.
- MNQ: 485 initial stops, 62 stops after TP1, 64 stops after TP2, 32 stop gaps, 44 TP3 exits, 147 RTH closes; 834 terminal results.

TP1 and TP2 are milestones only. No partial exits or wins are booked at those levels. A trade is counted as a win only when its terminal net PnL after costs is above zero.

## Locked inputs and execution definition

- N=2 left/right pivot confirmation. The pivot is the bar two bars earlier; a signal is knowable only after the current confirmation bar closes.
- Standard OHLC, all hours for pivot/ATR/zone state; weekday ET RTH entries only. The next recorded bar must open within the same ET date and before the RTH close.
- Fill at the next recorded bar open, with 2 adverse ticks (0.50 points) per executed side. The entry bar is scanned from its open.
- ATR(5) is Wilder RMA of true range, seeded with the first five true ranges. Entry stop is 1.0 ATR; TP1/TP2/TP3 are 1.5/2.5/4.0 ATR. Levels round to the nearest 0.25 point.
- TP1 moves break-even stop to the entry fill for the next bar. TP2 activates a 1.0 ATR trail for the next bar; trail ATR is held at the signal-time ATR as in the pasted code. TP3 is the only target exit.
- No overlapping trades. New pivot signals are ignored while a position remains open. The six-hour cooldown is measured between actual filled entry timestamps.
- Same-bar active-stop/target ambiguity resolves against the trade: the stop wins. A TP1/TP2/BE/trail state learned from a bar only affects the next bar. This prevents using the same candle's high to ratchet a stop and its low to claim that stop filled afterward.
- Stop gaps execute from the worse of open/stop, then receive 2 adverse ticks. Other exit triggers receive 2 adverse ticks as well, including TP limit exits; that target haircut is intentionally conservative and is not a queue-priority model.
- $2.50 commission per side. NQ uses $20/point. The MNQ proxy uses MNQ's $2/point economics; its dollar totals must not be presented as NQ PnL.
- RTH is 09:30–16:00 ET on weekdays with the explicit 2026-09-07 13:00 ET close shown in the user's research tape. No exchange holiday/early-close calendar is inferred.

The Mobius zone state is reproduced at default trend period 5, risk multiplier 0.7, and 0.25 proximity tolerance. Default “A+ Only” is false, so a single pivot is not filtered by zone proximity. As in the pasted signal code, zone proximity only breaks a simultaneous high/low pivot tie: take the side uniquely in-zone, otherwise skip both. Zone state is updated through the confirmation bar before that tie-break. Equal highs/lows are treated as pivot plateaus, following the inspected local Pine-compatible PIVOT implementation; TradingView tie semantics were not independently compiled here.

## Data, split, and limitations

- NQ: /workspace/user_nq_chart_exports/NQ1!_1_3.csv, 22,068 standard OHLC 1m bars, 2026-08-30 22:00 UTC through 2026-09-22 01:47 UTC, 16 observed RTH dates; SHA-256 ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d.
- MNQ proxy: /workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv, 140,609 standard OHLC 5m bars, 2024-09-20 04:05 UTC through 2026-09-18 21:00 UTC, 515 observed RTH dates; SHA-256 2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486.
- Chronological split is floor(70% of observed RTH dates) train and remainder later. The NQ split is 11/5 sessions with later starting 2026-09-15. The MNQ split is 360/155 sessions with later starting 2026-02-13. Trades are assigned by entry ET date.
- Weekly pace uses ET ISO weeks with at least one observed RTH date, including partial edge weeks. Wilson intervals are two-sided 95% score intervals for net-profitable trades; they are descriptive and assume independent Bernoulli outcomes, while trading outcomes can be serially dependent.
- Drawdown is maximum drawdown on closed-trade realized equity, starting at $0. It does not include intra-trade mark-to-market drawdown. The trade ledger records bar-close bookkeeping timestamps for OHLC exits; exact intrabar touch/fill times are unknown. Stop-gap exits use the bar open in the fill model.
- 5m MNQ is a cross-contract/timeframe proxy, not independent confirmation of NQ 1m performance. Both runs use OHLC ordering assumptions; there is no tick queue, spread, market depth, fill guarantee, or Pine broker-emulator parity claim.
- This is a single default replay, not a parameter sweep. It gives no evidence that changing unrelated inputs will improve performance.

## Lookahead and terminal-accounting checks

The runner's built-in checks passed:

1. Pivot is not exposed before two right-side bars exist.
2. Each actual trade has pivot confirmation index exactly two bars after its pivot bar.
3. Each actual entry index is exactly one recorded bar after signal confirmation.
4. Active stop wins same-bar stop/TP3 ambiguity.
5. TP1/TP2/BE/trailing changes activate only on the next bar.
6. Stop gaps use the opening price before adverse slippage.
7. Forced sample-end exit produces terminal PnL.
8. Filled trade count equals terminal ledger count on both datasets.

The complete report, runner, JSON, NQ/MNQ trade ledgers, weekly counts, and validation log are in [`research/mobius-corrected-ledger/`](../research/mobius-corrected-ledger/). Reproduce from the repository root with:

```bash
python -B research/mobius-corrected-ledger/mobius_reversal_ledger.py
```

## Files

- `mobius_reversal_ledger.py`: self-contained locked-default replay and built-in ordering checks.
- `results.json`: parameters, source hashes, full/train/later metrics, weekly counts, event counts, and every terminal trade.
- `trades_nq_1m_short.csv` and `trades_mnq_5m_long_proxy.csv`: trade-level ledgers.
- `weekly_nq_1m_short.csv` and `weekly_mnq_5m_long_proxy.csv`: observed-week entry counts.
- `run-summary.json`: concise execution output with the summary metrics and checks.
- `validation.log`: syntax, built-in checks, and independent ledger reconciliation.
