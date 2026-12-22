# ICARUS / Pine strategy research worklog

Session: `codex-20261222-pine-cross-source-research`
Task: Continue the owner-authorized Pine strategy research; inspect newly available recent/high-resolution evidence, preserve the free-plan candidate, and publish reproducible research handoffs to `reppiks490/pine-script-holy-grail`.
Owner goal: regular-candle execution; 1m entries informed by confirmed HA Supertrends; seek low drawdown, strong payoff, >=3 trades/week when supportable, and 90–92%+ sustained accuracy with meaningful sample size. Latest stretch target asks for profit factor near 9. A result is not promoted unless data, costs, and fill assumptions support it.
Start: 2026-12-22 10:05:25 UTC.

## Initial state and authority

- Pine workshop: `reppiks490/pine-script-holy-grail`, local checkout `/workspace/pine-script-holy-grail`, branch `main`, HEAD `919e58e5055de9bb31ca3f2abf148ba8bd3619c7`; clean tracked tree at last check. Last remote commit includes 240-case MNQ bracket/spacing screen.
- ICARUS code checkout: `/workspace/Icarus`, remote `reppiks490/Icarus`, HEAD `53fae4c8ba7e33c3a251473c610bb6a93617db69`, clean tracked tree at last check.
- Engine checkout: `/workspace/icarus-engine`, remote `reppiks490/Icarus-engine`, HEAD `83808a80d83de484ba08be4ac3de8c64cf1933ca`. It has pre-existing modified files in `icarus_engine/assurance.py`, `icarus_engine/observability.py`, `icarus_engine/runtime.py`, `icarus_engine/strategy/inputs.py`, and `icarus_engine/strategy/pulse.py`. Do not modify, stage, reset, or overwrite these.
- ICARUS coordination was read: `coordination/START_HERE.md`, `ACTIVE.md`, `collisions.json`, `owner_status.json`, data-access directive, and master worklog directive. Last bus snapshot showed 0 current sessions and 0 collisions; re-read immediately before publishing this session's PLAN.
- Provider/data authority was read from Icarus-engine: credentials docs, credential contract, ingestion manifest, federated evidence, data collection guide, gap ledger, and Sentinel health. No plaintext credentials were accessed. No new paid data request or provider collection is planned.
- ICARUS status explicitly keeps `execution_authorized=false`; no broker action is in scope.

## Action log

### 2026-12-22 09:50–09:55 UTC — prior Pine handoff

- Ran the 240-case 5m MNQ bracket / spacing screen (TP 13–50, risk cap 10–120, gap 240–480m) on local source data. Saved runner, JSON, and Markdown handoff.
- Static candidate checks: 3 passed; both replay runners byte-compiled; 240 JSON rows and saved Pine source hash checked.
- Committed/pushed to Pine workshop as `919e58e5055de9bb31ca3f2abf148ba8bd3619c7`.
- No Icarus source, credential, provider, broker, or runtime changes.

### 2026-12-22 09:57–10:05 UTC — resumed research / federation inventory

- Waited for selected Cloud environment `ccarenv_b64_Y2NhcmVudl9kNmEyZTgyYmM4NjQ4MTkxYjBjNThkY2QzZGI3NzRkMQ`; environment status: connected/running, network unrestricted, repo access default.
- Inspected available workspace files, recent NQ 1m refresh and user high-resolution NQ exports. The refresh has 8,355 rows; local `mnq_5m_through_oct23.csv` is 140,609 rows but its final timestamp is 2026-09-18 21:00 UTC, so its filename does not reflect its actual endpoint.
- Read Icarus coordination/data access instructions and remote manifest/health evidence. Remote Sentinel generated 2026-12-22 09:29 UTC; reported cached Databento 5m feeds as stale/not selected. Do not infer current NQ feed availability from presence of a credential or workflow.
- Observed pre-existing Engine source modifications listed above; left them untouched.
- Delegated two non-overlapping read/replay tasks (recent feed and higher-resolution execution audit); both were instructed not to tune on the validation sample or edit shared source. Recent-feed agent returned an initial result: same as prior 6-session replay, 5/6 wins, PF 1.223, +$360, max close DD $1,615, one complete week only. Parent must read and verify its handoff before using it.
- No remote writes or shared-file changes in this phase.

## Planned work

1. Publish a unique ICARUS coordination session and PLAN for the exact Pine workshop artifact paths below after a fresh bus-state/collision read.
2. Read the delegated handoffs and verify data/provenance and replay artifacts.
3. Finish high-resolution execution audit of the frozen regular-candle candidate, with boundary-aware sequencing and explicit ambiguities.
4. Inspect further local cross-asset/long-history evidence only where it can affect 1m/10m futures strategy selection; no provider calls, budget use, credential access, or broker/runtime mutations.
5. Write and verify a dated shared handoff and unique runners/aggregates in the Pine workshop; keep raw licensed/provider bars outside the public repo. Do not modify ICARUS Engine code or existing user work.
6. Continue until results support or reject a materially stronger candidate; no success claims from a tiny/used sample.

Planned Pine targets:
- `reppiks490/pine-script-holy-grail:handoffs/2026-12-22_cross_source_research_followup.md`
- `reppiks490/pine-script-holy-grail:research/nq_yahoo_refresh_frozen_replay.py`
- `reppiks490/pine-script-holy-grail:research/nq_yahoo_refresh_frozen_replay_2026-12-22.json`
- `reppiks490/pine-script-holy-grail:research/nq_1m_highres_execution_audit.py`
- `reppiks490/pine-script-holy-grail:research/nq_1m_highres_execution_audit_2026-12-22.json`

No research conclusion is final until the relevant agent output is read, local source hashes and data joins are checked, and pushed artifacts are read back.

### 2026-12-22 10:07–10:09 UTC — coordination PLAN and evidence review

- Re-read bus `ACTIVE.md` and `collisions.json` immediately before session registration; generated state was `2026-12-22T07:13:44Z`, 0 current sessions, 0 collisions. Verified the session ID was absent and captured owner-actions main HEAD `045904543146b05cbd87234c54a5e12bc6f5a37d`.
- Created session `codex-20261222-pine-cross-source-research`; session commit `86ca32314b543d21ca7e5da9f993c0f873896385`. Published PLAN event `20261222T100721Z-plan`; event commit `67f6acbd182c006e82cf8c213873fc42c94f6127`. Targets are limited to new Pine-workshop handoffs/research files. No Icarus or Engine files reserved or changed.
- Read Pine `docs/GOAL_SPEC.md` and `docs/DATA_SOURCES.md`. They confirm 13-point NQ target floor, PF 2.1–3.7/9 stretch, cost convention, short recent samples and raw-data handling boundary. Confirmed `mnq_5m_through_oct23.csv` is byte-identical to the Sep 18-ending tape, not an October 23 extension.
- Read the recent-feed agent handoff and JSON SHA. Its refresh matches the prior snapshot exactly: 5/6 wins (83.33%), PF 1.223, +$360, max DD $1,615; only one full week. New 57 rows are premarket after Dec 21; no new RTH session. Source hash and six-trade detail are recorded in the handoff.
- Confirmed owned GitHub archives `reppiks490/multi-level-csv` (main tree `a441ec1fab7f50ce9ea5e8a0f58818a855fc102a`, 155,211,614 bytes, 13 zip files) and `reppiks490/csv-data-multi-chart-type` (main tree `4585e1f6b49ea49fa777dc83fc0722da6df7c087`, 22,609,600 bytes, one zip) are reachable. Raw members must stay local; only derived results may be shared.
- Local `/workspace/icarus-engine/data/mnq_20m_full.csv` exists and ends 2026-09-18 21:00 UTC. The Engine checkout contains pre-existing modified files; no actions were taken on them.
- Sent the running execution-audit agent the Icarus AGENTS/master directive links and read-only/preserve-dirty-file boundaries. No additional code edits.

### 2026-12-22 10:11 UTC — owned CSV archive inspection

- Queried public GitHub metadata for `reppiks490/multi-level-csv` and `reppiks490/csv-data-multi-chart-type`; both are accessible, the former contains 13 zip blobs (~155.2 MB) and the latter one ~22.6 MB zip blob. The manifest-declared Yahoo corpus directories are absent in this workspace; local `archive_market_data/` has the previously recorded 20m files.
- Downloaded only `Full csv candles only.zip` from the user-owned repo to `/workspace/multi-level-csv-full-candles.zip` (18,951,749 bytes, local only). Its 479 archive members total 75,541,168 uncompressed bytes.
- Inspected NQ members without extracting the archive. NQ 1s member is byte-identical to `/workspace/user_nq_tick_exports/NQ_1s.csv` (SHA-256 `e6324fff59bf31916a7620e0de2711da815585d6cfa36e7e176dff8a8e074aca`). Several 1m export fragments exist, but the exact documented standard-NQ 1m file hash `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d` is absent from this archive. No bars were published.
- Timestamp parsing was corrected to treat numeric first columns as Unix seconds; the initial inventory line had interpreted them as nanoseconds. Corrected NQ endpoints and row counts are in the terminal output; no strategy result was inferred from the erroneous first display.
- Correction to preceding inventory note: `csv-data-multi-chart-type` tree SHA is `4585e1f6b49ea49fa777dc83fc0722ba6df7c087` (the earlier worklog line transposed one hex character).
- No source repository files, user code, provider credentials, or broker state changed.

### 2026-12-22 10:12 UTC — chart-type archive provenance

- Downloaded `Csv files for different chart types.zip` from the user-owned `multi-level-csv` repository to `/workspace/multi-level-csv-chart-types.zip` (26,153,017 bytes, local only; 249 members, 97,247,702 uncompressed bytes).
- Matched the exact documented NQ standard 1m source member: `CME_MINI_DL_NQ1!, 1 3.csv`, 22,068 rows from 2026-08-30 22:00 to 2026-09-22 01:47 UTC, SHA-256 `ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d`. This verifies the local NQ 1m export provenance.
- Other NQ 1m variants in this zip have different hashes/ranges; they are not to be merged as though they were interchangeable. Chart-type index pointers still need inspection before using other members. No raw rows were extracted or uploaded.

### 2026-12-22 10:13 UTC — chart-index archive contents

- Downloaded the only blob `Csv indexes.zip` from `reppiks490/csv-data-multi-chart-type` to `/workspace/csv-data-multi-chart-type-indexes.zip` (22,604,400 bytes, local only; 67 members, 131,667,661 uncompressed bytes).
- The archive contains CSV members labeled with index/CFD symbols (NASDAQ_DLY_NDX, SP_DLY_SPX, TVC_DJI, SKILLING_US100, PEPPERSTONE_US500, INDEX_ETHUSD, plus PA/GC), with minute and tick-like suffixes. These are not automatically NQ futures or TradingView chart-type pointers. No strategy outcomes were calculated. Next inspect header/coverage and provenance before selecting any market rows.

### 2026-12-22 10:15 UTC — 1m cross-asset coverage check

- Inspected timestamped OHLC members in the downloaded chart-type archive without extracting/republishing rows. The largest 1m standard-OHLC candidate per each of eight futures symbols (YM, CME BTC, ES, NQ, GC, SI, PA, PL) has ~21,164–24,526 rows and median 60-second spacing, generally 2026-08-30 through 2026-09-22. Duplicate timestamps were zero for these selected members. They are short, overlapping snapshot windows, not multi-year validation.
- Exact NQ source remains the audited `1 3.csv`; the broader cross-asset files are separately named `1 5.csv` (except CME BTC `1.csv`), so they require instrument-specific cost and session handling before any comparative replay. No results were computed.
- The index archive members contain OHLC plus many extra indicator/strategy columns. Only raw first-five OHLC columns are potentially usable; generated signal columns will not be taken as evidence. No source files or data assets were changed.

### 2026-12-22 10:17 UTC — high-resolution agent handoff reviewed

- Read `/workspace/nq_1m_multires_execution_audit_2026-12-22.md` and JSON SHA `b9c945625c8eb00de074a6f44b1529fb3aa508317fd8e5822c773b58f7d97194` for frozen Pine SHA `af2565c40ef9c6ecd76059ab2c93dc8751619b6e1d15269b0a0cfe650c36f18f`.
- Agent report: base 1m sample remains 15/16 wins (93.75%), PF 16.93, 16 RTH dates. Exact OHLC overlap accepted 8 30s dates (8/8 candidate trades unchanged), 3 10s dates (3/3), 1 1s date (1/1). These are same-period development observations, not independent validation or top-tick/queue guarantees. NQ 1000-tick confirms 8/15 target touches; 100-tick audit previously confirmed 11/15 targets, leaving stop unresolved. Readback performed; independent rerun still pending.
- Inspected current Pine candidate: regular 1m OHLC flip entry, confirmed 20m HA direction gate default, TP20, risk cap80, 360m spacing, explicit ETH HTF context; gate selector supports 10m+20m and 60m. No source edits.

### 2026-12-22 10:19 UTC — cross-asset phase coordination

- Re-read compiled bus state before expanding targets: `ACTIVE.md` generated 10:08:40Z, 1 current session (this session), 0 collisions; session file SHA `60fd9e813d7cf49c44cdbff079126ff5996081cb`; current owner-actions main was `0c4cf261ac23c7498c2a65bacad4920148ca60ca`.
- Published `UPDATE` event `20261222T101852Z-cross-asset-scope` in `reppiks490/icarus-owner-actions`, commit `1ee0940b23bdab16f98cc0b99a3fd7277ba58100`. It adds only new Pine workshop paths and points to source repo tree identities. The main NQ candidate remains frozen and existing Icarus/Engine dirty files remain out of scope.
- Delegated the predeclared NQ cross-asset HA gate screen to `/root/cross_asset_gate_screen`. Scope is 7 cross-markets as direction filters on NQ; conditions use only raw OHLC and completed 20m HA states. No holdout tuning. Required Icarus instructions and read-only boundaries were attached. Awaiting independent report.

### 2026-12-22 10:20 UTC — independent replays

- Re-ran `/workspace/nq_1m_multires_execution_audit.py` with `python -B`; it reproduced the 16-trade baseline and the 30s (8/8), 10s (3/3), 1s (1/1) same-outcome counts, with 100-tick 11/12 and 1000-tick 8 target corroborations. Outputs regenerated at the same JSON/Markdown paths.
- Re-ran `/workspace/nq_yahoo_refresh_frozen_replay.py`; exact overlap: 8,298 common timestamps, 0 OHLC changes, 57 newly appended premarket bars, no new RTH date. Both refreshed and prior sample remained 5/6, PF 1.22291, +$360, max close DD $1,615; Dec 14–18 week had 4/5 wins and -$35 net. No new performance signal.
- Both checks were run locally only; source code remains unchanged. The 30s/10s/1s coverage is the same development tape, not separate validation.

### 2026-12-22 10:23 UTC — ICARUS shared-data and cross-repo evidence

- Read Engine cross-repository evidence guide, current `automation_intelligence/manifest.json`, interrepo packet (observed 10:13:23Z), Advanced CSV latest, and relevant flow-microstructure/guardian/alpha summaries. Advanced CSV's latest persisted run is Sep 29 and reports no new MNQ/Massive overlap evidence. Flow microstructure reports no direct NQ/MNQ, ES/MES, YM/MYM order-book/depth/OI/options snapshot in that run. These lanes supply no current tick/order-book validation for this Pine candidate.
- Remote Engine main readback was `c622c95ed4b4ef84a6088761d319148c1857aff9`; its recursive tree is truncated by GitHub (45,226 entries), so no complete path inventory was claimed. Sentinel health generated 09:29Z on Dec 22: Databento NQ and MNQ 5m feeds each report 151,909 rows, `DORMANT_ALLOWLIST`, `STALE`, 1,428.6 h old, and “not selected … no refresh attempted”. The manifest's 16-contract Yahoo 1m seed (Sep17–Oct16) points to Dropbox and absent local folders; consumption is marked blocked for this workspace until sharing is verified.
- Searched connected Google Drive for the exact Yahoo archive name, `mnq_5m through oct23`, `Databento NQ 5m October 23`, `ICARUS_DATA_STAGING`, `CME futures`, and `NQ continuous`; no results. This does not prove the manifest's Dropbox source is unavailable outside this Drive/workspace.
- The `automation_intelligence/manifest.json` is dated Sep 29 and its specialist `RUN_PERSISTED` rows are historical evidence; no persistent evidence of a new robust NQ signal was found. No provider request, credential access, data write, engine mutation, or broker action.

### 2026-12-22 10:36 UTC — overnight ablation, cross-asset, Pine audit, and risk ratios

- Read the Superpowers `using-superpowers`, `dispatching-parallel-agents`, and `systematic-debugging` skills. Continued using independent, isolated research scopes. The general session search over several files had a truncated console response; a targeted `rg` then showed the existing ETH/context ablation and its exact signal availability assumptions. No file was edited by that read.
- Re-ran `/workspace/overnight_context_ablation_20261222.py` with `python -B`; exit 0 and both output files regenerated. Its fixed Globex-direction overlay retained 11/11 trades, but it is post-screen, only 16 sessions, and does not qualify the edge.
- Read the independent overnight follow-up report/JSON and parent-inspected runner. Four fixed context cells isolate 1m history from 20m HA history: ETH/ETH reproduces 15/16, PF 16.929, +$5,575, $350 close DD; RTH/ETH 14/17, PF 1.986, +$2,745, $1,995 DD; ETH/RTH 14/16, PF 4.686, +$4,350, $795 DD; RTH/RTH 16/18, PF 3.657, +$4,370, $895 DD. Full vs RTH 1m flip timestamps have 102 same-direction matches from a 135-timestamp union. Agent reports deterministic rerun. Files: `/workspace/overnight_context_ablation_followup.py`, `.json`, `.md`; source SHA `02f1e19e71bedae76fa62ac5fb98f401fa1ba942b725839c1fbfb42739755cd5`, JSON SHA `b3e4100109b1d074da9006aba607e0ddd909c9f7282d13500e2b55c58b04ffd0`. No public upload yet.
- Read Pine static audit and agent report. Three local static tests passed, but compilation remains unverified. Audit root causes: the 1m Supertrend inherits chart session while the research source includes ETH; Pine's 16:00-only close diverges on a 210-bar shortened session on 2026-09-07; `icarus_free_1m_candidate_replay.py` is an older 10/3 + 60m baseline and not current-default parity. Parent has not yet edited the Pine candidate. Audit report SHA `66d19a8e8f46f5b88000720c0a0c2f85655277fdf9c33695bdab325550d74974`, JSON SHA `9aa1b374ae06c8aa7b425ab6c4580ef9ee86336b2cba12a2771772b0b6019d3e`.
- Cross-asset agent completed raw-OHLC fixed-gate screen on the 16-session NQ sample: baseline 15/16, PF 16.93; ES and two-of-six gates 13/15, PF 4.63, +$4,025, $760 DD; YM and ES+YM 10/13, PF 2.12, +$2,090, $760 DD. 3,814 common NQ RTH minutes used for six-voter checks. No cross-asset gate beats baseline on this sample. Report, JSON, runner and worklog remain local pending parent verification.
- Reran `/workspace/nq_1m_20mha_cap_sensitivity.py` with `python -B`; it reproduced all 20 TP/risk/source rows, including 20/80 NQ1! 15/16 (93.75%), PF 16.929, +$5,575 and $350 close DD versus recent Yahoo 5/6 (83.33%), PF 1.223, +$360, $1,615 DD. No parameter selected from the recent tape.
- Created local `/workspace/nq_1m_daily_risk_ratio_diagnostic.py` and JSON/Markdown. First run failed because Yahoo `development_split` is explicitly null; fixed the root cause by normalizing a null split to `{}`. Second run completed, producing per-row Wilson intervals, profit/payoff ratios, session-close Sharpe/Sortino/Calmar, weekly counts, drawdown, and loss streaks. Annualized ratios are unstable on 6–16 sessions. This local diagnostic is not yet in the Pine repo; its markdown header was corrected after the first successful render and needs a final rerun.
- Re-read owner-actions `ACTIVE.md`, collision list and owner status at 10:20:04Z: this session is the only current session, zero collisions, `live_broker_arming=false`. Cloned `reppiks490/icarus-owner-actions` locally at `/workspace/icarus-owner-actions`, branch main, HEAD `ffddcfad` (coordination compiled-state refresh). Read master worklog, owner-contact boundary, and GitHub-native data-access directives. No remote write yet. Need add Pine candidate/session/early-close test plus research artifact targets to this session with a narrow UPDATE before shared Pine edits. Existing Icarus Engine dirty files remain untouched. No secret, provider, raw licensed bar, or broker action.
- Next: refresh coordination state immediately before an UPDATE; publish exact new Pine paths; write static tests first and observe RED; patch explicit ETH 1m Supertrend and early-close-safe flattening; run static suite and all changed research runners; compare/copy verified handoffs into Pine repo, update README and this worklog, then commit/push and read back exact remote head.

### 2026-12-22 10:52 UTC — Pine parity patch and repository verification

- Published coordination UPDATE `20261222T103812Z-pine-session-parity-risk` at bus commit `8beb6eb4`; the generated bus state at 10:39:44Z shows this session as the sole current session and zero collisions. Published follow-up UPDATE `20261222T104647Z-daily-ratio-input` at bus commit `5ca95729`, adding the derived cap-sensitivity JSON required to reproduce the risk report. After the second event, the generated snapshot was still 10:39:44Z and collisions remained zero; the new event is on owner-actions main but was not yet reflected by the compiled snapshot.
- Re-read current coordination directives and environment. Owner-actions worklog directive requires session/event planning; owner-contact directive says no routine owner pings while authorized work continues. Cloud environment status remained running/connected, unrestricted network, repository access default. No secrets, provider calls, raw bars, or broker operations.
- Test-first patch: added two static behavior checks for explicit extended-session 1m Supertrend and shortened-session flattening/entry blocking. `python -m unittest research/test_free_pine_candidate_static.py -v` failed as expected on exactly those two missing behaviors (3 old checks passed). Then updated `pine/icarus_free_1m_supertrend_candidate.pine` to calculate current 1m Supertrend/flip inside `request.security(ethTicker, "1", ..., lookahead_off)`, compare direction inside the requested ETH series, block next-open entries on `session.islastbar_regular`, and flatten at that bar in addition to the normal 16:00 close. Latest source SHA-256: `f1e193e162b0bd25d35864a1e53cd3508c9b491026a59003e78f13c35539c4f5`.
- Green verification: `python -B -m unittest research/test_free_pine_candidate_static.py -v` passed 5/5; source has 4 `request.security` calls and 8 `plot`/`plotshape` calls. `git diff --check` passed. TradingView compiler and strategy tester were unavailable; syntax, actual exchange `session.islastbar_regular` behavior, and broker-emulator parity are still unverified. No claim of top/bottom-tick fills.
- Created `/workspace/nq_1m_daily_risk_ratio_diagnostic.py`; its first run exposed a `development_split: null` input edge case. Fixed the input normalization, then reran from the Pine repo after copying the aggregate JSON to the matching research path. Result JSON and Markdown are generated in `research/`, with the full 20-row TP/risk/source table, Wilson intervals, weekly counts, payoff, loss streak, session-close Sharpe/Sortino/Calmar, and limitations. A first combined `rm -rf` cleanup request was rejected by the shell guard; removed only the known generated test `.pyc` via `Path.unlink()`/`rmdir()` instead. No user files were targeted.
- Ran the existing 14,400-derived target/risk sensitivity from the Pine repo. It reproduced all rows: TP20/risk80 is 15/16, PF 16.929, +$5,575, $350 close DD on selected NQ1!; the frozen recent Yahoo case is 5/6, PF 1.223, +$360, $1,615 DD. The 20-point cap flips source performance and is not promoted.
- Ran the copied overnight, cross-asset, multires, and recent-Yahoo runners from the Pine repo with `python -B`; all exited 0. Each JSON output is byte-identical to the inspected root output. Overnight full-ETH matches the 15/16 trade signatures; the RTH 1m variant is 14/17, PF 1.986, $1,995 DD. Cross-asset runner reproduces exact NQ baseline and the weaker ES/YM gates. Multires and Yahoo findings remain the same as earlier handoffs.
- Copied code/derived JSON/report artifacts into their reserved paths in `/workspace/pine-script-holy-grail` and updated `README.md`. Created `handoffs/2026-12-22_cross_source_research_followup.md` to combine current candidate, overnight, cross-asset, resolution, ratio and parity results. Added a note to the prior Pine audit that it describes the pre-fix source. The public repository currently contains no raw user OHLC bars.
- SHA/readback checks: overnight JSON `b3e4100109b1d074da9006aba607e0ddd909c9f7282d13500e2b55c58b04ffd0`; cross-asset JSON `14450ad15b167e909ce1109f9e180bd19c9a09a10ee7de28062707b5392bfa21`; multires JSON `b9c945625c8eb00de074a6f44b1529fb3aa508317fd8e5822c773b58f7d97194`; Yahoo JSON `490e6b70e039d32ca5589a5a2cc229c20c5f65e8364f9adeb060e1bc2867c772`; cap sensitivity JSON `f0512513c58b42b4f0ac496afa375cbaa63b2e84a71ddd6d0865991a552934da`. Daily ratio runner passed from repository and its report was regenerated after making the base-run command repo-relative.
- Independent post-patch review is in progress with the Pine audit agent, specifically for v6 same-timeframe security tuple and shortened-session semantics. Next: integrate any Important review findings, append final hashes/status here, rerun verification, commit/push Pine repo changes, and read the exact pushed files back.


### 2026-12-22 11:04 UTC — corrected early-close handling and refreshed docs

- Applied the Pine review finding to the actual failure mode. The current Pine no longer uses `session.islastbar_regular`; it uses a semicolon-separated ET schedule override, defaulting to the 2026-09-07 13:00 close present in the research tape. The next-open predicate blocks an order when its next bar would open at/after that configured close, and the final RTH bar flattens at the configured close.
- This is a manual date list, not automatic exchange-calendar support. Users must maintain future early closes. The script's static test now requires the input and both close predicates.
- Updated README and both early-close handoffs to remove the incorrect automatic-session claim. Pine candidate SHA-256 is `c30414d86b0078539b6e110c81dbdfca10188d04c31c24ef8c41133ebce00e0d`; 235 lines, four unique `request.security` calls, and eight plot/marker calls.
- Fresh verification: `python -B -m unittest research/test_free_pine_candidate_static.py -v` passed 5/5. `git diff --check` passed. Source scan found no `session.islastbar_regular`. No TradingView compiler or Strategy Tester is available; compile/runtime parity and actual fill behavior remain unverified.
- Independent Pine review specifically for the manual parser/close logic is in progress. No source raw bars, broker actions, provider spend, secrets, or pre-existing Icarus Engine dirty files were used or modified.


### 2026-12-22 11:23 UTC — close-boundary hardening, macro audit, and feed attempt

- Second independent Pine review verified the v6 parser APIs/structure and identified the last parser range edge. Added a 09:30 ET minimum, one-minute entry cutoff, unconditional cancellation on any available end-of-session bar, strict zero-padded integer date/time and date/time round trips, fail-fast `runtime.error`, and earliest-close selection for duplicate dates. A test-first check for the 09:30 floor failed before the patch and passed afterward.
- Pine static suite now passes 7/7: `python -B -m unittest research/test_free_pine_candidate_static.py -v`. `git diff --check` passed. Candidate is 271 lines / 4 unique security requests / 8 plot outputs. Final candidate SHA-256: `5269fbd2de0d12ef8121fc7da9d8ca6ba3afb3ed7699f63ae9001148d110c0d1`.
- Replayed the exact default 14/3.5/20mHA/TP20/risk80/360 profile from the user-supplied 1m/20m/60m tape: 16 trades / 15 wins, matching the screened baseline. No trade entry was within one minute of the 16:00 or configured 2026-09-07 13:00 close. Raw bars stayed outside the public repository. This is still selected development data, not validation.
- The official-calendar audit uses BLS, BEA, and Fed source pages/ICS with recorded content hashes. It finds 0/16 NQ entry/exit endpoints in fixed 15-minute post-release windows; 1/6 recent Yahoo trades matched Dec 16 ECI. Removing it descriptively leaves 4/5 wins, PF 0.978, -$35, unchanged $1,615 DD. It is not a re-simulated filter. Runner rerun from repository exit 0; output JSON SHA-256 `57af456be01760a5deeb18bd5e5daecd1cd19c0eee47b97c5a8bbe5931e9421a`.
- One 30-day unauthenticated Yahoo NQ=F request returned HTTP 429 (`text/html`, `Edge: Too Many Requests`). No retry, bars, CSV, or new RTH dates; replay/sensitivity were skipped. Response class attribution is unresolved. The separate six-session result remains 5/6, PF 1.223, +$360, $1,615 close DD. Saved derived JSON SHA `23f488a4a7ca70bbd81fe3245e583352f5e1ae3ea4124db10d0b45fbd84b94af`.
- Remaining Pine boundary: `strategy.entry` market orders have no time-in-force. A gap that spans the close can delay the EOD calculation and fill/cancel/flatten behavior until the next available chart tick. The one-minute buffer reduces the common adjacent-bar case but cannot guarantee against arbitrary gaps. No TradingView compiler/Strategy Tester available; no live broker, credential, provider spend, or existing Icarus Engine mutation.


### 2026-12-22 11:24 UTC — coordination bus and final repository inventory

- Refreshed owner-actions main before publishing; generated coordination snapshot still showed only this current session and 0 collisions. Added/pushed update event `20261222T112300Z-pine-close-parity-macro-update` in bus commit `e6be93920a8b1a2b3a0aef9c5d2719c904f28afd`. Remote readback SHA `e76f93531529745426ac8cb953a172df270e04c0970f11b05ddaeeab4b95842a` equals the local event-file SHA.
- Final repository inventory includes the Pine parity source/test, session/overnight/cross-asset/risk/multires handoffs and derived JSON, 30-day HTTP 429 response record, and official macro-calendar runner/report/JSON. The source OHLC remains outside the repo.
- The report runner is local and deterministic: `python -B research/nq_1m_macro_calendar_stress.py` exited 0 and reproduced 0/16 NQ plus 1/6 Yahoo event matches. Current Pine code is separately bound by the runner SHA; the frozen NQ replay JSON retains its original source-hash provenance.
- Next: run final focused tests and diff checks, inspect staged paths, commit/push the Pine repo, and verify remote file hashes. No TradingView compile or independent market data feed was available.


### 2026-12-22 11:25 UTC — final focused verification before push

- Removed only the two generated `research/__pycache__/*.pyc` files created by the one-off replay import. Ran `python -B -m unittest research/test_free_pine_candidate_static.py -v`: 7/7 pass. Ran `python -B research/nq_1m_macro_calendar_stress.py`: exit 0; output again reports NQ 0/16 event endpoint matches and Yahoo 1/6, with the Yahoo exclusion subset at 4/5, PF 0.978 and -$35. `git diff --check` exit 0.
- Final Pine source: SHA `5269fbd2de0d12ef8121fc7da9d8ca6ba3afb3ed7699f63ae9001148d110c0d1`, 271 lines, 4 `request.security` calls, 8 plot/marker calls. The source remains uncompiled in TradingView, so static text checks are not compiler or emulator verification.
- Final data boundary remains unchanged: the 30-day public request returned one HTTP 429; no retry/new rows. Existing NQ and Yahoo metrics are not independent long-run validation. Owner goal is not qualified or met; continue only when new authorized market bars/feed evidence is available.


### 2026-12-22 11:27 UTC — project commit and remote readback

- Committed the 30-file research/code update to the user workshop repo and pushed `main`: commit `f954f84d75560df56d488fbf3a5913c9ba7cd15b` (`Add cross-source Pine parity research`). No raw market CSV was staged.
- Fetched `origin/main` and SHA-256-compared nine exact remote paths: Pine candidate, README, static tests, cross-source handoff, macro handoff, macro runner/JSON, Yahoo 30-day JSON, and worklog. All remote bytes matched local bytes. Remote head equals the pushed commit and worktree is clean.
- The main update contains the candidate (271 lines, four `request.security`, eight plot/marker calls), seven static tests, selected-grid and overnight/cross-asset/risk/multires evidence, macro event audit, and 30-day provider-429 evidence. User goal remains unqualified; no TradingView compiler or emulator run was available.


### 2026-12-22 11:35 UTC — joint chronological grid constraint recount

- Refreshed the owner-actions coordination bus and reserved `research/chronological_constraint_audit.py`, its derived JSON, a dated handoff, README, and this worklog in UPDATE event `20261222T113545Z-grid-constraint-audit`. The event was committed and pushed to owner-actions main at `415e26d6` before writing those Pine-repository paths.
- Recounted all 14,400 existing NQ 1m grid rows with independent train and later-split thresholds. 13,720 rows meet the ≥3 trades per five RTH sessions pace in each split; 1,447 also have PF >1 in both. Joint accuracy/PF2.1/pace counts: 41 at ≥80% wins, 5 at ≥85%, and zero at ≥90%, ≥92% or ≥95% in both splits.
- The five ≥85% near-misses have only 7–8 later-split trades. Best later win rate is 7/8 (87.5%) at PF 2.176; its Wilson 95% lower bound is 52.9%. This does not meet the current 90–92% goal or the PF≈9 stretch goal. All splits are from 16 NQ RTH sessions (11 train / 5 later); the later slice had already been seen during screening and is not untouched validation.
- Runner: `research/chronological_constraint_audit.py`; derived result: `research/chronological_constraint_audit_2026-12-22.json`; narrative: `handoffs/2026-12-22_chronological_constraint_audit.md`. It reads the committed compressed grid and records grid/summary hashes. No raw bars are copied or modified.


### 2026-12-22 11:39 UTC — pasted Mobius indicator audit

- Reserved the archival Mobius audit handoff, README, and worklog in coordination UPDATE `20261222T113910Z-mobius-audit-handoff`. The owner-actions repo had two concurrent retention refreshes after my local read; I fetched and rebased the unique event before pushing owner-actions main at `1745e0dd`.
- Added `handoffs/2026-12-22_original_mobius_script_audit.md`. The pasted indicator is distinct from the attached PULSE v4 text and from the current Supertrend strategy. The audit found a single trade-state record is overwritten by each new pivot; TP1/TP2 markers do not book partials; same-bar TP/stop/trail ordering has OHLC ambiguity; and the pivot-close “Study” entry backdates across confirmation.
- One approximate default-only replay on the 16-session standard NQ tape counted 1,519 RTH signals, 673 A+ RTH signals, and 3,338 overwritten records across all sessions. Those counts are not accuracy/PnL results and were not used to promote a filter. The source has no portfolio ledger, costs, or fill-quality model. The current compact candidate does not include Mobius zones.


### 2026-12-22 11:42 UTC — predeclared two-year MNQ session-window screen

- Archived the long-span 5m MNQ session-window variant in `research/mnq_5m_session_window_screen.py`, JSON, and dated handoff. The code changes only entry-time eligibility from a frozen Supertrend(14,3.5) + completed 20m HA profile; target20, stop cap80, 360m spacing, costs and execution policy are unchanged.
- Re-ran the runner from the Pine repository checkout after adapting output paths. Baseline control reconciles at 259 trades, 196 wins, -$5,970 net, PF 0.928; all three new windows are negative in training. Later best accuracy is 83.54% with 1.57/week and PF1.242; best later PF1.273 has 83.33% and 1.79/week. No window is promoted.
- Input is 140,609 MNQ 5m OHLC bars / 514 observed RTH sessions. P&L uses NQ $20/point for comparison and should not be interpreted as MNQ-sized profit. It does not validate the 1m NQ candidate, and the later split was previously used in development.


### 2026-12-22 11:44 UTC — accessible data inventory

- Reserved `handoffs/2026-12-22_accessible_nq_es_data_inventory.md`, README and worklog in coordination UPDATE `20261222T114430Z-accessible-data-inventory`. Owner-actions received competing retention refreshes; fetched/rebased the unique event and pushed main at `03e17b82`.
- Confirmed from local file/hash inspection that no additional NQ 1m RTH dates exist beyond the 16-session export or six complete recent Yahoo sessions. NQ 30s/10s/1s are overlap only (the 1s file is one sparse RTH session); NQ 1000-tick bars add June dates but are tick-count OHLC, not a continuous raw trade/quote feed. Recent Yahoo NQ 5m is newer but coarse.
- Found an ES1! 1m standard-OHLC export with 22,049 bars over the same Aug 30–Sep 21 date window. A frozen, no-tuning ES profile transfer check is now delegated; ES had previously appeared as a context/gate in project research, so it is not pristine in every possible sense.
- The Icarus feed manifest's NQ/MNQ/ES/MES entries through Oct 23 are unselected, have `source: null`, report a root-policy error, and have no accessible files matching their hashes. No Databento request or provider spend occurred.


### 2026-12-22 11:51 UTC — Mobius zone-gate transfer test

- Reserved the zone-gate runner/JSON/handoff/README/worklog in coordination UPDATE `20261222T115154Z-mobius-zone-gate-screen` before writing those paths.
- Applied the Mobius default zone math as a causal entry-only filter to the already frozen candidate profile. This maps the original pivot-price anchor to signal-bar low/high because candidate entries arise from Supertrend flips, not pivots. Compared zone state updated on the signal bar with a previous-bar state snapshot; both yielded one trade/one win, +$395, undefined PF, zero observed DD. This is one observation, not a 100% accuracy estimate. Baseline is 16 trades/15 wins; gated weekly counts 0/1/0/0 versus 5/5/5/1.
- Re-ran from the Pine repo root with `python -B research/nq_1m_mobius_zone_gate_followup.py`. Baseline reconciled exactly; no threshold tuning. Runner SHA `2a81ebc27e231cc3a3258f8dc074af0fecd66d3aafd3efb48cefd5b5da783937`; result JSON SHA `d8f793b89186e29fc96dbb264d853c35a597c4630a2b63a51d50c8bef71625a3`.


### 2026-12-22 11:55 UTC — frozen NQ-to-ES transfer

- Reserved the ES transfer artifacts in coordination UPDATE `20261222T115510Z-es-frozen-profile-transfer`. Copied the no-tuning runner/result/handoff into this repo; the raw ZIP stays outside it. Re-ran the transfer runner from the Pine checkout and it reconciled the NQ reference to 16 trades / 15 wins / PF16.929 / +$5,575 / $350 DD.
- The ES 20mHA candidate scored 11/18 (61.11%, PF2.467, +$3,535, $1,840 trade-close DD) overall, but 2/5 (40%, PF1.328, +$287.50, $877.50 DD) in the later split. The ungated ES baseline was higher there: 4/7 (57.14%, PF2.630, +$1,390, $647.50 DD). The candidate did not transfer. ES is the same 16 dates and was previously exposed as NQ context, so this is not pristine independent validation.
- Runner SHA-256 `a5b1637105c0e9d768f624f7215358ad9228d42227e38177e40c921da56a688c`; derived JSON SHA-256 `a4f06a2ac3b62688577e576d11be413f5948a3eca2dd728fcb326ee0cddb305a`.


### 2026-12-22 11:57 UTC — current goal contract recorded

- Reserved README, `docs/GOAL_SPEC.md`, and this worklog under coordination UPDATE `20261222T115744Z-current-goal-contract` before the documentation change.
- Replaced the previous loose 85–87% screen language with the user's latest minimums: 92% accuracy floor / 95% goal, ≥3 completed trades in every full ET week, 160–200 annual target, ≥13 NQ points, PF≥2.1 with PF9 stretch target, and at least four hours between same-day entries (six hours in the current candidate). Added time/price precision measurement and causal macro/fundamental/cross-asset input requirements.
- This is only the durable evaluation contract; no candidate is currently qualified against it.

### 2026-12-22 12:12 UTC — candidate scorecard aligned to current objective

- Read back the top all-sample row in `research/icarus_1m_st_mtf_grid_14400_summary.json`: Supertrend(14, 3.5), confirmed 20m HA direction, TP20, risk cap 80, and 360-minute spacing. It is a 16-trade result from 16 observed NQ RTH sessions, not a qualified strategy.
- Reconciled the archived compact row with the exact grid output: 15/16 wins (93.75%, Wilson 95% interval 71.7–98.9%), PF 16.929, +$5,575, $350 trade-close drawdown. Chronological training is 10/11 (90.91%); the five-session later slice is 5/5, only 1.56 trades per five sessions. Calendar-week trade counts are 5/5/5/1.
- The sample fails the new 92% training floor and the every-week three-trade minimum. The later slice was already used in screening and its five winners do not establish the requested long-run rate. This source/tape is still same-development data.
- Freshly ran `python -B research/test_free_pine_candidate_static.py`: 7/7 static checks passed. This verifies source patterns only; TradingView compilation and broker-emulator parity remain unverified.
- The older `research/icarus_free_1m_candidate_replay.py` and its saved JSON describe a separate ATR(10)/factor(3)/60m-standard-gated profile, not this latest Pine candidate. Do not cite that older replay as Pine parity evidence.


### 2026-12-22 12:30 UTC — alert payloads, 100-tick paths, and rejected continuation rule

- Fixed the archived 100-tick audit runner's paths after reproducing its failure from `research/`; it now resolves Pine under the repo and data under `/workspace`. Added a path regression and an order-alert regression. The Pine now assigns messages to all 9 order calls; each of the 4 `strategy.exit` calls also distinguishes target and stop messages. No entry, stop, target, filter, or timing logic changed.
- Test-first checks were observed red before both fixes. Final local suite: `python -B -m unittest discover -s research -p 'test_*.py' -v` (9/9 passed); `git diff --check` clean. TradingView compiler and native broker emulator remain unverified.
- Replayed the contained 100-tick OHLC audit: 12 trades / 11 wins, 91.67%, PF 12.414, +$3,995, $350 closed-trade DD. 100-tick contained-bar handling changed 0 trades and corroborated 11 targets. This is the same development sample, not independent tick-trade data; it cannot establish queue fills or exact intrabar sequencing.
- Added the independent cross-asset data inventory and fixed 5m MNQ continuation handoff/runner/results/ledger. The EMA20 reclaim rule increased frequency to 4.28 trades/week but returned 70.40% wins, PF 0.804, -$30,145, and $32,580 daily DD; it is rejected. Inventory finds no later untouched NQ/MNQ 1m-or-finer holdout.
- Current candidate Pine SHA-256: `b48be3d0ffc38d442d859f7f50165a393247b36e0437cab965a76cc5dd316b1b`. No raw market bars are added to the repo.


### 2026-12-22 12:37 UTC — continuation artifact line-ending regression

- The published continuation runner initially regenerated its trade ledger with CRLF despite the committed ledger being LF, making `git diff --check` report every row after a replay. Added a red/green regression covering both the writer configuration and generated artifact, then set `csv.DictWriter(lineterminator="\n")`. Replayed the runner; the ledger now stays LF and both regressions pass. This is output formatting only; metrics and trade ledger values are unchanged.
- Final test count is now 11/11. Current continuation runner SHA-256 `6c25c7dfc052213422ec0eb73ef10a9642ae73965589ba75480846c7a93874bd`, result JSON SHA-256 `bbb1b8713af542ce303b2c943da5c3dd09404136df90b87436f4a5b5dcd0c30f`, ledger SHA-256 `66386584568b63802ee6b90688398d72d86458b2e1c77c8176530d75ab0376a4`.
