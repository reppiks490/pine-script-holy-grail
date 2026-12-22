# Massive NQ 1m front-month stress replay — 2026-12-22

## Purpose

This handoff records a new one-minute futures-feed stress replay for the frozen ICARUS candidate. It is intended to give the next Codex session the complete provenance and continuation state. It does not certify the strategy as meeting the performance goal.

## Candidate and run

- Pine candidate: `pine/icarus_free_1m_supertrend_candidate.pine`
- Research runner: `research/massive_nq_front_month_1m_stress.py`
- Derived result: `research/massive_nq_1m_stress_NQZ6_2026-10-01_to_2026-12-11.json`
- Python model: `research/nq_1m_supertrend_ride_research.py`
- Frozen settings: standard 1m NQ; 1m Supertrend ATR 14/factor 3.5; previous completed 20m Heikin Ashi Supertrend gate; TP20; max initial risk80; 360-minute fill-based spacing; two ticks slippage; $2.50/side commission; $20/point.
- The Pine stop-distance conversion includes a `1e-10` float-boundary tolerance, matching the other Codex session's Pine-order tick-rounding change.
- The replay derives 20m Heikin Ashi candles from Massive 1m standard OHLC and maps the previous completed 20m bar to each 1m open.
- The replay filters entry signals using the Pine one-minute close buffer. It applies the 2026-11-27 13:15 ET CME close.
- The replay uses the Pine-order-aligned Python model: next-open fills, signal-close-projected relative entry-bar brackets, fill-based stop rebasing for surviving trades, stop-first OHLC ties, fill-time cooldown, and stored session-close deadlines. Eighteen entry-bar stop levels differ from the legacy fill-based model.

## Data provenance and roll

Data was retrieved from Massive's futures aggregate endpoint `/futures/v1/aggs/{ticker}`, one-minute resolution. The local export is outside the repository at:

`/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv`

SHA-256: `5af899d350d9bc2a5195882265c12efff34b5f15e2ea5595e9626bcb60dd34f3`

The combined file has 79,123 rows: 77,088 NQZ6 and 2,035 NQH7. The stress runner filters to NQZ6 session_end_dates 2026-10-01 through 2026-12-11 (70,995 bars; 52 RTH sessions). That stops before NQH7 volume overtook NQZ6 on 2026-12-14, avoiding a contract roll in the primary result. The file includes NQH7 rows for 2026-12-21/22, but they are not part of this replay. Raw bars are not stored in this public repository.

## Results

| Window | Sessions | Trades | Wins | Win rate | Wilson 95% interval | PF | Net | Trade-close DD |
|--------|---------:|-------:|-----:|---------:|---------------------|---:|----:|---------------:|
| Full NQZ6 sample | 52 | 58 | 47 | 81.03% | 69.15–89.07% | 1.151 | +$2,430 | $7,935 |
| Train, first 70% | 36 | 39 | 33 | 84.62% | 70.27–92.75% | 1.576 | +$4,765 | $3,425 |
| Later 30% | 16 | 19 | 14 | 73.68% | 51.21–88.19% | 0.703 | -$2,335 | $6,680 |

The full sample averaged 5.58 trades per five sessions. Each of the ten complete ET weeks in the sample had at least three trades. This meets the frequency floor in this sample but exceeds the 160–200 annual pace target when annualized. Accuracy and PF miss the goal, and the later split is negative.

The period overlaps dates that earlier work examined with coarser 5m data. Treat this as a new-feed stress replay, not an untouched final holdout. At 10% simulated margin, the order model estimates a maximum $63,115.50 margin requirement and minimum $36,655 headroom against $100,000 closed equity. It reports these values but does not enforce order rejection or liquidation; they are not broker requirements. TradingView compilation and emulator parity remain unverified.

## Bracket/spacing sensitivity

`research/massive_nq_1m_bracket_sensitivity.py` screened 60 combinations of TP13/15/20/25/30, risk caps40/60/80/100, and cooldowns240/360/480 while holding Supertrend(14,3.5) and the previous-completed 20m HA gate fixed. Zero rows passed the combined 92% win-rate, PF2.1, and three-trades-per-five-sessions screen in the full, training, or later split. Ranking used training PF only; later metrics are for transfer analysis.

- Best training-PF row: TP13/risk40/480m, 31/36 wins (86.11%), PF1.940, +$3,830 in training; 12/16 wins (75.00%), PF0.939, -$200 in the later split.
- Another later-split leader, TP15/risk100/480m, returned 14/16 wins (87.50%) and PF1.332 in the later slice, while training was 32/36 (88.89%) and PF1.846.

The screen does not identify a setting that meets the user's performance contract. It used the same dates as earlier 5m research and must not be presented as an untouched final holdout. Derived output: `research/massive_nq_1m_bracket_sensitivity_2026-10-01_to-2026-12-11.json`.

## Session schedule evidence

Massive's NQ schedule shows the 2026-11-26 halt at 13:00 ET and the 2026-11-27 close at 18:15 UTC (13:15 ET). The Pine input now includes `2026-11-26@13:00` and `2026-11-27@13:15`. The NQZ6 export jumps from 2026-11-11 14:59 ET to 19:00 ET, while the exchange schedule lists a 17:00 ET close; this is a data gap, not a verified early close. A RTH-only chart may only perform the stored-deadline catch-up on the next chart bar. The `2026-09-07@13:00` override is retained from the user export; the Massive schedule query returned no record for that holiday.

## Reproduction

1. Ensure the combined Massive CSV exists at the path above.
2. From the repository root, run:

   ```bash
   python -B research/massive_nq_front_month_1m_stress.py
   ```

3. The runner filters to NQZ6 and writes the derived JSON result at the path above.

If the file is unavailable in another account's workspace, fetch the four Massive aggregate ranges again:

- NQZ6: `2026-10-01 <= window_start < 2026-11-01`
- NQZ6: `2026-11-01 <= window_start < 2026-12-01`
- NQZ6: `2026-12-01 <= window_start < 2026-12-19`
- NQH7: `2026-12-19 <= window_start < 2026-12-23`

Use `resolution=1min`, sort by `window_start.asc`, and preserve contract ticker, session_end_date, and the nanosecond timestamp in the local export. Do not add raw bars to the repository.

## Current repo state

- Current Pine hash: `71253d427d8f20b3a38ecdb50475946b508a0f653f14ea5285505cb049b59dc2`
- Research suite: 27 tests, 26 passed, one skipped for the absent external NQ 100-tick CSV.
- `git diff --check` is clean.
- Pine compile is still unverified in TradingView. The Cloud browser failed at startup with `the gaas-browser node_repl sandbox cannot be disabled`; a retry in this session returned the same error. Use a session with working TradingView/browser access to compile and compare fills.
- The goal remains active: get a genuinely untouched 1m NQ period and compile/reconcile the revised Pine strategy before claiming the performance thresholds are met.

## Skills and continuation state

- Six OMC workflows from `yeachan-heo/oh-my-claudecode@v4.15.7` are available: `deepinit`, `deep-dive`, `deep-interview`, `ultragoal`, `ultraqa`, and `ultrawork`. The cloud skill registry did not expose them, so this session installed project-local copies under `.agents/skills` and used Ultragoal, UltraQA, and UltraWork for the current handoff and checks. DeepInit, Deep Dive, and Deep Interview outputs are preserved in the repository. The Superpowers platform plugin is also available. If another Codex account does not see the OMC workflows, install them with:

  ```bash
  npx --yes skills@latest add yeachan-heo/oh-my-claudecode@v4.15.7 \
    --skill deepinit --skill deep-dive --skill deep-interview \
    --skill ultragoal --skill ultraqa --skill ultrawork \
    --global --agent codex --copy --yes
  ```

- Superpowers is the available platform plugin. The prior session used its brainstorming and code-review workflow; the working-tree review found no remaining important issues.
- DeepInit generated the repository `AGENTS.md` hierarchy. Ultragoal plan and append-only ledger are in `.omc/ultragoal/`; the three-lane trace is in `.omc/specs/deep-dive-trace-pine-script-holy-grail.md`; interview resume data is in `.omc/state/deep-interview-state.json`.
- The prior in-chat validation-input prompt is still unanswered. It asks for an untouched 1m NQ export or TradingView compile/replay results. Do not repeat the broad scope question; use the repository contract and this handoff as the working scope.
- Massive scratch workspaces expire. The local combined CSV above is the durable copy for this workspace. If it is absent after switching accounts, re-fetch using the four query ranges in the Reproduction section.

## Other Codex session branch

The other session's remote branch is `codex/pine-order-tick-parity-20261222` at `f82d3d6f77ce57fa37ac7fa90045f1551f830bbf`; its base work is in `codex/pine-order-model-replay` at `b26d1aa7e95c675001f2775331a34253cf464cf2`. There was no PR when checked. I manually integrated its Pine stop-rounding epsilon and a static regression check into this workspace; I did not merge its broad research branch.

That branch's `handoffs/2026-12-22_long_baseline.md` reports a 59-week development baseline from 2024-09-23 through 2025-11-07. At 2 ticks, NQ was 221/323 wins (68.42%, Wilson 63.16–73.25%), PF0.9674, and -$2,900; MNQ was 215/323 (66.56%), PF0.7778, and -$2,146. The 4-tick runs were also negative. It reports 58/58 NQ and 59/59 MNQ weeks at three or more trades, but about 284.7 trades per 52 weeks, above the 160–200 pace target. Those data and derived outputs are not in this workspace, and the report labels them development data, not a final holdout.

| Contract / slippage | Wins / trades | Win rate | PF | Net | Avg win / loss | Trades / 52 weeks |
|---|---:|---:|---:|---:|---:|---:|
| NQ / 2 ticks | 221/323 | 68.42% | 0.9674 | -$2,900 | $389.66 / -$872.70 | 284.7 |
| NQ / 4 ticks | 219/323 | 67.80% | 0.9253 | -$6,910 | $391.07 / -$889.95 | 284.7 |
| MNQ / 2 ticks | 215/323 | 66.56% | 0.7778 | -$2,146 | $34.95 / -$89.44 | 284.7 |
| MNQ / 4 ticks | 211/323 | 65.33% | 0.7170 | -$2,909 | $34.94 / -$91.79 | 284.7 |

The branch's separate `accuracy_evidence_gate.md` notes that 92% observed accuracy in 160–200 trades still has a 95% Wilson lower bound below 92%. If the user wants that stricter rule, the approximate observed counts needed are 154/160 or 192/200. The repository's `GOAL_SPEC.md` asks for enough trades and Wilson intervals but does not explicitly require the Wilson lower bound itself to be at least 92%; ask the user before treating this stricter calculation as a hard gate.

The same remote branch contains an Initial Balance midpoint experiment. Stage A matched 11/13 first breaks on the same 15-session development sample (84.62%; Wilson 57.77–95.67%). Stage B's gated trade variants cleared 0/5 development checks; the best displayed variant was 5/7 wins, PF1.212, +$345, with the full-week frequency check passing in only 1/3 covered weeks. The handoff rejects it as a candidate. A separate F4DE sweep/time/cross-asset screen was also marked no-go because its ingredients overlap prior rejected families and the available dates are not forward data.

The same remote branch's `research/pine_runtime/summary.json` reports zero local validator diagnostics and zero pinets warnings, plus exact match to its two Python session modes on the September sample. It explicitly says `tradingview_compiled: false`; these are local runtime checks, not TradingView compilation. The branch contains much broader research (72 changed files); use its exact reports as evidence and merge only reviewed, relevant changes.

## Next steps

1. Check the combined working-tree diff and preserve the new regression test and AGENTS files.
2. Use a Codex session with working TradingView/browser controls to compile the strategy on the intended standard 1m NQ symbol and verify that the one-contract order is accepted with the 10% illustrative strategy margin. The prior Cloud browser attempt failed with the runtime error above.
3. Reconcile fills, stop/target levels, and close handling against the Python model.
4. Obtain a future untouched 1m NQ period after 2026-12-22. Freeze the parameters before using it; do not tune against the Massive stress result.
5. Keep the script labeled as a research candidate until the full performance contract clears.
