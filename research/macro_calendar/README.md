# US macro release calendar, 2022–2026

This 2026-12-22 snapshot supports historical time filters. It contains scheduled announcement times in America/New_York and UTC, with no economic readings, forecasts, surprises or prices. It covers the BLS Employment Situation (`NFP`), CPI and PPI, scheduled Fed policy statements (`FOMC`), national quarterly GDP estimates (`GDP`) and BEA Personal Income and Outlays (`PCE`). The last two entries on December 23, 2026 are future plans at this snapshot. A scheduled time does not establish when a vendor delivered a release.

## Choose the calendar available to the signal

```python
from datetime import date
from research.macro_calendar.build import release_times

# Use this set only for signals on the event's own ET date.
core = {"NFP", "CPI", "PPI", "FOMC"}
event_days = {t.date() for name, t in release_times("gate") if name in core}

# For a prior-evening decision use the signal's ET date, even across midnight.
known = release_times("gate", as_of_et=date(2026, 2, 4))
comparison = release_times("sensitivity")
```

Each pair holds an event code and an aware ET datetime. Multiple releases can overlap. Preserve them when testing a particular series, and deduplicate the local dates or windows when combining filters. Use an aware signal timestamp converted to ET before taking its date. Predeclare the event set, window and response before replay. No test of signal performance or join to market data was done here.

* **Gate** uses the schedule supported by dated advance evidence before midnight on each event day. An optional `as_of_et` date caps knowledge at the start of an earlier signal day. For cutoff day D, require a timed notice with `known_by_et < D`, and no withdrawal with `withdrawn_by_et < D`. Same-day notices take effect the following day. D is the earlier of the event and signal dates. Later revisions never rewrite earlier decisions. A missing gate row can mean insufficient evidence.
* **Sensitivity** uses the final published schedule in this snapshot, excluding withdrawn slots. It includes three revised dates with no verified earlier notice in this collection. This is a retrospective comparison only. Do not use it to decide trades.
* `known_by_et` and `withdrawn_by_et` are conservative evidence dates. An archived prior report's issue date supports its next-release notice. For changeable agency calendar pages the stated last-modified date bounds knowledge. These dates need not be the first day an announcement circulated. Agency archives can be edited and this reconstruction is not a vintage newsfeed.

| View | NFP | CPI | PPI | FOMC | GDP | PCE | Events | ET dates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gate | 59 | 59 | 59 | 40 | 60 | 60 | 337 | 317 |
| Sensitivity | 59 | 59 | 59 | 40 | 59 | 59 | 335 | 315 |

## Exceptions that change the comparison

The gate retains five original October 2025 plans because this collection lacks earlier timed withdrawals. These are deliberately stale risk windows. They were not release occurrences. Three revised dates lack sufficient advance notice evidence here.

| Event | Gate only | Sensitivity only |
|---|---|---|
| NFP | 2025-10-03 | 2025-11-20 |
| CPI | 2025-10-15 | 2025-10-24 |
| PPI | 2025-10-16 | 2026-01-14 |
| GDP | 2025-10-30 | — |
| PCE | 2025-10-31 | — |

The two PPI dates refer to different data months. September PPI moved to November 25 and both views include it. November PPI appeared on January 14, a date previously intended for December PPI. The separate October 2025 NFP, CPI and PPI releases were canceled. The BLS [lapse record](https://www.bls.gov/bls/2025-lapse-revised-release-dates.htm) and [CPI FAQ](https://www.bls.gov/cpi/additional-resources/2025-federal-government-shutdown-impact-cpi-faq.htm) document these disruptions. The [February 2026 calendar](https://www.bls.gov/schedule/2026/02_sched.htm), updated February 4, moves NFP from February 6 to 11 and CPI from February 11 to 13.

The [BEA GDP notice](https://www.bea.gov/news/blog/2025-12-10/economic-release-schedule-updates) records two Q3 2025 estimates instead of three. The [combined October and November PCE release](https://www.bea.gov/news/blog/2026-01-07/economic-release-schedule-updates-gdp-personal-income-and-outlays) counts once. The [December 23 data-only update](https://www.bea.gov/news/blog/2025-12-18/economic-release-update-personal-income-and-outlays-september-2025) does not count as a separate PCE report. Four PCE releases are at 10:00 ET. [BEA aligned PCE with GDP](https://www.bea.gov/news/blog/2026-02-09/faster-release-personal-income-outlays-same-time-gdp) starting February 20, 2026.

## Evidence and reproduction

[Evidence](evidence.csv) contains 387 normalized schedule and change records from 302 public documents with URL and SHA-256. The key is event, reference period and proposed ET date. Earlier documents may be from 2021. Each `schedule` or `revised` record comes from a prior report, calendar or agency announcement. A separate `withdraw` or `cancel` action ends a plan. For 19 withdrawn plans only the original date was verified, so `date_only` has no time or gate eligibility. An `ex_post` record has a final time but no verified advance date. [Events](events.csv) merges these into 361 slots, including 22 superseded and four canceled slots. Use the view flags or the Python API. Status, reference and eventual changes are audit metadata and must not be signal inputs.

The [Fed timing rule](https://www.federalreserve.gov/newsevents/pressreleases/monetary20130313a.htm) establishes 14:00 ET on decision day. Dated tentative schedules supplied the dates. The [Fed press archive](https://www.federalreserve.gov/json/ne-press.json) independently matched all 40 policy statements. Minutes, press conferences and emergency actions are outside scope. The [BLS annual calendars](https://www.bls.gov/bls/archived_sched.htm), [BEA archive](https://www.bea.gov/news/archive) and [BEA schedule](https://www.bea.gov/news/schedule/full) supplied checks of the final dates. The [archived OMB calendar](https://bidenwhitehouse.archives.gov/wp-content/uploads/2024/09/pfei_schedule_release_dates_cy2025_09202024.pdf) preserves withdrawn 2025 dates. Specific notice URLs and their captured hashes are in the evidence file.

Use Python 3.11+ with IANA timezone data. Run from the repository root.

```sh
python -B research/macro_calendar/build.py --check
python -B -m unittest research.macro_calendar.test_calendar
python -B -m unittest discover -s research -p 'test_*.py'
```

Omit `--check` to regenerate the CSV from frozen extracts offline. The build prints input and output hashes. The optional audit verifies raw document hashes, reparses 285 prior reports' next-release slots and checks the 40 Fed dates. Agency exception notices and OMB dates are transcribed and require manual review. Run against a cache of original documents named by digest. Add `--fetch` to request missing public sources (about 244 MB). Mutable pages can change even with identical dates. A changed digest stops the audit for inspection and leaves the frozen build unchanged.

```sh
python -B research/macro_calendar/check_sources.py /path/to/external/cache
```
