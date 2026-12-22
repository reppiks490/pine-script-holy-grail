#!/usr/bin/env python3
"""Descriptive scheduled-release stress screen for two frozen NQ samples.

This does not rerun or retune the candidate. It reads the saved 16-session
NQ1! and six-session Yahoo NQ=F replay JSON files, classifies existing trade
entry/exit bar timestamps against a fixed 15-minute post-release window, and
reports a simple subset with endpoint-matching trades removed.

Run offline from /workspace:
    python -B nq_1m_macro_calendar_stress_2026-12-22.py
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
NQ_REPLAY = ROOT / "research/nq_1m_multires_execution_audit_2026-12-22.json"
YAHOO_REPLAY = ROOT / "research/nq_yahoo_1m_20mha_fixed_replay_2026-12-22.json"
PINE = ROOT / "pine/icarus_free_1m_supertrend_candidate.pine"
OUT_JSON = ROOT / "research/nq_1m_macro_calendar_stress_2026-12-22.json"
OUT_MD = ROOT / "research/nq_1m_macro_calendar_stress_2026-12-22.md"
EXPECTED_CURRENT_PINE_SHA = "5269fbd2de0d12ef8121fc7da9d8ca6ba3afb3ed7699f63ae9001148d110c0d1"
EXPECTED_FROZEN_PINE_SHA = "af2565c40ef9c6ecd76059ab2c93dc8751619b6e1d15269b0a0cfe650c36f18f"
EXPECTED_NQ_JSON_SHA = "b9c945625c8eb00de074a6f44b1529fb3aa508317fd8e5822c773b58f7d97194"
EXPECTED_YAHOO_JSON_SHA = "fc26ba3bba13f523fe5285460a5875b4c43a0416dcf2eb47e939f67ba4340cbe"
ET = ZoneInfo("America/New_York")
WINDOW_MINUTES = 15

SCHEDULE_SOURCES: dict[str, dict[str, Any]] = {
    "bls_2026_schedule": {
        "agency": "U.S. Bureau of Labor Statistics",
        "url": "https://www.bls.gov/schedule/2026/home.htm",
        "retrieved_utc": "2026-12-22T10:58:00Z",
        "http_status": 200,
        "content_type": "text/html",
        "bytes": 100877,
        "sha256": "1e1c700ec73ff073c990663942763dc8a3fd220eaf8f62f33a5d1ac00ccdf26c",
        "time_basis": "BLS page explicitly states: All times on calendar are Eastern Time.",
    },
    "bea_2026_full_schedule": {
        "agency": "U.S. Bureau of Economic Analysis",
        "url": "https://www.bea.gov/news/schedule/full",
        "retrieved_utc": "2026-12-22T10:58:00Z",
        "http_status": 200,
        "content_type": "text/html; charset=utf-8",
        "bytes": 131329,
        "sha256": "8ea2bae6c77ac3ebf3f4728d0e04e735608e3e2123b172b0dbc24ea8be9cb1cc",
        "time_basis": "Official BEA full schedule used for release dates/titles; the companion BEA ICS records exact timestamps in UTC.",
    },
    "bea_release_calendar_ics": {
        "agency": "U.S. Bureau of Economic Analysis",
        "url": "https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics",
        "retrieved_utc": "2026-12-22T11:00:00Z",
        "http_status": 200,
        "content_type": "text/plain; charset=utf-8",
        "bytes": 43669,
        "sha256": "532fef4dbe7fd1cf1d63b3597ed51f6e4f68186c34e62a9ace88e94849e32950",
        "time_basis": "The official ICS release DTSTART fields are UTC; converted to America/New_York with the 2026 EDT/EST offset.",
    },
    "fed_2026_fomc_calendar": {
        "agency": "Board of Governors of the Federal Reserve System",
        "url": "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm",
        "retrieved_utc": "2026-12-22T10:58:00Z",
        "http_status": 200,
        "content_type": "text/html",
        "bytes": 166056,
        "sha256": "978cf9b6bee0b9e00556f83c7bba458245700eec5902bef74b58863f39b261a2",
        "time_basis": "Official 2026 meeting dates; specific statement timestamps are verified against the statement pages below.",
    },
    "fed_sep_16_statement": {
        "agency": "Board of Governors of the Federal Reserve System",
        "url": "https://www.federalreserve.gov/newsevents/pressreleases/monetary20260916a.htm",
        "retrieved_utc": "2026-12-22T10:58:00Z",
        "http_status": 200,
        "content_type": "text/html",
        "bytes": 81698,
        "sha256": "3c8e61960b592bdc3c8dcc1b334dbc12c7568501129cc003530ddd442edc487c",
        "time_basis": "Statement page explicitly says: For release at 2:00 p.m. EDT.",
    },
    "fed_dec_09_statement": {
        "agency": "Board of Governors of the Federal Reserve System",
        "url": "https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm",
        "retrieved_utc": "2026-12-22T10:58:00Z",
        "http_status": 200,
        "content_type": "text/html",
        "bytes": 81700,
        "sha256": "2c873c59c4bd01a2ae2a4b4da7e45725722958ef264d570e2e4690b54236efcd",
        "time_basis": "Statement page explicitly says: For release at 2:00 p.m. EST; this date is outside the Yahoo sample.",
    },
}


def event(event_id: str, on: str, hm: str, label: str, agency: str,
          category: str, source: str, rationale: str,
          source_utc: str | None = None) -> dict[str, Any]:
    return {
        "event_id": event_id,
        "date_et": on,
        "time_et": hm,
        "label": label,
        "agency": agency,
        "classification": category,
        "source_id": source,
        "source_timestamp_utc": source_utc,
        "inclusion_rationale": rationale,
    }


# Fixed, source-qualified event universe. Core items were named in the task;
# additional BLS/BEA macro series are included because their official release
# schedules give exact dates/times. No dates were selected from trade outcomes.
EVENTS = [
    event("BLS-JOLTS-2026-09-01", "2026-09-01", "10:00", "Job Openings and Labor Turnover Survey for July 2026", "BLS", "additional_source_qualified", "bls_2026_schedule", "Scheduled 10:00 labor release.", "2026-09-01T14:00:00Z"),
    event("BLS-PRODUCTIVITY-2026-09-03", "2026-09-03", "08:30", "Productivity and Costs (Revised), 2nd Quarter 2026", "BLS", "additional_source_qualified", "bls_2026_schedule", "Scheduled 08:30 macro release.", "2026-09-03T12:30:00Z"),
    event("BLS-EMPLOYMENT-2026-09-04", "2026-09-04", "08:30", "Employment Situation for August 2026", "BLS", "core_requested", "bls_2026_schedule", "Monthly employment report.", "2026-09-04T12:30:00Z"),
    event("BLS-ECI-2026-09-09", "2026-09-09", "10:00", "Employer Costs for Employee Compensation for June 2026", "BLS", "additional_source_qualified", "bls_2026_schedule", "Employment cost index release; scheduled 10:00 macro series.", "2026-09-09T14:00:00Z"),
    event("BLS-PPI-2026-09-10", "2026-09-10", "08:30", "Producer Price Index for August 2026", "BLS", "additional_source_qualified", "bls_2026_schedule", "Monthly inflation release.", "2026-09-10T12:30:00Z"),
    event("BLS-CPI-2026-09-11", "2026-09-11", "08:30", "Consumer Price Index for August 2026", "BLS", "core_requested", "bls_2026_schedule", "Monthly inflation release; Real Earnings is listed at the same time and shares this event window.", "2026-09-11T12:30:00Z"),
    event("FED-FOMC-2026-09-16", "2026-09-16", "14:00", "FOMC statement", "Federal Reserve", "core_requested", "fed_2026_fomc_calendar+fed_sep_16_statement", "September 15–16 meeting; statement page confirms 2:00 p.m. EDT.", "2026-09-16T18:00:00Z"),
    event("BEA-GDP-2026-08-26", "2026-08-26", "08:30", "GDP (Second Estimate) and Corporate Profits, 2nd Quarter 2026", "BEA", "additional_source_qualified", "bea_2026_full_schedule+bea_release_calendar_ics", "Major GDP release; before NQ sample. Official ICS DTSTART 12:30Z.", "2026-08-26T12:30:00Z"),
    event("BEA-PCE-2026-08-26", "2026-08-26", "08:30", "Personal Income and Outlays, July 2026 (PCE)", "BEA", "core_requested", "bea_2026_full_schedule+bea_release_calendar_ics", "Monthly PCE release; before NQ sample. Official ICS DTSTART 12:30Z.", "2026-08-26T12:30:00Z"),
    event("BEA-GDP-2026-09-30", "2026-09-30", "08:30", "GDP (Third Estimate), Industries, Corporate Profits, State GDP and State Personal Income, 2nd Quarter 2026", "BEA", "additional_source_qualified", "bea_2026_full_schedule+bea_release_calendar_ics", "Major GDP release; after NQ sample. Official ICS DTSTART 12:30Z.", "2026-09-30T12:30:00Z"),
    event("BEA-PCE-2026-09-30", "2026-09-30", "08:30", "Personal Income and Outlays, August 2026 (PCE)", "BEA", "core_requested", "bea_2026_full_schedule+bea_release_calendar_ics", "Monthly PCE release; after NQ sample. Official ICS DTSTART 12:30Z.", "2026-09-30T12:30:00Z"),
    event("BEA-GDP-2026-11-25", "2026-11-25", "08:30", "GDP (Second Estimate) and Corporate Profits, 3rd Quarter 2026", "BEA", "additional_source_qualified", "bea_2026_full_schedule+bea_release_calendar_ics", "Major GDP release; before Yahoo sample. Official ICS DTSTART 13:30Z.", "2026-11-25T13:30:00Z"),
    event("BEA-PCE-2026-11-25", "2026-11-25", "08:30", "Personal Income and Outlays, October 2026 (PCE)", "BEA", "core_requested", "bea_2026_full_schedule+bea_release_calendar_ics", "Monthly PCE release; before Yahoo sample. Official ICS DTSTART 13:30Z.", "2026-11-25T13:30:00Z"),
    event("BLS-EMPLOYMENT-2026-12-04", "2026-12-04", "08:30", "Employment Situation for November 2026", "BLS", "core_requested", "bls_2026_schedule", "Latest scheduled Employment Situation before Yahoo sample.", "2026-12-04T13:30:00Z"),
    event("FED-FOMC-2026-12-09", "2026-12-09", "14:00", "FOMC statement", "Federal Reserve", "core_requested", "fed_2026_fomc_calendar+fed_dec_09_statement", "December 8–9 meeting; statement page confirms 2:00 p.m. EST; before Yahoo sample.", "2026-12-09T19:00:00Z"),
    event("BLS-CPI-2026-12-10", "2026-12-10", "08:30", "Consumer Price Index for November 2026", "BLS", "core_requested", "bls_2026_schedule", "Latest scheduled CPI before Yahoo sample.", "2026-12-10T13:30:00Z"),
    event("BLS-PPI-2026-12-15", "2026-12-15", "08:30", "Producer Price Index for November 2026", "BLS", "additional_source_qualified", "bls_2026_schedule", "Monthly inflation release.", "2026-12-15T13:30:00Z"),
    event("BLS-ECI-2026-12-16", "2026-12-16", "10:00", "Employer Costs for Employee Compensation for September 2026", "BLS", "additional_source_qualified", "bls_2026_schedule", "Employment cost index release; scheduled 10:00 macro series.", "2026-12-16T15:00:00Z"),
    event("BEA-GDP-2026-12-23", "2026-12-23", "08:30", "GDP (Third Estimate), Industries, Corporate Profits, State GDP and State Personal Income, 3rd Quarter 2026", "BEA", "additional_source_qualified", "bea_2026_full_schedule+bea_release_calendar_ics", "Major GDP release; after Yahoo sample. Official ICS DTSTART 13:30Z.", "2026-12-23T13:30:00Z"),
    event("BEA-PCE-2026-12-23", "2026-12-23", "08:30", "Personal Income and Outlays, November 2026 (PCE)", "BEA", "core_requested", "bea_2026_full_schedule+bea_release_calendar_ics", "Monthly PCE release; after Yahoo sample. Official ICS DTSTART 13:30Z.", "2026-12-23T13:30:00Z"),
]

# Official BLS rows within the two periods that were not promoted to separate
# high-impact windows. CPI/Real Earnings on Sep 11 are simultaneous; other
# subnational, annual, or trade-price entries are identified but not counted.
LOWER_PRIORITY_BLS_ROWS = [
    {"date_et": "2026-09-02", "time_et": "10:00", "label": "Metropolitan Area Employment and Unemployment (Monthly) for July 2026", "reason": "Subnational release; not included as a major market-wide macro event."},
    {"date_et": "2026-09-11", "time_et": "08:30", "label": "Real Earnings for August 2026", "reason": "Same scheduled timestamp as CPI; shares the CPI event window rather than creating a duplicate event."},
    {"date_et": "2026-09-16", "time_et": "08:30", "label": "U.S. Import and Export Price Indexes for August 2026", "reason": "Lower-priority BLS price series; not included in the fixed high-impact event universe."},
    {"date_et": "2026-09-18", "time_et": "10:00", "label": "State Employment and Unemployment (Monthly) for August 2026", "reason": "Subnational release; not included as a major market-wide macro event."},
    {"date_et": "2026-12-16", "time_et": "10:00", "label": "College Enrollment and Work Activity of High School Graduates for Annual 2025", "reason": "Annual education release; not included as a market-wide macro event."},
    {"date_et": "2026-12-17", "time_et": "08:30", "label": "U.S. Import and Export Price Indexes for November 2026", "reason": "Lower-priority BLS price series; not included in the fixed high-impact event universe."},
    {"date_et": "2026-12-18", "time_et": "10:00", "label": "State Employment and Unemployment (Monthly) for November 2026", "reason": "Subnational release; not included as a major market-wide macro event."},
    {"date_et": "2026-12-18", "time_et": "10:00", "label": "Work Experience of the Population (Annual) for 2025", "reason": "Annual labor report; not included as a market-wide macro event."},
]


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_et(s: str) -> datetime:
    value = datetime.fromisoformat(s)
    return value.astimezone(ET)


def event_times() -> list[dict[str, Any]]:
    out = []
    for raw in EVENTS:
        local = datetime.combine(date.fromisoformat(raw["date_et"]),
                                 time.fromisoformat(raw["time_et"]), ET)
        row = dict(raw)
        row["window_start_et"] = local.isoformat()
        row["window_end_exclusive_et"] = (local + timedelta(minutes=WINDOW_MINUTES)).isoformat()
        row["window_start_utc"] = local.astimezone(timezone.utc).isoformat()
        row["window_end_exclusive_utc"] = (local + timedelta(minutes=WINDOW_MINUTES)).astimezone(timezone.utc).isoformat()
        out.append(row)
    return sorted(out, key=lambda row: (row["date_et"], row["time_et"], row["event_id"]))


def summarize(trades: list[dict[str, Any]], sessions: int) -> dict[str, Any]:
    pnls = [float(t["net_usd"]) for t in trades]
    wins = [x for x in pnls if x > 0]
    losses = [x for x in pnls if x < 0]
    gross_win, gross_loss = sum(wins), sum(losses)
    equity = peak = dd = 0.0
    exit_reasons: dict[str, int] = {}
    for trade in trades:
        equity += float(trade["net_usd"])
        peak = max(peak, equity)
        dd = max(dd, peak - equity)
        reason = trade.get("exit_reason", "unknown")
        exit_reasons[reason] = exit_reasons.get(reason, 0) + 1
    n = len(pnls)
    return {
        "sessions": sessions,
        "trades": n,
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": 100.0 * len(wins) / n if n else 0.0,
        "net_usd": sum(pnls),
        "expectancy_usd_per_trade": sum(pnls) / n if n else 0.0,
        "profit_factor": gross_win / abs(gross_loss) if gross_loss < 0 else None,
        "average_win_usd": gross_win / len(wins) if wins else 0.0,
        "average_loss_usd": gross_loss / len(losses) if losses else 0.0,
        "max_trade_close_drawdown_usd": dd,
        "trades_per_5_sessions": n * 5.0 / sessions if sessions else 0.0,
        "exit_reasons": exit_reasons,
    }


def with_trade_fields(sample_key: str, trades: list[dict[str, Any]],
                      events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    windows = [(e, parse_et(e["window_start_et"]), parse_et(e["window_end_exclusive_et"]))
               for e in events]
    for original in trades:
        entry = parse_et(original["entry_et"])
        exit_ = parse_et(original["exit_et"])
        entry_matches = []
        exit_matches = []
        overlap_matches = []
        for ev, start, end in windows:
            if start <= entry < end:
                entry_matches.append(ev["event_id"])
            if start <= exit_ < end:
                exit_matches.append(ev["event_id"])
            # Supplementary flag: trade is already open at some point in a
            # window. Timestamp semantics are minute-bar opens, not exact fills.
            if entry < end and exit_ >= start:
                overlap_matches.append(ev["event_id"])
        row = dict(original)
        row["sample"] = sample_key
        row["entry_event_window_ids"] = entry_matches
        row["exit_event_window_ids"] = exit_matches
        row["entry_or_exit_in_event_window"] = bool(entry_matches or exit_matches)
        row["position_interval_overlaps_event_window_ids"] = overlap_matches
        row["position_interval_overlaps_event_window"] = bool(overlap_matches)
        row["classification_note"] = "Entry/exit values are one-minute bar opening timestamps; exact intraminute bracket fill time is unavailable. Primary exclusion is entry OR exit timestamp in [release, release+15m)."
        out.append(row)
    return out


def session_event_status(event_rows: list[dict[str, Any]], session_dates: list[str]) -> list[dict[str, Any]]:
    observed = set(session_dates)
    lo = min(session_dates) if session_dates else None
    hi = max(session_dates) if session_dates else None
    out = []
    for ev in event_rows:
        row = dict(ev)
        if ev["date_et"] in observed:
            status = "on_observed_sample_session"
        elif lo and ev["date_et"] < lo:
            status = "before_sample"
        elif hi and ev["date_et"] > hi:
            status = "after_sample"
        elif lo and hi:
            status = "inside_date_span_but_no_sample_session"
        else:
            status = "no_sample_session_dates"
        row["sample_date_status"] = status
        out.append(row)
    return out


def audit_sample(sample_key: str, input_json: dict[str, Any], trades: list[dict[str, Any]],
                 sessions: list[str], source_metrics: dict[str, Any]) -> dict[str, Any]:
    all_events = event_times()
    sample_events = session_event_status(all_events, sessions)
    classified = with_trade_fields(sample_key, trades, all_events)
    endpoint_excluded = [t for t in classified if t["entry_or_exit_in_event_window"]]
    endpoint_retained = [t for t in classified if not t["entry_or_exit_in_event_window"]]
    any_exposure = [t for t in classified if t["position_interval_overlaps_event_window"]]
    reconstructed = summarize(trades, len(sessions))
    expected = {
        "trades": source_metrics.get("trades"),
        "wins": source_metrics.get("wins"),
        "win_rate_pct": source_metrics.get("win_rate_pct"),
        "net_usd": source_metrics.get("net_usd"),
        "profit_factor": source_metrics.get("profit_factor"),
        "max_trade_close_drawdown_usd": source_metrics.get("max_trade_close_drawdown_usd"),
    }
    exact = True
    for key, val in expected.items():
        got = reconstructed[key]
        if val is None:
            exact &= got is None
        elif isinstance(val, (float, int)):
            exact &= got is not None and abs(float(got) - float(val)) < 1e-8
        else:
            exact &= got == val
    per_event = []
    for ev in sample_events:
        ids = ev["event_id"]
        e_trades = [t for t in classified if ids in t["entry_event_window_ids"] or ids in t["exit_event_window_ids"]]
        held = [t for t in classified if ids in t["position_interval_overlaps_event_window_ids"]]
        per_event.append({
            "event_id": ids,
            "date_et": ev["date_et"],
            "time_et": ev["time_et"],
            "label": ev["label"],
            "sample_date_status": ev["sample_date_status"],
            "entry_or_exit_endpoint_trade_count": len(e_trades),
            "position_interval_overlap_trade_count": len(held),
            "matched_trade_entry_times_et": [t["entry_et"] for t in e_trades],
        })
    return {
        "sample": sample_key,
        "sessions_et": sessions,
        "observed_session_count": len(sessions),
        "sample_start_et": min(sessions) if sessions else None,
        "sample_end_et": max(sessions) if sessions else None,
        "source_replay_metrics": source_metrics,
        "reconstructed_baseline_metrics": reconstructed,
        "baseline_metrics_match_source_json": exact,
        "post_release_event_windows_including_nearby_out_of_sample_dates": sample_events,
        "trade_event_matches": classified,
        "event_endpoint_trade_count": len(endpoint_excluded),
        "position_interval_exposure_trade_count": len(any_exposure),
        "excluded_event_window_trade_rows": endpoint_excluded,
        "baseline": reconstructed,
        "descriptive_counterfactual_excluding_entry_or_exit_in_event_window": summarize(endpoint_retained, len(sessions)),
        "descriptive_counterfactual_scope": "Simple subset of the frozen trade list; no strategy replay, trade re-sequencing, cooldown recomputation, or filter fitting. It is not the expected performance of a deployable event filter.",
        "event_level_counts": per_event,
    }


def run() -> dict[str, Any]:
    current_pine_sha = file_sha(PINE)
    nq_sha = file_sha(NQ_REPLAY)
    yahoo_sha = file_sha(YAHOO_REPLAY)
    if current_pine_sha != EXPECTED_CURRENT_PINE_SHA:
        raise ValueError("Current Pine source hash changed; refresh the frozen evidence plan")
    if nq_sha != EXPECTED_NQ_JSON_SHA or yahoo_sha != EXPECTED_YAHOO_JSON_SHA:
        raise ValueError("Input replay JSON hash changed; refusing to audit a different baseline")
    nq = json.loads(NQ_REPLAY.read_text(encoding="utf-8"))
    yahoo = json.loads(YAHOO_REPLAY.read_text(encoding="utf-8"))
    frozen_pine_sha = nq["candidate"]["pine_sha256"]
    if frozen_pine_sha != EXPECTED_FROZEN_PINE_SHA:
        raise ValueError("NQ replay metadata does not match frozen candidate")
    profile = yahoo["profile"]
    if not (profile["base_supertrend_atr"] == 14 and profile["base_supertrend_factor"] == 3.5
            and profile["htf_supertrend_atr"] == 14 and profile["htf_supertrend_factor"] == 3.5
            and profile["target_points"] == 20 and profile["initial_risk_cap_points"] == 80
            and profile["minimum_entry_spacing_minutes"] == 360):
        raise ValueError("Yahoo replay settings differ from frozen candidate")

    nq_trade_rows = [dict(t, net_usd=t["net_usd"]) for t in nq["base_replay"]["trade_rows"]]
    nq_sessions = sorted({parse_et(t["entry_et"]).date().isoformat() for t in nq_trade_rows})
    if len(nq_sessions) != nq["base_replay"]["rth_sessions"]:
        raise ValueError("NQ trade rows do not enumerate every observed RTH session")
    yahoo_trade_rows = [dict(t, net_usd=t["net_usd"]) for t in yahoo["trades"]]
    yahoo_sessions = list(yahoo["coverage"]["rth_sessions_et"])
    if len(yahoo_sessions) != yahoo["coverage"]["number_of_rth_sessions"]:
        raise ValueError("Yahoo replay session-count mismatch")

    sample_results = {
        "nq1_continuous_contract_16_sessions": audit_sample(
            "nq1_continuous_contract_16_sessions", nq, nq_trade_rows,
            nq_sessions, nq["base_replay"]["metrics"]),
        "yahoo_nqf_6_sessions": audit_sample(
            "yahoo_nqf_6_sessions", yahoo, yahoo_trade_rows,
            yahoo_sessions, yahoo["metrics_all"]),
    }
    return {
        "status": "descriptive_macro_calendar_stress_audit_not_a_filter_validation",
        "audit_date": "2026-12-22",
        "frozen_candidate": {
            "frozen_trade_list_pine_sha256": frozen_pine_sha,
            "current_pine_sha256": current_pine_sha,
            "current_source_relationship": "The event audit classifies frozen trade ledgers generated from the recorded older Pine source hash; the current Pine keeps the same profile inputs and its 1m entry/close parity changes were separately replay-checked on the NQ sample.",
            "model": "standard NQ 1m Supertrend(14,3.5) flip, confirmed 20m HA direction gate, next 1m open, TP20, initial risk cap80 with Pine ST-based stop and completed-bar ST trail, 360m spacing, RTH entry and EOD flat",
            "execution_assumptions": "one contract, $20/point, $2.50 per side, 2 ticks adverse market-side slippage, 1m stop-first same-bar ambiguity handling",
            "event_calendar_was_not_used_in_signal_or_exit_generation": True,
        },
        "predeclared_window": {
            "definition": "For each scheduled release timestamp t in America/New_York, the fixed post-release window is [t, t + 15 minutes).",
            "primary_trade_classification": "A trade is event-window classified if its entry OR exit 1m bar opening timestamp is within any fixed window.",
            "secondary_exposure_flag": "Also reports whether the trade's entry-to-exit timestamp interval intersects a window; this does not drive the primary exclusion subset.",
            "counterfactual": "Remove primary event-window endpoint trades from the saved trade list only; do not rerun, fit, or re-sequence the strategy.",
            "timestamp_semantics": "Entry/exit timestamps come from 1-minute bar opening timestamps. Exact intraminute target/stop touch times and queue fills are unavailable.",
        },
        "schedule_sources": SCHEDULE_SOURCES,
        "official_event_universe": event_times(),
        "lower_priority_official_bls_rows_not_counted_as_separate_event_windows": LOWER_PRIORITY_BLS_ROWS,
        "inputs": {
            "nq_replay_json": {"path": str(NQ_REPLAY), "sha256": nq_sha, "sessions": len(nq_sessions), "trades": len(nq_trade_rows)},
            "yahoo_replay_json": {"path": str(YAHOO_REPLAY), "sha256": yahoo_sha, "sessions": len(yahoo_sessions), "trades": len(yahoo_trade_rows), "raw_ohlc_sha256": yahoo["source"]["sha256"]},
        },
        "samples": sample_results,
        "interpretation": [
            "NQ1! includes scheduled BLS Employment Situation (Sep 4), CPI (Sep 11), source-qualified BLS 10:00/08:30 releases, and the Sep 16 FOMC statement. None of the 16 candidate trade entry/exit endpoints falls in the fixed included windows; the Sep 16 trade closed at 13:58 ET, before the 14:00 FOMC statement.",
            "The six-session Yahoo NQ=F sample includes the scheduled BLS PPI on Dec 15 and Employer Costs/ECI release at 10:00 ET on Dec 16. The Dec 16 trade's entry and exit are both timestamped 10:06 ET, within the fixed 10:00–10:15 window.",
            "The PCE dates adjacent to these windows were not observed: July 2026 PCE was scheduled Aug 26, before NQ; August PCE was scheduled Sep 30, after NQ; October PCE was Nov 25, before Yahoo; November PCE is scheduled Dec 23, after Yahoo. Yahoo also starts after Dec 4 Employment, Dec 9 FOMC, and Dec 10 CPI.",
            "Only the explicitly named BLS/BEA/Federal Reserve schedule set and source-qualified BLS PPI/JOLTS/ECI/Productivity and BEA GDP additions are represented. This is not a complete market-news calendar: private ISM/Conference Board releases and other-agency schedules are not classified here.",
            "The event-excluded subset is a retrospective descriptive slice, not a deployable event filter. With 16 and 6 sessions, these results cannot estimate event effects or durable accuracy, frequency, PF, or drawdown.",
        ],
        "limitations": [
            "The NQ1! sample has 16 sessions and 16 trades; the Yahoo NQ=F sample has 6 sessions and 6 trades. Both are too small for a meaningful event study.",
            "The two feeds/windows are separate, not pooled or continuous. Yahoo NQ=F contract-roll construction is not verified in this audit.",
            "Only scheduled official releases are included. Unscheduled news and source-qualified events outside the stated BLS/BEA/Fed scope may affect trades.",
            "The fixed 15-minute window is a predeclared diagnostic choice, not an optimized duration. No event-window rule was tuned against outcomes.",
            "Filtering saved trades does not simulate changes to cooldown, position state, or later eligible signals; counterfactual metrics are not realizable strategy performance.",
            "One-minute OHLC replay records exit bars, not exact intraminute fill timestamps; entry/exit endpoint matching is therefore bar-time classification only.",
        ],
    }


def money(x: float) -> str:
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def pf_text(x: float | None) -> str:
    return "∞" if x is None else f"{x:.3f}"


def md_report(data: dict[str, Any]) -> str:
    s = data["samples"]
    lines = [
        "# Frozen NQ candidate macro-calendar stress audit",
        "",
        "**Descriptive stress screen only.** The frozen ledgers were generated from earlier Pine source hash `af2565c4…`; the current Pine source hash is included in the JSON and keeps the same entry profile after separately replay-checked session/close corrections. This classifies the existing 16-session NQ1! replay and six-session Yahoo NQ=F replay against source-qualified official release schedules. It does not tune the candidate or fit a calendar filter.",
        "",
        "## Fixed event rule",
        "",
        "Each event window is `[scheduled ET release time, release time + 15 minutes)`. A trade is classified when its entry **or** exit 1-minute bar opening timestamp falls in a window. A separate position-interval exposure flag is included in JSON. The counterfactual simply removes matching trades from the frozen list; it is not a re-simulation, so it does not model changed cooldown or later entries.",
        "",
        "The source set is the official BLS 2026 calendar (all times explicitly Eastern), BEA full schedule and official UTC ICS calendar, and Federal Reserve 2026 FOMC calendar plus statement pages. BLS PPI, JOLTS, ECI and Productivity and Costs, and BEA GDP are included as source-qualified additional macro releases. Lower-priority BLS subnational/annual and import/export-price rows are documented but not treated as separate high-impact windows.",
        "",
        "## Results",
        "",
        "| Sample | Baseline trades / wins | Baseline win rate | Baseline PF | Baseline net | Baseline max close DD | Endpoint-window trades removed | Remaining trades / wins | Remaining win rate | Remaining PF | Remaining net | Remaining max close DD |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, label in [("nq1_continuous_contract_16_sessions", "NQ1! (16 sessions)"), ("yahoo_nqf_6_sessions", "Yahoo NQ=F (6 sessions)")]:
        r = s[key]
        b = r["baseline"]
        c = r["descriptive_counterfactual_excluding_entry_or_exit_in_event_window"]
        lines.append(
            f"| {label} | {b['trades']} / {b['wins']} | {b['win_rate_pct']:.2f}% | {pf_text(b['profit_factor'])} | {money(b['net_usd'])} | {money(b['max_trade_close_drawdown_usd'])} | {r['event_endpoint_trade_count']} | {c['trades']} / {c['wins']} | {c['win_rate_pct']:.2f}% | {pf_text(c['profit_factor'])} | {money(c['net_usd'])} | {money(c['max_trade_close_drawdown_usd'])} |"
        )
    lines.extend([
        "",
        "## Event matches",
        "",
        "- **NQ1!:** zero entry/exit endpoints in included post-release windows. Its Sep 16 trade opened 13:54 and exited 13:58 ET, before the Fed statement at 14:00.",
        "- **Yahoo NQ=F:** one trade matched: Dec 16 entry and exit at 10:06 ET during the BLS Employer Costs/ECI 10:00–10:15 window. Removing that one winning trade changes the six-trade baseline from 5/6, +$360, PF 1.223 to 4/5, −$35, PF 0.978; max close DD stays $1,615 because the Dec 14 stop remains.",
        "- BLS CPI and Employment Situation dates were Sep 11 and Sep 4 in the NQ sample. Their 08:30–08:45 windows do not contain any trade endpoint. JOLTS (Sep 1), Productivity (Sep 3), ECI (Sep 9), and PPI (Sep 10) also have no endpoint match.",
        "",
        "## Dates outside observed samples",
        "",
        "- NQ ends Sep 21. BEA PCE (August 2026) and third-estimate GDP are scheduled Sep 30, after the NQ tape.",
        "- Yahoo starts Dec 14, after BLS Employment Situation (Dec 4), the FOMC statement (Dec 9), and CPI (Dec 10). Its final observed session is Dec 21; BEA PCE (November 2026) and third-estimate GDP are scheduled Dec 23, after the sample.",
        "- PCE has no event date inside either observed window: the BEA schedule places July PCE on Aug 26 (before NQ), August PCE on Sep 30 (after NQ), October PCE on Nov 25 (before Yahoo), and November PCE on Dec 23 (after Yahoo).",
        "",
        "## Limits",
        "",
        "This audit covers only 16 and 6 sessions. The counterfactual is a retrospective row exclusion, not executable filter performance. Other-agency and private schedules, unscheduled headlines, and exact intraminute fills are not represented. No event effect or long-run strategy edge can be inferred.",
        "",
        "Full event windows, timestamps, source URLs/content hashes, per-trade classifications, and metrics are in `nq_1m_macro_calendar_stress_2026-12-22.json`.",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    data = run()
    OUT_JSON.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(md_report(data), encoding="utf-8")
    print(json.dumps({
        "status": data["status"],
        "samples": {k: {
            "baseline": {x: v["baseline"][x] for x in ("trades", "wins", "win_rate_pct", "profit_factor", "net_usd", "max_trade_close_drawdown_usd")},
            "event_endpoint_trade_count": v["event_endpoint_trade_count"],
            "excluded_counterfactual": {x: v["descriptive_counterfactual_excluding_entry_or_exit_in_event_window"][x] for x in ("trades", "wins", "win_rate_pct", "profit_factor", "net_usd", "max_trade_close_drawdown_usd")},
        } for k, v in data["samples"].items()},
        "json": str(OUT_JSON),
        "markdown": str(OUT_MD),
    }, indent=2))


if __name__ == "__main__":
    main()
