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
- The screened lead was transferred across 249 2025 front-month NQ 1m sessions: 169/221 wins (76.47%, Wilson 95% interval 70.46–81.58%), PF1.003, +$135, $8,460 session-close DD, and 4.44 trades per five sessions. All 51 counted full ET weeks had at least three trades, but accuracy and PF failed. The 48-case fixed-signal TP/risk screen had zero full/train/later passes. See `handoffs/2026-12-23_nq_2025_front_month_transfer.md`.
- A 3,456-setting NQH5 Q1 training-ranked profile screen transferred its top 20 rows across the full 2025 active-front-month chain. None passed full-year, train, or later-split thresholds. See `research/massive_nq_2025_top_profile_transfer.json`.
- A predeclared overnight-direction gate using the 18:00-to-08:29 ET drift did not help: every mode fell below the three-trades-per-five-sessions pace, all had PF below 1.02, and 22–31 full ET weeks fell below three trades. See the overnight ablation in `research/massive_nq_2025_lead_transfer.json`.
- Long-only and short-only signal-side ablations both failed the 2025 pace floor: 2.49 and 2.25 trades per five sessions, with 25 and 31 full ET weeks below three. Neither improved the full-year accuracy/PF contract; see `research/massive_nq_2025_lead_transfer.json`.
- A 30-case ORB screen and 24-case first-gate-aligned-break follow-up on the 2025 RTH bars had zero full/train/later passes. The best cell was 92.86% / PF1.998 but only 1.69 trades per five sessions; extending signal time raised pace but left 14–21 full ET weeks below three. See `research/massive_nq_2025_orb_transfer.json`.
- A 40-case no-HTF opening-gap fade screen also had zero full/train/later passes; best full PF was 0.851 with 84.35% wins and 4.62 trades per five sessions. See `research/massive_nq_2025_gap_fade_screen.json`.
- A 27-case RSI(2) cross-back screen with no/20m/full HTF gates and 20/40/80-point stops had zero full/train/later passes; best full was 74.58% / PF1.009. See `research/massive_nq_2025_rsi2_screen.json`.
- A 36-case volume-weighted VWAP-reclaim screen had zero full/train/later passes; best full was 86.23% / PF1.405 with 11 full ET weeks below three trades. See `research/massive_nq_2025_vwap_reclaim_screen.json`.
- A 60-case overnight-range breakout screen had zero full/train/later passes; the best full row was 77.83% / PF1.079 with 4.26 trades per five sessions and three weeks below three. See `research/massive_nq_2025_overnight_range_screen.json`.
- A 20-case causal break-even stop grid (trigger4/6/8/10/13, lock0/1/2/4 points) had zero full/train/later passes. Its top training setting (trigger6/lock2) fell to 72.40% / PF0.978 full and 65.71% / PF0.726 later. The manager remains research-only.
- A 10-case maximum-hold exit grid (none or 5–120 minutes) had zero full/train/later passes; the top training-ranked 30m exit was 76.02% / PF0.979 full and 74.29% / PF0.810 later. No timer is added to Pine.
- The screened lead and Massive replay calendar now include observed 2025–2026 early closes. The static regression check passes; the default lead settings and measured performance remain unchanged.
- Current screened-lead hash `6eff41f78aa7ce225f33a9efc2cf6416bb8f526f4d445a3e6f5bb9bd51e52898` passed the local line-based Pine validator and PineTS on 5,520 NQZ6 bars: zero diagnostics, zero warnings, 22,080 plot slots, and four exact ledger rows versus the extended-chart Python replay. The previous revision had full 70,995-bar/43-trade local parity; the latest revision has not been rerun on that full tape. Native TradingView and RTH-chart parity remain open.
- Native TradingView compile is still unavailable in this environment: cloud browser startup returned `the gaas-browser node_repl sandbox cannot be disabled`, and LocalCommander reported its paired device offline. Local Python/PineTS evidence remains distinct from native TradingView verification.
- The NQZ6 2026 Massive source has no 1m bars from 15:00 to 16:00 ET on Veterans Day, while CME lists normal trading. The false 15:00 close override was removed; the screened lead's trade exited at 11:26, but other profiles open across the gap remain unverified.
- The same lead pooled 141/159 wins (88.68%) and PF1.739 across NQH6 Q1, NQM6 Q2, NQU6 July, and NQZ6 Q4, with one of 34 full ET weeks below three trades. It fails the cross-quarter contract. See `handoffs/2026-12-23_screened_lead_quarter_transfer.md`.

## Next Probe

Explore a distinct causal signal family or predeclared market-state filter using the 2025 and 2026 front-month data, while preserving the current lead as unqualified. Separately retry native TradingView compile/fill parity when a browser device is available; the lead still needs an untouched forward 1-minute holdout.
