# NQZ6 ORB maximum-hold sensitivity — 2026-12-23

## Scope

Test whether a fixed maximum holding time reduces the ORB strategy's large stop losses. The 13-point target stays fixed. The screen covers 15m/30m ranges, no gate/20m HA gate, opposite-edge/midpoint/40-point-cap stops, and no timer or 15/30/60/120/240-minute limits.

## Execution rule

Stop and target touches are processed first, with stop-first same-bar ordering. If neither has filled by the time limit, the research replay closes at the confirmed bar close with two ticks adverse slippage. A Pine deployment would need an immediate close order at that bar close. This native behavior is not yet verified in TradingView.

## Results

The 72 combinations produced **zero full-window passes, four training passes, and nine later-split passes** for 92% wins, PF2.1, and at least three trades per five RTH sessions. No setting passed on the full sample.

The four training passes are all the 30m no-gate ORB with the opposite-edge stop and no/60/120/240-minute timer. They share 96.97% wins in training, but later-split accuracy stays at 78.57% and PF ranges from 0.204 to 0.291. The 15m no-gate ORB produces several later-only passes; for example, the 15-minute time limit scores 93.33% / PF4.728 later, but only 83.33% / PF0.907 in training and 86.27% / PF1.222 full.

The timer does not remove the train/later split reversal. No ORB variant is promoted to Pine.

## Reproduction

Run `python -B research/massive_nqz6_orb_time_exit_sensitivity.py` when the Massive export is available at `/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv`. The script writes `research/massive_nqz6_orb_time_exit_sensitivity_2026-10-01_to_2026-12-11.json`. The focused `research/test_orb_time_exit.py` tests the close timing and target-before-timer ordering.

This reuses the NQZ6 development/stress period; it is not an untouched final holdout. The ORB runner's last-observed-RTH-bar close still needs separate parity validation.
