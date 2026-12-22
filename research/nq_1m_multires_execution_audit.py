"""Resolve the frozen NQ 1m candidate exits with available lower-timeframe bars.

This is an execution audit, not a parameter search. It preserves the pinned
ATR14/factor3.5, confirmed 20m HA gate, TP20, risk-cap80, 360m spacing and costs.
Run from /workspace with `python -B nq_1m_multires_execution_audit.py`.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path("/workspace")
sys.path.insert(0, str(ROOT))

import icarus_1m_st_mtf_grid as grid  # noqa: E402
import nq_1m_100tick_exit_audit as tick100  # noqa: E402
import nq_1m_supertrend_ride_research as rr  # noqa: E402

PINE = ROOT / "icarus_free_1m_supertrend_candidate.pine"
RAW = grid.RAW_PATH
HA20 = grid.HA20_PATH
ST60 = grid.ST60_PATH
SUBBAR_PATHS = {
    "30s": (ROOT / "user_nq_tick_exports/NQ_30s.csv", 30),
    "10s": (ROOT / "user_nq_tick_exports/NQ_10s.csv", 10),
    "1s": (ROOT / "user_nq_tick_exports/NQ_1s.csv", 1),
}
TICK1000 = ROOT / "user_nq_tick_exports/NQ_1000tick.csv"
TICK1 = ROOT / "user_nq_tick_exports/NQ_1tick.csv"
OUT_JSON = ROOT / "nq_1m_multires_execution_audit_2026-12-22.json"
OUT_MD = ROOT / "nq_1m_multires_execution_audit_2026-12-22.md"
EXPECTED_PINE_SHA = "af2565c40ef9c6ecd76059ab2c93dc8751619b6e1d15269b0a0cfe650c36f18f"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_src(path: Path) -> dict:
    return {"path": str(path.relative_to(ROOT)), "sha256": sha(path),
            "bytes": path.stat().st_size}


def src(path: Path) -> dict:
    bars, _ = rr.load_bars(path)
    return {
        "path": str(path.relative_to(ROOT)), "sha256": sha(path),
        "rows": len(bars),
        "first_utc": rr.et_datetime(bars[0].ts).astimezone(rr.timezone.utc).isoformat(),
        "last_utc": rr.et_datetime(bars[-1].ts).astimezone(rr.timezone.utc).isoformat(),
    }


def close_only_source(path: Path) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    first = int(float(rows[0]["time"]))
    last = int(float(rows[-1]["time"]))
    return {
        "path": str(path.relative_to(ROOT)), "sha256": sha(path),
        "rows": len(rows), "first_utc": datetime.fromtimestamp(
            first, timezone.utc).isoformat(),
        "last_utc": datetime.fromtimestamp(last, timezone.utc).isoformat(),
        "columns": ["time", "close"],
    }


def trade_row(t: rr.Trade) -> dict:
    return {
        "entry_et": rr.et_datetime(t.entry_ts).isoformat(),
        "exit_et": rr.et_datetime(t.exit_ts).isoformat(),
        "side": "long" if t.direction > 0 else "short",
        "entry_fill": t.entry_price, "exit_fill": t.exit_price,
        "exit_reason": t.exit_reason, "net_usd": t.pnl,
    }


def outcome_same(a: rr.Trade, b: rr.Trade) -> bool:
    return (a.direction, a.entry_ts, a.entry_price, a.exit_reason,
            a.exit_price, a.pnl) == (b.direction, b.entry_ts, b.entry_price,
                                     b.exit_reason, b.exit_price, b.pnl)


def time_bar_replay(raw, signals, context, base_trades, path: Path,
                    seconds: int) -> dict:
    children, info = rr.load_bars(path)
    by_minute: dict[int, list[rr.Bar]] = defaultdict(list)
    for child in children:
        by_minute[child.ts // 60 * 60].append(child)
    rth, days = rr.rth_calendar(raw)
    by_day: dict = defaultdict(list)
    for bar in rth:
        by_day[rr.et_datetime(bar.ts).date()].append(bar)

    daily = {}
    accepted = []
    for day, parent_bars in sorted(by_day.items()):
        covered = exact = expected = 0
        counts = []
        for parent in parent_bars:
            sub = by_minute.get(parent.ts, [])
            counts.append(len(sub))
            covered += bool(sub)
            if sub and (sub[0].o, max(x.h for x in sub), min(x.l for x in sub),
                        sub[-1].c) == (parent.o, parent.h, parent.l, parent.c):
                exact += 1
            if len(sub) == 60 // seconds:
                expected += 1
        valid = (covered == len(parent_bars) and exact == len(parent_bars)
                 and (seconds == 1 or expected == len(parent_bars)))
        daily[day.isoformat()] = {
            "rth_minutes": len(parent_bars), "minutes_covered": covered,
            "minute_ohlc_exact": exact,
            "expected_child_count_minutes": None if seconds == 1 else expected,
            "min_children_per_minute": min(counts, default=0),
            "max_children_per_minute": max(counts, default=0), "accepted": valid,
        }
        if valid:
            accepted.append(day)

    safe = {b.ts: by_minute.get(b.ts, [])
            for day in accepted for b in by_day[day]}
    lower_trades, _ = tick100.replay(raw, signals, context, safe)
    accepted_set = set(accepted)
    before = {t.entry_ts: t for t in base_trades
              if rr.et_datetime(t.entry_ts).date() in accepted_set}
    after = {t.entry_ts: t for t in lower_trades
             if rr.et_datetime(t.entry_ts).date() in accepted_set}
    rows = []
    for entry_ts in sorted(before):
        a, b = before[entry_ts], after.get(entry_ts)
        rows.append({
            "one_minute": trade_row(a),
            "lower_timeframe": trade_row(b) if b else None,
            "same_trade_outcome_and_fill": bool(b and outcome_same(a, b)),
            "exit_timestamp_shift_seconds": (b.exit_ts - a.exit_ts) if b else None,
        })
    relevant = list(after.values())
    return {
        "source": {"path": str(path.relative_to(ROOT)), "sha256": sha(path),
                   "rows": info["rows"], "first_utc": info["first_utc"],
                   "last_utc": info["last_utc"]},
        "bar_seconds": seconds,
        "accepted_rth_dates_et": [d.isoformat() for d in accepted],
        "daily_coverage": daily,
        "replay_metrics": rr.metrics(relevant, None, None, accepted),
        "same_trade_outcomes": sum(x["same_trade_outcome_and_fill"] for x in rows),
        "compared_trades": len(rows), "changed_exit_timestamps": sum(
            bool(x["exit_timestamp_shift_seconds"]) for x in rows),
        "trade_comparisons": rows,
    }


def fractional_tick_bars(path: Path):
    """Preserve source nanoseconds; int(float(ts)) can collapse volume bars."""
    out = []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            ns_decimal = Decimal(row["time"]) * Decimal(1_000_000_000)
            ns = int(ns_decimal)
            if ns_decimal != ns or (out and ns <= out[-1][0]):
                raise ValueError(f"non-monotone or non-nanosecond time in {path.name}")
            values = {key: float(row[key]) for key in ("open", "high", "low", "close")}
            if not values["low"] <= min(values["open"], values["close"]) <= max(
                    values["open"], values["close"]) <= values["high"]:
                raise ValueError(f"bad OHLC in {path.name}")
            out.append((ns, values))
    return out


def thousand_tick_exit_check(raw: list[rr.Bar], trades: list[rr.Trade]) -> dict:
    rows = fractional_tick_bars(TICK1000)
    groups: dict[int, list[tuple[int, dict]]] = defaultdict(list)
    for ns, bar in rows:
        minute = ns // 60_000_000_000 * 60
        groups[minute].append((ns, bar))
    parent = {b.ts: b for b in raw}
    safe: dict[int, list[dict]] = {}
    out_of_parent = 0
    for minute, group in groups.items():
        # Treat bar timestamps as starts and discard the last in-minute bar,
        # whose ending timestamp may belong to the following minute.
        enclosed = [entry[1] for entry in group[:-1]]
        safe[minute] = enclosed
        p = parent.get(minute)
        if p is not None:
            out_of_parent += sum(x["high"] > p.h or x["low"] < p.l for x in enclosed)

    rows_out = []
    for t in trades:
        if t.exit_reason not in ("target", "stop"):
            continue
        minute = t.exit_ts // 60 * 60
        bars = safe.get(minute, [])
        level = t.exit_price if t.exit_reason == "target" else t.exit_price + t.direction * 0.5
        hit = any((x["high"] >= level if t.direction > 0 else x["low"] <= level)
                  for x in bars)
        through = any((x["high"] > level if t.direction > 0 else x["low"] < level)
                      for x in bars)
        rows_out.append({
            "trade": trade_row(t), "safe_1000tick_bars_in_exit_minute": len(bars),
            "exit_level": level, "exit_level_touched_in_safe_bar": hit,
            "strictly_traded_through_level": through,
            "resolution": ("target/stop touch corroborated in contained volume bar"
                           if hit else "unresolved by contained volume bars; retain 1m result"),
        })
    return {
        "source": src(TICK1000),
        "timestamps_preserved_at_nanoseconds": True,
        "safe_bar_rule": "For each minute, include every volume bar except the final bar that starts in that minute; the next volume-bar start must remain in the same minute.",
        "safe_bar_outside_parent_1m_range": out_of_parent,
        "bracket_trades": len(rows_out),
        "safe_bar_exit_touches": sum(x["exit_level_touched_in_safe_bar"] for x in rows_out),
        "target_trades_with_safe_touch": sum(x["exit_level_touched_in_safe_bar"]
                                                for x in rows_out
                                                if x["trade"]["exit_reason"] == "target"),
        "unresolved_target_trades": sum(not x["exit_level_touched_in_safe_bar"]
                                         for x in rows_out
                                         if x["trade"]["exit_reason"] == "target"),
        "unresolved_stops": sum(not x["exit_level_touched_in_safe_bar"]
                                 for x in rows_out if x["trade"]["exit_reason"] == "stop"),
        "trade_rows": rows_out,
    }


def run() -> dict:
    if sha(PINE) != EXPECTED_PINE_SHA:
        raise ValueError("Pine source hash changed; audit no longer matches frozen candidate")
    raw, _ = rr.load_bars(RAW)
    ha20, _ = rr.load_bars(HA20)
    st60, _ = rr.load_bars(ST60)
    signals, context = grid.build_signals(raw, ha20, st60, 14, 3.5)
    base, _ = tick100.replay(raw, signals, context, {})
    rth, dates = rr.rth_calendar(raw)
    source_manifest = [file_src(PINE)] + [src(p) for p in (RAW, HA20, ST60)]
    time_results = [time_bar_replay(raw, signals, context, base, path, seconds)
                    for path, seconds in SUBBAR_PATHS.values()]
    tick100_result = tick100.report()
    # Reuse the independent 100-tick report's audited common-window scope.
    tick100_result = {
        "common_window_rth_dates": tick100_result["coverage"]["rth_dates"],
        "common_window_full_390m_dates": tick100_result["coverage"]["full_390_minute_dates"],
        "common_minutes": tick100_result["coverage"]["rth_totals"]["minutes"],
        "contained_100tick_bars": tick100_result["coverage"]["rth_totals"]["contained"],
        "active_exit_minutes": tick100_result["audit"]["active_minutes"],
        "active_exit_minutes_with_contained_bars": tick100_result["audit"]["active_minutes_with_contained"],
        "active_exit_minutes_exact_high_low": tick100_result["audit"]["active_minutes_exact_high_low"],
        "dual_touch_minutes": tick100_result["audit"]["dual_touch_minutes"],
        "contained_target_trades": tick100_result["audit"]["contained_target"],
        "contained_stop_trades": tick100_result["audit"]["contained_stop"],
        "fallback_stop_trades": tick100_result["audit"]["fallback_stop"],
        "fallback_target_trades": tick100_result["audit"]["fallback_target"],
        "baseline_metrics_in_common_window": tick100_result["baseline_1m"],
        "partial_100tick_metrics": tick100_result["partial_100tick_with_1m_fallback"],
        "changed_trade_outcomes": tick100_result["changed_trades_at_minute_precision"],
        "limitations": tick100_result["limitations"],
    }
    tick1000_result = thousand_tick_exit_check(raw, base)
    tick1 = close_only_source(TICK1)
    return {
        "status": "frozen_candidate_multires_exit_audit",
        "candidate": {
            "pine_sha256": EXPECTED_PINE_SHA, "entry_chart": "standard NQ 1m",
            "entry": "confirmed 1m Supertrend flip; next 1m open",
            "signal": "ATR14/factor3.5; confirmed 20m Heikin Ashi Supertrend gate",
            "target_points": 20, "initial_risk_cap_points": 80,
            "cooldown_minutes": 360, "assumed_slippage_ticks": 2,
            "commission_per_side_usd": 2.50, "point_value_usd_per_point": 20,
        },
        "sources": source_manifest + [src(path) for path, _ in SUBBAR_PATHS.values()]
                    + [src(TICK1000), tick1],
        "base_replay": {
            "rth_sessions": len(dates), "trade_count": len(base),
            "wins": sum(t.exit_reason == "target" for t in base),
            "losses": sum(t.exit_reason != "target" for t in base),
            "metrics": rr.metrics(base, None, None, dates),
            "trade_rows": [trade_row(t) for t in base],
        },
        "time_based_subbar_replays": time_results,
        "100tick_audit": tick100_result,
        "1000tick_exit_check": tick1000_result,
        "one_tick_scope": {
            "source": tick1,
            "interpretation": "672 close-only records from 2026-09-22 05:48:54 through 05:54:06 UTC; outside the RTH trades scored here and not a full tick tape.",
        },
        "limitations": [
            "All samples are from the same September development tape used to screen/select the candidate; none is an independent performance holdout.",
            "Time-based OHLC subbars establish which interval touched a level, not transaction-by-transaction fills, queue position, or top/bottom tick fills.",
            "Tick-count bars are OHLC aggregates; 1000-tick bars are sparse inside one-minute exits. Unresolved exits retain the conservative 1m outcome.",
            "No TradingView broker-emulator or live fill parity is established by these files.",
        ],
    }


def markdown(d: dict) -> str:
    lines = [
        "# Frozen NQ 1m candidate: multi-resolution exit audit",
        "",
        "This replays the saved ATR14/factor3.5 1m candidate with the confirmed 20m HA gate, TP20, risk cap80, 360-minute spacing, 2 ticks adverse market slippage and $2.50 per side. It does not tune settings.",
        "",
        f"Across {d['base_replay']['rth_sessions']} RTH dates, the 1m model produced {d['base_replay']['trade_count']} trades: {d['base_replay']['wins']} targets and {d['base_replay']['losses']} stop exits. This is the same screened development sample.",
        "",
        "## Exact time-based OHLC overlap",
        "",
        "A date is counted only if every regular-session minute is covered and re-aggregates to the archived 1m OHLC; 10s/30s also require exactly six/two children per minute.",
        "",
        "| Resolution | Fully verified RTH dates | Candidate trades | Outcome/fill matches | Exit time changed | Wins |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for result in d["time_based_subbar_replays"]:
        wins = result["replay_metrics"]["wins"]
        lines.append(f"| {result['bar_seconds']}s | {len(result['accepted_rth_dates_et'])} | {result['compared_trades']} | {result['same_trade_outcomes']}/{result['compared_trades']} | {result['changed_exit_timestamps']} | {wins} |")
    lines += [
        "",
        "The 30s run covers Sep 10–21 (eight complete RTH dates); the 10s run covers Sep 17, 18 and 21; the 1s run covers Sep 21 only. Lower-timeframe sequencing preserved each candidate trade's side, exit reason, fill price and PnL. It moved some recorded exit timestamps to the actual subbar time. This verifies level-touch order for these slices, not fills at the best tick.",
        "",
        "## Tick-count bars",
        "",
        f"The prior 100-tick audit covers {d['100tick_audit']['common_window_rth_dates']} RTH dates and {d['100tick_audit']['active_exit_minutes']} bracket-exit minutes. Fully contained 100-tick bars confirm {d['100tick_audit']['contained_target_trades']} target exits; the remaining stop is unresolved by a contained 100-tick bar and retains its 1m stop. The common-window result is {d['100tick_audit']['partial_100tick_metrics']['wins']}/{d['100tick_audit']['partial_100tick_metrics']['trades']} wins, PF {d['100tick_audit']['partial_100tick_metrics']['profit_factor']:.3f}, net ${d['100tick_audit']['partial_100tick_metrics']['net_usd']:,.0f}.",
        "",
        f"For the 1000-tick export, safe bars inside the exit minute corroborate {d['1000tick_exit_check']['target_trades_with_safe_touch']}/{sum(x['trade']['exit_reason']=='target' for x in d['1000tick_exit_check']['trade_rows'])} target touches. Other target exits and the stop have no contained bar that resolves the level, so the 1m outcome remains. The 1000-tick bars are sparse at one-minute resolution.",
        "",
        "The separate 1-tick file has 672 close-only records over roughly five minutes on Sep 22 UTC, outside the RTH trade windows. It cannot verify RTH top/bottom fills.",
        "",
        "## Interpretation",
        "",
        "The higher-resolution OHLC exports corroborate target-level touches on their covered windows and resolve some within-minute exit timestamps. They do not provide a long independent sample, transaction-level fills, queue priority, live profitability, or TradingView broker-emulator parity. No performance claim should be generalized from these same-period slices.",
        "",
        "Reproduce with `python -B nq_1m_multires_execution_audit.py`. The JSON contains all per-date OHLC coverage checks, per-trade exit comparisons, source SHA-256 hashes, and explicit unresolved cases.",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    result = run()
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n")
    OUT_MD.write_text(markdown(result))
    print(json.dumps({
        "status": result["status"],
        "base_trades": result["base_replay"]["trade_count"],
        "time_slices": [{"resolution": f"{x['bar_seconds']}s", "dates": x["accepted_rth_dates_et"],
                         "trades": x["compared_trades"], "same_outcome": x["same_trade_outcomes"]}
                        for x in result["time_based_subbar_replays"]],
        "100tick": result["100tick_audit"]["partial_100tick_metrics"],
        "1000tick_target_touches": result["1000tick_exit_check"]["target_trades_with_safe_touch"],
        "json": str(OUT_JSON), "markdown": str(OUT_MD),
    }, indent=2))
