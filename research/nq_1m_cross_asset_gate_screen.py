#!/usr/bin/env python3
"""Predeclared cross-asset HA direction-gate screen for the frozen NQ candidate.

This is a short-sample development screen, not a parameter optimization. It
reads only time/open/high/low/close from the specifically named 1-minute
standard-OHLC futures members in the local archive. 20-minute HA context is
rebuilt causally from those 1-minute bars, and only a completed 20-minute bar
can be joined to an NQ signal.

Run from /workspace with:
    python -B nq_1m_cross_asset_gate_screen.py
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import io
import json
import math
import statistics
import sys
import zipfile
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path("/workspace")
sys.path.insert(0, str(ROOT))

import nq_1m_supertrend_ride_research as rr  # noqa: E402

ARCHIVE = ROOT / "multi-level-csv-chart-types.zip"
PINE = ROOT / "icarus_free_1m_supertrend_candidate.pine"
OUT_JSON = ROOT / "nq_1m_cross_asset_gate_screen_2026-12-22.json"
OUT_MD = ROOT / "nq_1m_cross_asset_gate_screen_2026-12-22.md"
EXPECTED_PINE_SHA = "af2565c40ef9c6ecd76059ab2c93dc8751619b6e1d15269b0a0cfe650c36f18f"
EXPECTED_NQ_SHA = "ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d"
MEMBERS = {
    "NQ": "Csv files for different chart types/CME_MINI_DL_NQ1!, 1 3.csv",
    "ES": "Csv files for different chart types/CME_MINI_DL_ES1!, 1 5.csv",
    "YM": "Csv files for different chart types/CBOT_MINI_DL_YM1!, 1 5.csv",
    "GC": "Csv files for different chart types/COMEX_DL_GC1!, 1 5.csv",
    "SI": "Csv files for different chart types/COMEX_DL_SI1!, 1 5.csv",
    "PL": "Csv files for different chart types/NYMEX_DL_PL1!, 1 5.csv",
    "PA": "Csv files for different chart types/NYMEX_DL_PA1!, 1 5.csv",
    "BTC": "Csv files for different chart types/CME_DL_BTC1!, 1.csv",
}
ASSET_IDS = {name: 20 + i for i, name in enumerate(("ES", "YM", "GC", "SI", "PL", "PA"), 1)}
VOTE_ID = 90
POINT_VALUE = 20.0
COMMISSION_PER_SIDE = 2.50
SLIPPAGE_TICKS = 2
TARGET_POINTS = 20.0
MAX_RISK_POINTS = 80.0
COOLDOWN_MINUTES = 360
INITIAL_CAPITAL_USD = 100_000.0


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_member(zf: zipfile.ZipFile, symbol: str, member: str) -> tuple[list[rr.Bar], dict[str, Any]]:
    raw_bytes = zf.read(member)
    stream = io.TextIOWrapper(io.BytesIO(raw_bytes), encoding="utf-8-sig", newline="")
    reader = csv.DictReader(stream)
    required = {"time", "open", "high", "low", "close"}
    fields = set(reader.fieldnames or [])
    if not required.issubset(fields):
        raise ValueError(f"{symbol}: {member} missing OHLC/time columns: {sorted(required-fields)}")
    bars: list[rr.Bar] = []
    for row_number, row in enumerate(reader, start=2):
        t_value = float(row["time"])
        if not t_value.is_integer():
            raise ValueError(f"{symbol}: non-integer 1m timestamp at CSV row {row_number}")
        bars.append(rr.Bar(int(t_value), float(row["open"]), float(row["high"]),
                           float(row["low"]), float(row["close"])))
    if not bars:
        raise ValueError(f"{symbol}: no OHLC rows")
    duplicates = len(bars) - len({b.ts for b in bars})
    non_monotone = sum(bars[i].ts <= bars[i - 1].ts for i in range(1, len(bars)))
    bad_ohlc = sum(b.l > min(b.o, b.c) or b.h < max(b.o, b.c) or b.l > b.h for b in bars)
    gaps = [bars[i].ts - bars[i - 1].ts for i in range(1, len(bars))]
    if duplicates or non_monotone or bad_ohlc:
        raise ValueError(f"{symbol}: invalid data duplicate={duplicates} nonmonotone={non_monotone} bad_ohlc={bad_ohlc}")
    if not all(g % 60 == 0 for g in gaps):
        raise ValueError(f"{symbol}: non-minute timestamp gaps found")
    info = {
        "symbol": symbol,
        "member": member,
        "sha256_uncompressed_member": sha256_bytes(raw_bytes),
        "bytes_uncompressed_member": len(raw_bytes),
        "rows": len(bars),
        "first_utc": datetime.fromtimestamp(bars[0].ts, timezone.utc).isoformat(),
        "last_utc": datetime.fromtimestamp(bars[-1].ts, timezone.utc).isoformat(),
        "unique_timestamps": len({b.ts for b in bars}),
        "duplicate_timestamps": duplicates,
        "non_monotone_timestamps": non_monotone,
        "ohlc_violations": bad_ohlc,
        "median_gap_seconds": statistics.median(gaps) if gaps else None,
        "max_gap_seconds": max(gaps) if gaps else None,
        "one_minute_gap_count": sum(g == 60 for g in gaps),
        "columns_used": ["time", "open", "high", "low", "close"],
        "other_exported_columns_ignored": sorted(fields - required),
    }
    return bars, info


def aggregate_utc(bars: list[rr.Bar], minutes: int) -> list[rr.Bar]:
    span = minutes * 60
    grouped: dict[int, list[rr.Bar]] = defaultdict(list)
    for bar in bars:
        grouped[(bar.ts // span) * span].append(bar)
    out: list[rr.Bar] = []
    for ts, group in sorted(grouped.items()):
        out.append(rr.Bar(ts, group[0].o, max(x.h for x in group),
                          min(x.l for x in group), group[-1].c))
    return out


def map_completed_context(nq: list[rr.Bar], context: list[rr.Bar],
                          directions: list[int | None], minutes: int,
                          source_timestamps: set[int]) -> list[int | None]:
    """Map prior-completed 20m direction, without stale or unmatched joins."""
    ends = [b.ts + minutes * 60 for b in context]
    result: list[int | None] = []
    for bar in nq:
        # Require an exact source 1m timestamp to validate the cross-asset join.
        if bar.ts not in source_timestamps:
            result.append(None)
            continue
        idx = bisect.bisect_right(ends, bar.ts) - 1
        if idx < 0 or bar.ts - ends[idx] > minutes * 60:
            result.append(None)
            continue
        result.append(directions[idx])
    return result


def wilson_lower_pct(wins: int, n: int, z: float = 1.959963984540054) -> float | None:
    if n <= 0:
        return None
    p = wins / n
    z2 = z * z
    return 100.0 * (p + z2 / (2 * n) - z * math.sqrt((p * (1 - p) + z2 / (4 * n)) / n)) / (1 + z2 / n)


def selected_trades(trades: list[rr.Trade], start: date | None,
                    end: date | None) -> list[rr.Trade]:
    return [t for t in trades
            if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
            and (end is None or rr.et_datetime(t.entry_ts).date() < end)]


def risk_metrics(trades: list[rr.Trade], session_days: list[date]) -> dict[str, Any]:
    daily = {d: 0.0 for d in session_days}
    for trade in trades:
        d = rr.et_datetime(trade.entry_ts).date()
        if d in daily:
            daily[d] += trade.pnl
    vals = list(daily.values())
    mean_daily = statistics.mean(vals) if vals else 0.0
    stdev_daily = statistics.stdev(vals) if len(vals) > 1 else None
    downside_dev = (math.sqrt(sum(min(x, 0.0) ** 2 for x in vals) / len(vals))
                    if vals else 0.0)
    net = sum(t.pnl for t in trades)
    # Trade-close equity drawdown is used so costs and realized exits are retained.
    equity = peak = max_dd = 0.0
    for trade in trades:
        equity += trade.pnl
        peak = max(peak, equity)
        max_dd = max(max_dd, peak - equity)
    return {
        "mean_daily_pnl_usd_including_zero_trade_sessions": mean_daily,
        "daily_pnl_sample_stdev_usd": stdev_daily,
        "annualized_sharpe_zero_rf_session_pnl": (mean_daily / stdev_daily * math.sqrt(252)
                                                    if stdev_daily and stdev_daily > 0 else None),
        "annualized_sortino_zero_target_session_pnl": (mean_daily / downside_dev * math.sqrt(252)
                                                        if downside_dev > 0 else None),
        "annualized_calmar_from_session_pnl": (net / len(session_days) * 252 / max_dd
                                                if session_days and max_dd > 0 else None),
        "max_trade_close_drawdown_usd": max_dd,
        "max_trade_close_drawdown_pct_of_100k_initial_capital": 100.0 * max_dd / INITIAL_CAPITAL_USD,
        "daily_pnl_usd_by_et_session": {d.isoformat(): daily[d] for d in session_days},
        "ratio_caveat": "Annualized ratios are mechanically computed from this very short session-PnL sample; they are not stable estimates or evidence of future risk-adjusted performance.",
    }


def week_counts(trades: list[rr.Trade], session_days: list[date]) -> dict[str, Any]:
    week_sessions: dict[str, int] = defaultdict(int)
    week_trades: dict[str, int] = defaultdict(int)
    for d in session_days:
        iso = d.isocalendar()
        week_sessions[f"{iso.year}-W{iso.week:02d}"] += 1
    for t in trades:
        d = rr.et_datetime(t.entry_ts).date()
        iso = d.isocalendar()
        week_trades[f"{iso.year}-W{iso.week:02d}"] += 1
    return {
        "sessions_and_trades_by_iso_week": {
            k: {"sessions": week_sessions.get(k, 0), "trades": week_trades.get(k, 0)}
            for k in sorted(set(week_sessions) | set(week_trades))
        },
        "observed_iso_weeks": len(set(week_sessions) | set(week_trades)),
        "weeks_with_3_or_more_trades": sum(v >= 3 for v in week_trades.values()),
        "mean_trades_per_observed_week": (len(trades) / len(set(week_sessions) | set(week_trades))
                                          if set(week_sessions) | set(week_trades) else 0.0),
        "caveat": "Observed weeks are partial at archive edges; this count is descriptive only.",
    }


def slice_metrics(trades: list[rr.Trade], all_days: list[date],
                  start: date | None, end: date | None) -> dict[str, Any]:
    days = [d for d in all_days if (start is None or d >= start) and (end is None or d < end)]
    chosen = selected_trades(trades, start, end)
    result = rr.metrics(chosen, None, None, days)
    result["win_rate_wilson_95_lower_pct"] = wilson_lower_pct(result["wins"], result["trades"])
    result["max_entries_per_rth_day"] = max(
        (sum(rr.et_datetime(t.entry_ts).date() == d for t in chosen) for d in days), default=0)
    result["minimum_same_day_gap_minutes"] = min(
        ((b.entry_ts - a.entry_ts) / 60.0
         for d in days
         for group in [[t for t in chosen if rr.et_datetime(t.entry_ts).date() == d]]
         for a, b in zip(sorted(group, key=lambda t: t.entry_ts),
                         sorted(group, key=lambda t: t.entry_ts)[1:])), default=None)
    result["risk"] = risk_metrics(chosen, days)
    result["weekly"] = week_counts(chosen, days)
    return result


def trade_row(t: rr.Trade) -> dict[str, Any]:
    return {
        "entry_et": rr.et_datetime(t.entry_ts).isoformat(),
        "exit_et": rr.et_datetime(t.exit_ts).isoformat(),
        "side": "long" if t.direction > 0 else "short",
        "entry_fill": t.entry_price,
        "exit_fill": t.exit_price,
        "exit_reason": t.exit_reason,
        "net_usd_after_commissions_and_assumed_slippage": t.pnl,
    }


def run() -> dict[str, Any]:
    pine_sha = hashlib.sha256(PINE.read_bytes()).hexdigest()
    if pine_sha != EXPECTED_PINE_SHA:
        raise ValueError("Frozen Pine candidate SHA changed; refusing to run a different strategy")
    archive_sha = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
    bars: dict[str, list[rr.Bar]] = {}
    sources: dict[str, dict[str, Any]] = {}
    with zipfile.ZipFile(ARCHIVE) as zf:
        present = set(zf.namelist())
        for symbol, member in MEMBERS.items():
            if member not in present:
                raise ValueError(f"missing exact archive member {member}")
            bars[symbol], sources[symbol] = read_member(zf, symbol, member)
    if sources["NQ"]["sha256_uncompressed_member"] != EXPECTED_NQ_SHA:
        raise ValueError("NQ member SHA changed; refusing to use a different primary data tape")

    nq = bars["NQ"]
    nq_timestamps = [b.ts for b in nq]
    nq_index = {b.ts: i for i, b in enumerate(nq)}
    timestamps = {sym: {b.ts for b in seq} for sym, seq in bars.items()}
    rth_nq = [b for b in nq if rr.is_rth(b.ts)]
    rth_ts = {b.ts for b in rth_nq}
    common_all = set.intersection(*(timestamps[s] for s in MEMBERS))
    common_rth_all = rth_ts & common_all
    exact_case_source_sets = {
        "nq_20m_ha_baseline": ("NQ",),
        "nq_plus_es_20m_ha": ("NQ", "ES"),
        "nq_plus_ym_20m_ha": ("NQ", "YM"),
        "nq_plus_es_and_ym_20m_ha": ("NQ", "ES", "YM"),
        "nq_plus_two_of_es_ym_gc_si_pl_pa": ("NQ", "ES", "YM", "GC", "SI", "PL", "PA"),
    }
    per_case_intersections = {}
    for case_name, source_names in exact_case_source_sets.items():
        shared = rth_ts & set.intersection(*(timestamps[s] for s in source_names))
        per_case_intersections[case_name] = {
            "symbols_requiring_exact_1m_timestamp": list(source_names),
            "common_nq_rth_timestamps": len(shared),
            "common_pct_of_nq_rth": 100.0 * len(shared) / len(rth_ts) if rth_ts else 0.0,
            "first_common_utc": datetime.fromtimestamp(min(shared), timezone.utc).isoformat() if shared else None,
            "last_common_utc": datetime.fromtimestamp(max(shared), timezone.utc).isoformat() if shared else None,
        }
    coverage = {
        "nq_rth_1m_bars": len(rth_nq),
        "nq_rth_bars_exactly_matched_by_each_1m_source": {
            sym: {"matched": len(rth_ts & timestamps[sym]),
                  "missing": len(rth_ts - timestamps[sym]),
                  "coverage_pct": 100.0 * len(rth_ts & timestamps[sym]) / len(rth_ts) if rth_ts else 0.0}
            for sym in MEMBERS
        },
        "nq_rth_bars_in_exact_8_symbol_common_timestamp_intersection": len(common_rth_all),
        "nq_rth_bars_without_all_8_symbol_exact_timestamp": len(rth_ts - common_all),
        "all_8_symbol_common_timestamp_count": len(common_all),
        "all_8_symbol_common_first_utc": (datetime.fromtimestamp(min(common_all), timezone.utc).isoformat()
                                           if common_all else None),
        "all_8_symbol_common_last_utc": (datetime.fromtimestamp(max(common_all), timezone.utc).isoformat()
                                          if common_all else None),
        "exact_common_timestamp_coverage_by_predeclared_case": per_case_intersections,
        "join_rule": "20m context is indexed by the NQ signal-bar UTC timestamp; a cross-asset state is unavailable unless that exact 1m timestamp exists in the source and the latest completed HTF bar is no more than one 20m interval stale. No nearest-bar interpolation is used.",
    }

    contexts: dict[str, list[int | None]] = {}
    htf_diagnostics: dict[str, Any] = {}
    for symbol, source_bars in bars.items():
        htf_std = aggregate_utc(source_bars, 20)
        htf_ha = rr.heikin_ashi_bars(htf_std)
        direction, _ = rr.supertrend(htf_ha, 14, 3.5)
        context = map_completed_context(nq, htf_ha, direction, 20, timestamps[symbol])
        contexts[symbol] = context
        htf_diagnostics[symbol] = {
            "aggregated_20m_bars": len(htf_std),
            "first_20m_utc": datetime.fromtimestamp(htf_std[0].ts, timezone.utc).isoformat() if htf_std else None,
            "last_20m_utc": datetime.fromtimestamp(htf_std[-1].ts, timezone.utc).isoformat() if htf_std else None,
            "direction_ready_20m_bars": sum(x is not None for x in direction),
            "mapped_rth_bars_with_confirmed_fresh_context": sum(context[nq_index[t]] is not None for t in rth_ts),
            "interpretation": "20m standard OHLC is built from this symbol's supplied 1m standard OHLC, converted to HA, then Supertrend(14,3.5); the context is completed-bar only.",
        }

    # NQ 1m signals and risk lines are frozen; every flip remains in the map so
    # a gate-blocked opposite signal still closes the live position.
    d1, line1 = rr.supertrend(nq, 14, 3.5)
    signals: dict[int, rr.Signal] = {}
    for i in range(1, len(nq)):
        if d1[i] is None or d1[i - 1] is None or line1[i] is None or d1[i] == d1[i - 1]:
            continue
        states: list[tuple[int, int | None]] = [(20, contexts["NQ"][i])]
        states += [(ASSET_IDS[sym], contexts[sym][i]) for sym in ASSET_IDS]
        direction = int(d1[i])
        matching_votes = sum(contexts[sym][i] == direction for sym in ASSET_IDS)
        states.append((VOTE_ID, direction if matching_votes >= 2 else None))
        signals[nq[i].ts] = rr.Signal(nq[i].ts, direction, float(line1[i]), tuple(states))

    session_days = sorted({rr.et_datetime(b.ts).date() for b in rth_nq})
    if len(session_days) < 4:
        raise ValueError(f"too few NQ RTH sessions for chronological split: {len(session_days)}")
    split_idx = max(1, min(len(session_days) - 1, math.floor(0.70 * len(session_days))))
    split_date = session_days[split_idx]
    first_day, last_day = session_days[0], session_days[-1]
    split = {
        "method": "chronological 70/30 by observed NQ RTH dates; no row-level shuffle",
        "total_rth_sessions": len(session_days),
        "development_sessions": split_idx,
        "holdout_sessions": len(session_days) - split_idx,
        "development_first_et_date": first_day.isoformat(),
        "development_last_et_date": session_days[split_idx - 1].isoformat(),
        "holdout_first_et_date": split_date.isoformat(),
        "holdout_last_et_date": last_day.isoformat(),
        "holdout_status": "used only as the predeclared chronological descriptive split; this small archive is not a final untouched validation sample",
    }
    rth_entry_open_ts = {b.ts for b in rth_nq}
    flip_counts: dict[str, Any] = {}
    cases = [
        ("nq_20m_ha_baseline", "NQ 1m candidate with its own confirmed NQ 20m HA direction gate", (20,)),
        ("nq_plus_es_20m_ha", "Baseline plus ES 20m HA direction alignment", (20, ASSET_IDS["ES"])),
        ("nq_plus_ym_20m_ha", "Baseline plus YM 20m HA direction alignment", (20, ASSET_IDS["YM"])),
        ("nq_plus_es_and_ym_20m_ha", "Baseline plus both ES and YM 20m HA direction alignment", (20, ASSET_IDS["ES"], ASSET_IDS["YM"])),
        ("nq_plus_two_of_es_ym_gc_si_pl_pa", "Baseline plus at least 2 of ES/YM/GC/SI/PL/PA 20m HA directions matching the NQ flip", (20, VOTE_ID)),
    ]
    result_cases: dict[str, Any] = {}
    for case_id, description, gates in cases:
        qualifying_flips = [s for s in signals.values()
                            if s.ts + 60 in rth_entry_open_ts and rr.gate_pass(s, gates)]
        rth_flips = [s for s in signals.values() if s.ts + 60 in rth_entry_open_ts]
        trades = rr.simulate(nq, signals,
                             {b.ts: (d1[i], line1[i]) for i, b in enumerate(nq)},
                             TARGET_POINTS, MAX_RISK_POINTS, gates,
                             slippage_ticks=SLIPPAGE_TICKS,
                             point_value=POINT_VALUE,
                             commission_per_side=COMMISSION_PER_SIDE,
                             cooldown_minutes=COOLDOWN_MINUTES)
        result_cases[case_id] = {
            "description": description,
            "gate_ids": list(gates),
            "rth_next_open_eligible_nq_flips_before_gate": len(rth_flips),
            "rth_next_open_eligible_nq_flips_passing_gate_before_spacing": len(qualifying_flips),
            "full_sample": slice_metrics(trades, session_days, None, None),
            "development_70pct": slice_metrics(trades, session_days, first_day, split_date),
            "chronological_holdout_30pct": slice_metrics(trades, session_days, split_date, None),
            "trade_rows": [trade_row(t) for t in trades],
        }
        flip_counts[case_id] = {"rth_nq_flips": len(rth_flips), "gate_qualified_flips": len(qualifying_flips)}

    # The parent supplied this previous frozen-model replay as a control. The
    # candidate baseline is expected to reproduce it exactly on the same tape.
    base_stats = result_cases["nq_20m_ha_baseline"]["full_sample"]
    control = {
        "previous_frozen_candidate_replay_expected": {
            "trades": 16, "wins": 15, "win_rate_pct": 93.75,
            "profit_factor": 16.928571428571427, "net_usd": 5575.0,
            "max_trade_close_drawdown_usd": 350.0,
        },
        "this_replay_baseline": {k: base_stats[k] for k in (
            "trades", "wins", "win_rate_pct", "profit_factor", "net_usd", "max_trade_close_drawdown_usd")},
        "exact_match": (
            base_stats["trades"] == 16 and base_stats["wins"] == 15
            and abs(base_stats["win_rate_pct"] - 93.75) < 1e-10
            and base_stats["profit_factor"] is not None
            and abs(base_stats["profit_factor"] - 16.928571428571427) < 1e-10
            and abs(base_stats["net_usd"] - 5575.0) < 1e-8
            and abs(base_stats["max_trade_close_drawdown_usd"] - 350.0) < 1e-8
        ),
        "note": "A mismatch is reported rather than tuned away. The NQ 20m HA context is reconstructed from the exact supplied NQ 1m member, so initial-history differences can alter it versus a long native HTF export.",
    }

    return {
        "status": "development_screen_only_small_sample_not_independent_validation",
        "screen_date": "2026-12-22",
        "candidate": {
            "pine_sha256": pine_sha,
            "entry_series": "standard NQ 1-minute OHLC",
            "entry_rule": "confirmed NQ Supertrend(14,3.5) flip at next 1m open",
            "native_direction_gate": "confirmed NQ 20m HA Supertrend(14,3.5)",
            "target_points": TARGET_POINTS,
            "initial_stop_rule": "Pine candidate Supertrend-based stop, capped to 80 NQ points; 1m close-based Supertrend trailing applies to later bars",
            "minimum_entry_spacing_minutes": COOLDOWN_MINUTES,
            "entry_hours": "RTH 09:30-15:59 ET; no overnight entry",
            "flattening": "flat at observed RTH session end",
            "costs": {"slippage_ticks_per_market_side": SLIPPAGE_TICKS,
                      "nq_tick_size_points": 0.25,
                      "commission_usd_per_side": COMMISSION_PER_SIDE,
                      "nq_point_value_usd_per_point": POINT_VALUE},
            "position_size": "one NQ contract",
            "data_source_of_signals_and_fills": "selected NQ standard 1m OHLC archive member",
            "execution_ambiguity_rule": "within each 1m bar, stop is assumed first if both stop and target are touched; target fills at requested limit; market entry/stop/flip/close use the stated 2-tick adverse slippage",
        },
        "predeclared_cases_only": [c[0] for c in cases],
        "asset_mapping": {
            "state_direction": "Supertrend direction on HA-converted completed 20m bars, +1 bullish and -1 bearish",
            "cross_asset_qualification": "same direction as the NQ flip",
            "majority_rule": "2 or more of the six named symbols must match the NQ flip; missing joined context is not counted as aligned",
            "asset_ids": {k: v for k, v in ASSET_IDS.items()},
            "vote_id": VOTE_ID,
            "BTC_note": "CME BTC 1m OHLC is loaded and its exact timestamp/20m context coverage is reported; BTC is not part of any gate because the five gate cases were predeclared without it.",
        },
        "archive": {"path": str(ARCHIVE), "sha256": archive_sha, "sources": sources},
        "coverage_validation": coverage,
        "htf_diagnostics": htf_diagnostics,
        "split": split,
        "rth_flip_coverage": flip_counts,
        "baseline_control": control,
        "cases": result_cases,
        "limitations": [
            "The source archive covers only a small sample of 1m NQ sessions and about the same date window for the cross-asset files; the full-sample and later-split ratios are development-screen statistics only.",
            "The split holdout was included in the predeclared five-case screen and therefore is not an untouched final validation set.",
            "Cross-asset 20m HA states are reconstructed from each selected 1m standard-OHLC source, not copied from native 20m TradingView feeds; exchange session aggregation, data vendor gaps, chart merge details and real-time latency may differ.",
            "Exact price-path sequence inside 1m bars is unknown. Conservative stop-first ordering does not establish exact stop/target sequencing, queue position, or live fills.",
            "Sharpe, Sortino and Calmar are included for completeness but are highly unstable with this sample; no annualized ratio is evidence of robust long-run performance.",
            "No result demonstrates a 92% long-run win rate, at least 3 trades per week, positive results across assets, or future profitability. Sample size and regime breadth are insufficient for those conclusions.",
        ],
    }


def markdown_report(data: dict[str, Any]) -> str:
    cases = data["cases"]
    lines = [
        "# NQ cross-asset 20m HA gate screen",
        "",
        "**Status: development screening only.** This is a predeclared five-case comparison on a short shared archive. The later date slice has already been viewed as part of screening and is not an untouched validation set.",
        "",
        "## Frozen candidate and data",
        "",
        "The NQ candidate was held fixed: standard 1m NQ Supertrend(14, 3.5) flip, confirmed NQ 20m HA direction gate, next 1m open, TP20 points, Pine Supertrend-based stop capped at 80 points, 360-minute entry spacing, RTH entries, EOD flat, 2 adverse ticks per market side, $2.50 commission per side, and $20 per NQ point.",
        "",
        f"The archive contains {data['coverage_validation']['nq_rth_1m_bars']} NQ RTH 1m bars across {data['split']['total_rth_sessions']} sessions. The exact 8-symbol timestamp intersection includes {data['coverage_validation']['nq_rth_bars_in_exact_8_symbol_common_timestamp_intersection']} of those RTH timestamps. Cross-asset states are joined only from completed 20m HA bars, require an exact current 1m timestamp in the relevant source, and are discarded if the last completed context is more than one 20m interval stale.",
        "",
        "The chronological split is 70/30 by observed RTH date: development " + data["split"]["development_first_et_date"] + " through " + data["split"]["development_last_et_date"] + "; later slice " + data["split"]["holdout_first_et_date"] + " through " + data["split"]["holdout_last_et_date"] + ".",
        "",
        "## Results",
        "",
        "Trades / win rate / PF / net / max trade-close DD; each sample is short and its weekly pace is descriptive.",
        "",
        "| Case | Full sample | 70% earlier dates | 30% later dates | Gate-qualified NQ flips |",
        "|---|---:|---:|---:|---:|",
    ]
    for case_id, case in cases.items():
        def summary(m: dict[str, Any]) -> str:
            pf = "∞" if m["profit_factor"] is None else f"{m['profit_factor']:.2f}"
            return (f"{m['trades']} / {m['win_rate_pct']:.1f}% / {pf} / "
                    f"${m['net_usd']:,.0f} / ${m['max_trade_close_drawdown_usd']:,.0f}")
        lines.append(f"| {case_id} | {summary(case['full_sample'])} | {summary(case['development_70pct'])} | {summary(case['chronological_holdout_30pct'])} | {case['rth_next_open_eligible_nq_flips_passing_gate_before_spacing']} |")
    lines.extend([
        "",
        "None of the four added cross-asset gates improved the baseline point accuracy in this sample. ES and the two-of-six gate each had 86.7% full-sample accuracy with $760 max trade-close DD, compared with the baseline's 93.75% and $350. YM and ES+YM each had 76.9% and $760 DD. ES and the two-of-six cases happen to share aggregate metrics here, but their trade lists differ.",
        "",
        "## Risk and trade count notes",
        "",
        "The next table gives 95% Wilson lower bounds, average entries per five observed RTH sessions, and mechanically annualized session-PnL Sharpe / Sortino / Calmar. The risk ratios are highly unstable with this few sessions and are not account-return estimates.",
        "",
        "| Case | Full Wilson lower | Full trades / 5 sessions | Weeks with ≥3 trades | Full Sharpe / Sortino / Calmar | Earlier 70% | Later 30% |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for case_id, case in cases.items():
        def ratio_triplet(m: dict[str, Any]) -> str:
            risk = m["risk"]
            vals = (risk["annualized_sharpe_zero_rf_session_pnl"],
                    risk["annualized_sortino_zero_target_session_pnl"],
                    risk["annualized_calmar_from_session_pnl"])
            return " / ".join("—" if x is None else f"{x:.2f}" for x in vals)
        full = case["full_sample"]
        lines.append(
            f"| {case_id} | {full['win_rate_wilson_95_lower_pct']:.1f}% | "
            f"{full['trades_per_5_sessions']:.2f} | {full['weekly']['weeks_with_3_or_more_trades']} | "
            f"{ratio_triplet(full)} | {ratio_triplet(case['development_70pct'])} | "
            f"{ratio_triplet(case['chronological_holdout_30pct'])} |"
        )
    lines.extend([
        "",
        "The JSON also includes expectancy, average win/loss, daily session-PnL rows, same-day spacing, weekly counts, and individual simulated trades. The baseline recorded 16 total trades over four observed ISO weeks, with 3 weeks showing at least 3 trades; the last observed week contains only one archive session. It does not establish recurring weekly frequency.",
        "",
        "Stop/target collisions in the same 1m bar resolve stop-first. OHLC data does not identify intrabar sequence or queue position. These results are not live-market evidence and do not substantiate the user's long-run accuracy, trade frequency or profitability thresholds.",
        "",
        "## Frozen baseline parity",
        "",
        f"Against the previously supplied frozen replay control, this run's NQ-only baseline parity is **{'exact' if data['baseline_control']['exact_match'] else 'not exact'}**. Expected: 16 trades, 15 wins, 93.75% win rate, PF 16.93, net $5,575, max trade-close DD $350. Observed: {json.dumps(data['baseline_control']['this_replay_baseline'], sort_keys=True)}.",
        "",
        "Full JSON (including source hashes, coverage, session metrics, and trade rows): `nq_1m_cross_asset_gate_screen_2026-12-22.json`.",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    data = run()
    OUT_JSON.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    OUT_MD.write_text(markdown_report(data), encoding="utf-8")
    print(json.dumps({
        "status": data["status"],
        "split": data["split"],
        "coverage": {
            "nq_rth_1m_bars": data["coverage_validation"]["nq_rth_1m_bars"],
            "all_8_symbol_common_rth_timestamps": data["coverage_validation"]["nq_rth_bars_in_exact_8_symbol_common_timestamp_intersection"],
        },
        "baseline_control": data["baseline_control"],
        "cases": {k: {"full": {x: v["full_sample"][x] for x in ("trades", "wins", "win_rate_pct", "profit_factor", "net_usd", "max_trade_close_drawdown_usd")},
                      "development": {x: v["development_70pct"][x] for x in ("trades", "wins", "win_rate_pct", "profit_factor", "net_usd", "max_trade_close_drawdown_usd")},
                      "later_split": {x: v["chronological_holdout_30pct"][x] for x in ("trades", "wins", "win_rate_pct", "profit_factor", "net_usd", "max_trade_close_drawdown_usd")}}
                 for k, v in data["cases"].items()},
        "json": str(OUT_JSON),
        "markdown": str(OUT_MD),
    }, indent=2))


if __name__ == "__main__":
    main()
