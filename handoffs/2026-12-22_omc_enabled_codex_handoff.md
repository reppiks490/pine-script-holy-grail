# ICARUS continuation checkpoint · 22 December 2026

**Working branch** `codex/pine-order-model-replay` in [reppiks490/pine-script-holy-grail](https://github.com/reppiks490/pine-script-holy-grail). Check the branch tip for newer results before starting work. [Workflow setup](2026-12-22_plugin_availability_and_use.md) explains what is installed, archived or host-dependent.

## Paste this into either assisting session

> Continue ICARUS in reppiks490/pine-script-holy-grail. Fetch the latest workshop branch, read AGENTS.md, docs/GOAL_SPEC.md, the active continuation handoff and the latest experiment ledger, then use an isolated branch. Keep the entire goal. Use Superpowers, DeepInit, Deep Dive, Deep Interview when necessary, Ultrawork, UltraGoal, UltraQA and an independent deep code review where available. Record actual tools and evidence. Pick the assignment below for your session. Avoid duplicating another agent's experiment. Commit your own code, tests and concise handoff to the workshop with the parent revision, inputs, costs, data fingerprints, split dates, exact run command, outcomes and next decision.
>
> Build a compact Pine v6 strategy for TradingView Free. Execute from standard one-minute candles. Map confirmed 10m and 20m HA Supertrends and higher-timeframe context with useful plots even while flat. Separate 18:00–08:30 ET overnight information, overnight trading and RTH signals. Test causal time and price levels, volume, cross-asset dislocations and known release times. Use regular fills, confirmed signals, next executable open, tick-rounded orders, honest timing, no pivot backdating and no overlapping positions. Leave at least four hours between entries on the same ET date. Try 13+ NQ points and larger targets including 100 and 150. Scale other markets economically.
>
> Score profitable closed positions after fees and slippage. Require at least 92% with meaningful independent support, aim for 95%, stretch 97%, at least three completions every full week, 160–200 annually, PF at least 2.1 with 2.1–3.7 practical and 9 aspirational, positive expectancy and low drawdown. Report the earlier 85–87% high-count tier separately. Report uncertainty, tails, weekly misses including zeroes, trade and marked drawdown, payoff, risk-adjusted ratios, cost stress and independent splits. Keep an untouched evaluation period until rules are frozen. Do not optimize on it. Never treat a selected short replay, synthetic price, transcript, fitted threshold or simulated trade as live evidence. Do not publish private inputs, credentials, raw market feeds or full transcripts. No account changes, paid feeds or real orders.

**Session A · signal research.** Implement a distinct, executable hypothesis in an isolated research folder. Test indicator interactions and realistic exits on development data. Count genuinely different entries and portfolios as well as the raw combinations. Record failures as well as winners. Include the simplest equivalent Pine rule, its availability time and the cost at which it ceases to work.

**Session B · independent challenge.** Match the same proposed rules to regular candles and sequence-stamped prints. Check timezone, settlement, expiry, roll, gap, identical timestamps, latency, target penetration, same-bar collisions, trade spacing, holiday weeks, margin and live versus historical behavior. Verify plots, entries, fills and exits separately. Check compilation in TradingView if available. Return the smallest failing example for every discrepancy. Do not change the thresholds or unlock the reserve.

## Evidence to resume from

- [Long baseline](2026-12-22_long_baseline.md) rejects the [initial compact preset](../pine/icarus_free_1m_supertrend_candidate.pine). NQ won 221 of 323 (68.42%, Wilson 63.16–73.25%) with PF 0.9674, net −$2,900 and $16,592.50 maximum minute-close drawdown over 59 calendar weeks. MNQ lost $2,146 on overlapping dates. Four ticks of slippage worsened both. The same settings had [15 wins from a selected 16 trades](2026-12-22_pine_order_model_finalist_replay.md).
- [Stage B](2026-12-22_ib_midpoint_stage_b_replay.md) is an exploratory conversion of an initial-balance forecast into actual trades. Check it against the [review](2026-12-22_ib_stage_replay_code_math_review.md) and regression suite. A correct directional call can still result in a stopped-out position.
- [Screen recordings](2026-12-22_user_icarus_screen_recordings_review.md), [public captions](2026-12-22_f4de_public_captions_review.md) and [rule synthesis](2026-12-22_f4de_caption_rule_synthesis.md) preserve the original settings and possible mechanisms. The 12 public caption tracks are available locally. Full video/audio playback has not been established. Do not assert a proprietary formula.
- [The original data inventory](2026-12-22_data_frontier_audit.md) predates the new public sources. Development starts with the two public minute series from 2024-09-16. The older NQ/MNQ files ending 2024-09-13 are reserved for one frozen historical confirmation. This is an earlier period, so it cannot establish future performance. Use the separate 2022 NQ/ES pair only up to 2022-11-11. The public 2026 tapes overlap prior research. Keep new runs clearly labelled.

## Reproduce the milestone

```sh
python -B -m unittest discover -s research -p 'test_*.py'
python -B research/long_baseline.py --data-dir ../nq-public-research/development
ICARUS_DATA_ROOT=/path/to/authorized/exports python -B research/icarus_pine_order_model_replay.py
```

The long runner expects the derived `nq_1m.csv` and `mnq_1m.csv` on the same date basis as the published digests. The last command verifies three extracted files in `user_nq_chart_exports` against `user_multi_chart_exports.zip`. It requires the user's originals. The public regression suite uses small fixtures. Preserve later handoffs alongside this checkpoint.
