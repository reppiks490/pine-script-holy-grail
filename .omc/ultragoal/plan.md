# Ultragoal Plan: Pine Script Holy Grail

## Objective

Produce a reliable standard-OHLC 1-minute NQ Pine strategy that meets the contract in `docs/GOAL_SPEC.md`, and support any performance claim with TradingView compilation, realistic costs, and an untouched chronological holdout.

## Ordered Goals

| ID | Goal | Acceptance evidence | Status |
|----|------|---------------------|--------|
| G001 | Make the current Pine candidate's simulation and session handling explicit and safe | Explicit 10% illustrative margin, filled-entry cooldown, ready HTF values, close-deadline catch-up, preserved alert payloads | Complete in working tree; TradingView compile still pending |
| G002 | Make local QA repeatable and reports accurate | Research suite runs with external-data checks explicitly skipped; drawdown percentage uses contemporaneous peaks; weekly reporting excludes partial weeks from the minimum | Complete in working tree |
| G003 | Verify the candidate in TradingView | Pine v6 compilation and one-contract order-fill parity on the intended standard 1-minute NQ symbol | Local PineTS and line-based checks pass on the screened September export; native TradingView compile and broker-emulator parity remain blocked by Cloud browser startup failure |
| G004 | Qualify the performance goal | Untouched 1-minute NQ holdout clears accuracy, full-week frequency, target, PF, drawdown, and risk criteria after costs | Blocked: NQZ6 stress, the 60-case bracket/spacing sensitivity, and the other session's 59-week NQ/MNQ baseline fail accuracy/PF; untouched future data and TradingView compile remain pending |

## Current Evidence

- The existing 14,400-setting screen leader returned 15/16 wins overall and 10/11 in training; the later five-trade slice was used during screening.
- Existing 5-minute MNQ proxy and short Yahoo stress samples do not establish the 1-minute NQ goal.
- The current Pine source has not been compiled in TradingView.
- A Cloud browser compile attempt failed with `the gaas-browser node_repl sandbox cannot be disabled`; no Pine compiler result was obtained.
- The 10% strategy margin is an illustrative emulator assumption, not a broker margin quote.
- Massive NQZ6 1m stress result (2026-10-01 through 2026-12-11): 58 trades, 81.03% wins, PF 1.151; the later 16-session split was 73.68% wins, PF 0.703 and -$2,335.
- Massive bracket/spacing sensitivity: zero of 60 settings passed the combined 92% / PF2.1 / three-trades-per-five-sessions screen in the full, train, or later slice.
- Other Codex session's 59-week development baseline: NQ at 2 ticks 221/323 wins (68.42%), PF0.9674, -$2,900; MNQ at 2 ticks 215/323 (66.56%), PF0.7778, -$2,146. Its report is on remote branch `codex/pine-order-tick-parity-20261222`; the data files are outside this workspace and the period is development data.
- Audit of the full user-owned chart archive found no additional standard-OHLC NQ 1-minute period: the other 1m exports overlap the existing September tape, follow Heikin Ashi, or have undocumented nonmatching OHLC. See `handoffs/2026-12-22_user_archive_1m_coverage_audit.md`.
- The current Pine source matched the other session's PineTS runtime against both the screened September export (16 trades, 88,272 plot values) and the full NQZ6 stress tape (58 trades, 283,980 plot values). The local validator reported zero diagnostics and zero PineTS warnings; TradingView compilation and native collision/fill parity remain open. See `handoffs/2026-12-23_local_pine_runtime_crosscheck.md`.
- A new 8-mode HTF gate screen on the 52-session NQZ6 stress sample found no full-window 92% / PF2.1 pass for either the frozen defaults or prior training-ranked TP13/risk40/480m profile. The no-gate later split was strong but its training split failed; all 10 full ET weeks had at least three trades. The detailed result is in `handoffs/2026-12-23_massive_nq_1m_htf_gate_sensitivity.md`.
- A 480-case joint HTF/target/risk/cooldown screen found zero full-window and zero training passes. The top training-ranked row fell to 68.75% / PF0.552 on the later split; 22 later-split rows passed numeric thresholds only on that already-seen period. See `handoffs/2026-12-23_massive_nq_1m_joint_gate_bracket_screen.md`.
- Post-roll NQH7 1m stress through Dec 21 returned 5/6 wins, PF1.223, +$360, and $1,615 drawdown over six complete RTH sessions; Dec 22 was partial and excluded. Its aggregate metrics match Yahoo NQ=F, but three trade details differ. See `handoffs/2026-12-23_nqh7_postroll_stress.md`.
- The 30-case NQZ6 ORB alternative screen found zero full-window or training passes. The best full row had 92.16% wins but PF1.346 with median 191.5-point risk; a later-only row failed training. See `handoffs/2026-12-23_massive_nqz6_orb_alternative.md`.
- A 15m ORB target sweep (13–50 points) also found zero full-window or training passes across 84 combinations; seven passed only on the already-seen later split. The top full/train row still had median 191.5-point initial risk. See `handoffs/2026-12-23_massive_nqz6_orb_target_sensitivity.md`.
- The 60-case ORB range-length screen had one training-only pass (30m, no gate, outer stop: 96.97% / PF19.429) that collapsed to PF0.230 and -$9,380 later; there was no full-window pass. See `handoffs/2026-12-23_massive_nqz6_orb_range_sensitivity.md`.
- The 72-case ORB time-exit screen had zero full passes; four training-only and nine later-only passes were split-dependent. Focused tests cover time-exit and target ordering, while native TradingView close-fill parity remains open. See `handoffs/2026-12-23_massive_nqz6_orb_time_exit.md`.
- The frozen Supertrend candidate's ten maximum-hold settings had zero full, training, or later passes on NQZ6. Best full PF was 1.345 at 15 minutes; the later split was PF0.772. See `handoffs/2026-12-23_nqz6_supertrend_time_exit.md`.
- A separate screened lead (14/3.0, 10m+20m+60m gate, TP13, risk100, 480m) has a strict 09:30 boundary guard and matches local PineTS/Python in both chart-session modes on NQZ6. The 52-session result is 42/43 wins, PF11.769, but the later split was seen and the Wilson lower bound is 87.94%. See `handoffs/2026-12-23_screened_lead_rth_session_parity.md`.
- Q1 NQH6 transfer testing found the screened lead at 42/49 wins and PF1.502; the sole NQH6 full pass failed train and transferred to NQZ6 at PF0.864. No candidate passed across both contracts. See `handoffs/2026-12-23_nqh6_q1_lead_transfer.md`.
- Cross-quarter transfer pooled the screened lead at 141/159 wins (88.68%) and PF1.739 across NQH6 Q1, NQM6 Q2, NQU6 July, and NQZ6 Q4; one of 34 full ET weeks had fewer than three trades. See `handoffs/2026-12-23_screened_lead_quarter_transfer.md`.
- The top 20 NQH6 training-ranked profiles, the NQH6 full-pass row, and the NQZ6 lead were transferred across the same four windows. None passed pooled thresholds; no profile passed full-window thresholds in more than one period. See `research/massive_nq_lead_top_profile_transfer_2026.json`.
- The same lead pooled 141/159 wins (88.68%) and PF1.739 across NQH6 Q1, NQM6 Q2, NQU6 July, and NQZ6 Q4, with one of 34 full ET weeks below three trades. It fails the cross-quarter contract. See `handoffs/2026-12-23_screened_lead_quarter_transfer.md`.

## Next Probe

Compile the revised source in TradingView, confirm a one-contract NQ fill under the selected strategy Properties, and reconcile an untouched 1-minute data period against the research ledger. Keep the goal active until those checks clear.
