# Deep Dive Trace: pine-script-holy-grail

## Observed Result

The user wants the repository's Pine strategy to satisfy the goal contract in `docs/GOAL_SPEC.md`: standard OHLC 1-minute NQ execution, confirmed higher-timeframe context, at least 92% accuracy, at least three completed trades in every full ET week, a target of 13+ NQ points, PF at least 2.1 after costs, controlled drawdown, and TradingView compilation.

The current reference is `pine/icarus_free_1m_supertrend_candidate.pine`. It is a Pine v6 strategy with 1-minute Supertrend(14, 3.5), a confirmed 20-minute Heikin Ashi direction gate, a 20-point target, 80-point risk cap, and 360-minute spacing.

## Ranked Hypotheses

| Rank | Hypothesis | Confidence | Evidence Strength | Why it leads |
|------|------------|------------|-------------------|--------------|
| 1 | Pine's default margin prevents TradingView from filling a one-contract NQ order with the declared $100,000 capital | High | Strong | Pine v6 documents a 100% default margin. At the recorded NQ price of 29,409.75 and $20/point, one contract is $588,195 notional. The Pine strategy omits explicit margin settings; the Python simulator does not check buying power. |
| 2 | Session and fill-timing differences make the Pine execution differ from the research ledger | Medium | Strong for code differences; unverified in TradingView | The Pine close guard depends on an in-RTH bar at/after the close, cooldown starts at signal submission, and the initial bracket uses a signal-close projected entry. The Python runner uses the next bar open plus slippage and actual entry time. |
| 3 | Current performance is not supported by independent data, and some summary reporting overstates or understates evidence | High | Strong | The selected 1-minute row is 15/16 overall and 10/11 in training; its five-trade later slice was used in selection. No untouched 1-minute NQ holdout is available. The two-year 5-minute MNQ proxy is negative and is not direct 1-minute NQ evidence. |

## Evidence Summary by Hypothesis

- **Hypothesis 1:** The Pine declaration at lines 2–16 sets $100,000 initial capital and one fixed contract, without `margin_long` or `margin_short`. TradingView's Pine v6 migration guide states that the default long and short margin percentage is 100%. TradingView's strategy support page says futures notional is chart price multiplied by point value and that lowering margin permits a strategy to simulate positions with less capital. The Python simulator's `open_trade` function applies slippage, point value, and fees but has no buying-power check.
- **Hypothesis 2:** In the Pine source, `nextOpenInRTH` stops entries one minute before the configured close; `eodBar` also requires `inRTH`. If the final 15:59 bar is missing, a later bar has `inRTH == false`, so the close block may never run. Pine computes initial loss ticks from signal close plus two ticks, while the replay opens at the next bar's open plus slippage. Cooldown is recorded at signal submission even if the order is rejected or delayed. The current 10m/20m/60m HTF expressions use a previous completed HTF bar with lookahead on; this appears aligned with the research's completed-bar design, but TradingView compilation and replay are absent.
- **Hypothesis 3:** The 14,400-setting screen's pooled leader returned 15/16 wins (93.75%, Wilson 95% interval 71.67–98.89%), PF 16.93; training was 10/11 (90.91%, interval 62.26–98.38%), and the later five trades were 5/5 (interval 56.55–100%, undefined PF). The later slice was used in screening. Three complete observed ET weeks had five trades each; the final Monday is a partial week, so it is not a failure of the full-week frequency rule. `README.md` was corrected to report five trades per five later sessions and exclude the partial week from the full-week minimum. A separate Yahoo NQ stress sample was 5/6 with PF 1.223. The longer MNQ 5-minute proxy was 75.68% with PF 0.928 and negative net; it is stress evidence, not direct NQ 1-minute validation. The risk diagnostic's percent drawdown denominator previously used later equity peaks; it now measures each session-close decline from its contemporaneous running peak. Read-only inventory of the linked user-owned data repositories found MNQ 5m/10m/20m/30m files in Icarus-engine and a multi-level-csv README describing its 2026-09-22 addition as 177 equity candidates. A first Massive NQH7 query was sparse because NQH7 was not the front contract in October. The correct NQZ6 1-minute stress replay covers 70,995 rows and 52 RTH sessions through 2026-12-11; it returned 58 trades, 47 wins (81.03%), PF 1.151, and +$2,430 overall. Its later 16-session split returned 14/19 wins (73.68%), PF 0.703, and -$2,335. The calendar window overlaps earlier 5m research, so this is cross-source stress evidence, not an untouched final holdout.

## Evidence Against / Missing Evidence

- **Hypothesis 1:** A TradingView user can override margin in strategy Properties, and the current repository has no TradingView compile or trade-list capture confirming whether the default strategy property was changed. This blocker can explain zero Pine fills but cannot explain losses in the independent Python research.
- **Hypothesis 2:** The timing differences have not been replayed in TradingView on the exact symbol/session. The stored 100-tick audit reports no stop/target tie on its short overlap and says its Pine-style replay matched the archived trade list; that does not cover missing final bars, rejected orders, or all gap conditions.
- **Hypothesis 3:** The small 1-minute sample cannot establish long-run accuracy, tail risk, or every-full-week frequency. The available recent samples have already been examined, and no untouched 1-minute NQ/MNQ holdout is in the workspace.

## Per-Lane Critical Unknowns

- **Lane 1 (Pine/replay logic):** What simulated margin does the user expect for a one-contract NQ strategy on a $100,000 equity basis?
- **Lane 2 (TradingView behavior):** Does the exact TradingView symbol/session feed accept and fill the candidate's orders under explicit margin, and does the strategy flatten when the final RTH minute is absent?
- **Lane 3 (evidence):** Can the user provide an untouched 1-minute NQ period, or should the script be delivered as a research candidate with measured goals still unmet?

## Lane 3 Misplacement / SoT Ownership Scope

No candidate file moves or ownership-boundary changes were identified.

## Rebuttal Round

- **Best rebuttal to the margin hypothesis:** The user may have changed the margin in TradingView Properties. That could allow fills in a personal chart, but the delivered source still defaults to 100% and remains unverified.
- **Why the margin hypothesis held:** The source declaration, official Pine v6 documentation, futures notional formula, and recorded NQ price agree. It is a concrete execution risk that needs a TradingView order-list check.
- **Best rebuttal to the evidence hypothesis:** The selected row did meet pooled accuracy, PF, and five-session pace on the 16-session development tape. However, the training split misses the accuracy threshold and the later slice is selected, so this does not establish the requested long-run criteria.

## Convergence / Separation Notes

The margin issue is a Pine execution defect and can explain a chart showing signal markers without fills. The weak and unstable Python results are a separate strategy-evidence issue. Fixing margin cannot create a validated trading edge.

## Most Likely Explanation

Two independent blockers are present: the Pine source may reject NQ orders by default because of 100% notional margin, and the selected strategy does not have independent evidence that it meets the documented performance targets. Session and entry-time differences add further parity risks.

## Critical Unknown

The user has not specified the simulated futures margin assumption for the delivered strategy. The existing $100,000 capital and one-contract inputs need an explicit margin setting or capital basis before the TradingView execution contract can be defined.

## Recommended Discriminating Probe

Set an explicit user-approved margin, compile the strategy in TradingView on the intended standard 1-minute NQ symbol, verify that a one-contract order appears in the trade list, and reconcile fills, stops, and close handling against an untouched 1-minute tape. Count trades only in complete ET weeks and calculate percent drawdown against the contemporaneous running equity peak.

## Sources

- Repository contract: `docs/GOAL_SPEC.md`.
- Current Pine: `pine/icarus_free_1m_supertrend_candidate.pine`.
- Python order model: `research/nq_1m_supertrend_ride_research.py`.
- 1-minute candidate report: `handoffs/2026-12-22_free_plan_1m_grid_update.md`.
- TradingView Pine v6 migration guide: https://www.tradingview.com/pine-script-docs/migration-guides/to-pine-version-6/
- TradingView strategy order support: https://www.tradingview.com/support/solutions/43000478450-i-ve-successfully-added-a-strategy-to-my-chart-but-it-doesn-t-generate-orders/
