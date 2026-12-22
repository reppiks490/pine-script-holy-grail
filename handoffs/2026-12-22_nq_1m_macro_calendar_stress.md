# Frozen NQ candidate macro-calendar stress audit

**Descriptive stress screen only.** The frozen ledgers were generated from earlier Pine source hash `af2565c4…`; the current Pine source hash is included in the JSON and keeps the same entry profile after separately replay-checked session/close corrections. This classifies the existing 16-session NQ1! replay and six-session Yahoo NQ=F replay against source-qualified official release schedules. It does not tune the candidate or fit a calendar filter.

## Fixed event rule

Each event window is `[scheduled ET release time, release time + 15 minutes)`. A trade is classified when its entry **or** exit 1-minute bar opening timestamp falls in a window. A separate position-interval exposure flag is included in JSON. The counterfactual simply removes matching trades from the frozen list; it is not a re-simulation, so it does not model changed cooldown or later entries.

The source set is the official BLS 2026 calendar (all times explicitly Eastern), BEA full schedule and official UTC ICS calendar, and Federal Reserve 2026 FOMC calendar plus statement pages. BLS PPI, JOLTS, ECI and Productivity and Costs, and BEA GDP are included as source-qualified additional macro releases. Lower-priority BLS subnational/annual and import/export-price rows are documented but not treated as separate high-impact windows.

## Results

| Sample | Baseline trades / wins | Baseline win rate | Baseline PF | Baseline net | Baseline max close DD | Endpoint-window trades removed | Remaining trades / wins | Remaining win rate | Remaining PF | Remaining net | Remaining max close DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NQ1! (16 sessions) | 16 / 15 | 93.75% | 16.929 | $5,575 | $350 | 0 | 16 / 15 | 93.75% | 16.929 | $5,575 | $350 |
| Yahoo NQ=F (6 sessions) | 6 / 5 | 83.33% | 1.223 | $360 | $1,615 | 1 | 5 / 4 | 80.00% | 0.978 | -$35 | $1,615 |

## Event matches

- **NQ1!:** zero entry/exit endpoints in included post-release windows. Its Sep 16 trade opened 13:54 and exited 13:58 ET, before the Fed statement at 14:00.
- **Yahoo NQ=F:** one trade matched: Dec 16 entry and exit at 10:06 ET during the BLS Employer Costs/ECI 10:00–10:15 window. Removing that one winning trade changes the six-trade baseline from 5/6, +$360, PF 1.223 to 4/5, −$35, PF 0.978; max close DD stays $1,615 because the Dec 14 stop remains.
- BLS CPI and Employment Situation dates were Sep 11 and Sep 4 in the NQ sample. Their 08:30–08:45 windows do not contain any trade endpoint. JOLTS (Sep 1), Productivity (Sep 3), ECI (Sep 9), and PPI (Sep 10) also have no endpoint match.

## Dates outside observed samples

- NQ ends Sep 21. BEA PCE (August 2026) and third-estimate GDP are scheduled Sep 30, after the NQ tape.
- Yahoo starts Dec 14, after BLS Employment Situation (Dec 4), the FOMC statement (Dec 9), and CPI (Dec 10). Its final observed session is Dec 21; BEA PCE (November 2026) and third-estimate GDP are scheduled Dec 23, after the sample.
- PCE has no event date inside either observed window: the BEA schedule places July PCE on Aug 26 (before NQ), August PCE on Sep 30 (after NQ), October PCE on Nov 25 (before Yahoo), and November PCE on Dec 23 (after Yahoo).

## Limits

This audit covers only 16 and 6 sessions. The counterfactual is a retrospective row exclusion, not executable filter performance. Other-agency and private schedules, unscheduled headlines, and exact intraminute fills are not represented. No event effect or long-run strategy edge can be inferred.

Full event windows, timestamps, source URLs/content hashes, per-trade classifications, and metrics are in `nq_1m_macro_calendar_stress_2026-12-22.json`.
