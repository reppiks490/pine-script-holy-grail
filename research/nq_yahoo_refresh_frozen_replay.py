"""Replay the frozen Free-plan 1m candidate on the refreshed Yahoo tape.

No input fitting is performed. The same saved candidate defaults and cost
model are replayed on the preceding snapshot for a direct snapshot comparison.
This is a short-sample Python OHLC study, not TradingView parity.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import nq_1m_supertrend_ride_research as rr

ROOT = Path("/workspace")
CURRENT = ROOT / "nq_yahoo_NQF_1m_2026-12-22_refresh.csv"
PREVIOUS = ROOT / "nq_yahoo_NQF_1m_2026-12-14_to_latest.csv"
PINE = ROOT / "icarus_free_1m_supertrend_candidate.pine"
OUTPUT = ROOT / "nq_yahoo_refresh_frozen_replay_2026-12-22.json"

# Frozen defaults from the saved Pine candidate.
LENGTH = 14
FACTOR = 3.5
GATE_MINUTES = 20
TARGET_POINTS = 20.0
RISK_CAP_POINTS = 80.0
COOLDOWN_MINUTES = 360
POINT_VALUE = 20.0
COMMISSION_PER_SIDE = 2.50
SLIPPAGE_TICKS_PER_SIDE = 2


def aggregate_utc(raw: list[rr.Bar], minutes: int) -> list[rr.Bar]:
    span = minutes * 60
    groups: dict[int, list[rr.Bar]] = defaultdict(list)
    for bar in raw:
        groups[(bar.ts // span) * span].append(bar)
    return [rr.Bar(ts, group[0].o, max(b.h for b in group),
                   min(b.l for b in group), group[-1].c)
            for ts, group in sorted(groups.items())]


def build_signals(raw: list[rr.Bar]) -> tuple[
        dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], dict[str, Any]]:
    d1, line1 = rr.supertrend(raw, LENGTH, FACTOR)
    ha = rr.heikin_ashi_bars(aggregate_utc(raw, GATE_MINUTES))
    d20, _ = rr.supertrend(ha, LENGTH, FACTOR)
    ends = [b.ts + GATE_MINUTES * 60 for b in ha]
    htf_at_open: list[int | None] = []
    for bar in raw:
        idx = bisect.bisect_right(ends, bar.ts) - 1
        htf_at_open.append(d20[idx] if idx >= 0 else None)

    signals: dict[int, rr.Signal] = {}
    context = {b.ts: (d1[i], line1[i]) for i, b in enumerate(raw)}
    for i in range(1, len(raw)):
        if d1[i] is None or d1[i - 1] is None or line1[i] is None or d1[i] == d1[i - 1]:
            continue
        b = raw[i]
        signals[b.ts] = rr.Signal(b.ts, int(d1[i]), float(line1[i]),
                                  ((GATE_MINUTES, htf_at_open[i]),))
    return signals, context, {
        "1m_supertrend_ready_bars": sum(x is not None for x in d1),
        "20m_ha_bars": len(ha),
        "20m_ha_supertrend_ready_bars": sum(x is not None for x in d20),
        "20m_ha_confirmed_at_1m_open": sum(x is not None for x in htf_at_open),
        "1m_flip_count": len(signals),
        "mapping": "last completed UTC-epoch-aligned 20m HA bar whose close is at or before the 1m signal bar open",
    }


def compact_trades(trades: list[rr.Trade]) -> list[dict[str, Any]]:
    return [{
        "side": "long" if t.direction > 0 else "short",
        "entry_et": rr.et_datetime(t.entry_ts).isoformat(),
        "exit_et": rr.et_datetime(t.exit_ts).isoformat(),
        "entry_price": t.entry_price,
        "exit_price": t.exit_price,
        "exit_reason": t.exit_reason,
        "net_usd": t.pnl,
        "win": t.pnl > 0,
    } for t in trades]


def summarize_weekly(trades: list[rr.Trade], days: list[date]) -> dict[str, Any]:
    grouped: dict[str, list[rr.Trade]] = defaultdict(list)
    sessions: dict[str, set[date]] = defaultdict(set)
    for d in days:
        iso = d.isocalendar()
        key = f"{iso.year}-W{iso.week:02d}"
        sessions[key].add(d)
    for trade in trades:
        d = rr.et_datetime(trade.entry_ts).date()
        iso = d.isocalendar()
        grouped[f"{iso.year}-W{iso.week:02d}"].append(trade)
    out = {}
    for key in sorted(sessions):
        week_trades = grouped.get(key, [])
        out[key] = {
            "observed_sessions": len(sessions[key]),
            "trades": len(week_trades),
            "wins": sum(t.pnl > 0 for t in week_trades),
            "win_rate_pct": 100 * sum(t.pnl > 0 for t in week_trades) / len(week_trades) if week_trades else 0,
            "net_usd": sum(t.pnl for t in week_trades),
        }
    return out


def run_one(path: Path) -> dict[str, Any]:
    raw, source = rr.load_bars(path)
    signals, context, diag = build_signals(raw)
    _, days = rr.rth_calendar(raw)
    trades = rr.simulate(
        raw, signals, context, TARGET_POINTS, RISK_CAP_POINTS, (GATE_MINUTES,),
        slippage_ticks=SLIPPAGE_TICKS_PER_SIDE, point_value=POINT_VALUE,
        commission_per_side=COMMISSION_PER_SIDE, cooldown_minutes=COOLDOWN_MINUTES,
    )
    source["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    source["path"] = str(path)
    source["archive_member"] = "Yahoo Finance chart API; NQ=F 1m snapshot"
    source["rth_session_dates_et"] = [d.isoformat() for d in days]
    source["rth_bars_by_date_et"] = {
        d.isoformat(): sum(rr.et_datetime(b.ts).date() == d and rr.is_rth(b.ts) for b in raw)
        for d in days
    }
    return {
        "source": source,
        "diagnostics": diag,
        "metrics": rr.metrics(trades, None, None, days),
        "weekly": summarize_weekly(trades, days),
        "trades": compact_trades(trades),
    }


def overlap_audit() -> dict[str, Any]:
    def read_map(path: Path) -> dict[int, tuple[float, float, float, float]]:
        with path.open(newline="", encoding="utf-8-sig") as f:
            return {int(r["time"]): tuple(float(r[k]) for k in ("open", "high", "low", "close"))
                    for r in csv.DictReader(f)}
    old, new = read_map(PREVIOUS), read_map(CURRENT)
    overlap = set(old) & set(new)
    changed = sorted(ts for ts in overlap if old[ts] != new[ts])
    return {
        "previous_snapshot_rows": len(old),
        "refreshed_snapshot_rows": len(new),
        "overlapping_timestamps": len(overlap),
        "previous_only_timestamps": len(set(old) - set(new)),
        "refreshed_only_timestamps": len(set(new) - set(old)),
        "overlap_ohlc_changed_timestamps": len(changed),
        "first_changed_utc": rr.datetime.fromtimestamp(changed[0], rr.timezone.utc).isoformat() if changed else None,
        "last_changed_utc": rr.datetime.fromtimestamp(changed[-1], rr.timezone.utc).isoformat() if changed else None,
    }


def main() -> None:
    current = run_one(CURRENT)
    previous = run_one(PREVIOUS)
    result = {
        "status": "frozen_candidate_recent_source_replay; descriptive short sample only",
        "candidate": {
            "pine_path": str(PINE),
            "pine_sha256": hashlib.sha256(PINE.read_bytes()).hexdigest(),
            "profile": "1m standard OHLC Supertrend(14,3.5) flips; confirmed 20m HA Supertrend(14,3.5) gate; TP20; max initial risk80; 360m cooldown; RTH entries; flatten last observed RTH bar",
        },
        "execution_model": {
            "entry": "next 1m open after confirmed 1m flip, 2 adverse ticks",
            "commission_usd_per_side": COMMISSION_PER_SIDE,
            "point_value_usd_per_point": POINT_VALUE,
            "take_profit": "resting limit at target; no exit slippage",
            "stop_and_market_exit_slippage_ticks": SLIPPAGE_TICKS_PER_SIDE,
            "same_1m_bar_stop_target_ambiguity": "stop first",
            "spacing": f"{COOLDOWN_MINUTES} minutes between entries",
            "higher_timeframe_mapping": "causal completed 20m Heikin Ashi Supertrend; UTC epoch-aligned reconstruction from 1m standard OHLC",
        },
        "overlap_audit": overlap_audit(),
        "snapshot_replay_comparison": {
            "all_trade_details_identical": current["trades"] == previous["trades"],
            "all_metrics_identical": current["metrics"] == previous["metrics"],
            "rth_dates_identical": current["source"]["rth_session_dates_et"] == previous["source"]["rth_session_dates_et"],
            "interpretation": "The refresh adds only 57 later bars, with no OHLC changes in the 8,298-row overlap; they are premarket bars after the last completed RTH session.",
        },
        "refreshed_snapshot": current,
        "prior_snapshot_replay": previous,
        "limitations": [
            "Only six completed RTH sessions are covered; Dec 22 contributes overnight bars only and no completed RTH session.",
            "Yahoo NQ=F contract and continuous-roll construction are unverified.",
            "The candidate was frozen before this feed, but this small recent period is not a long-run validation set.",
            "The Python OHLC simulator is not TradingView broker-emulator parity; exact first-entry stop tick logic may differ and 1m OHLC cannot resolve intrabar order.",
            "20m HA context is rebuilt from this source with limited pre-window history; exchange-session aggregation behavior may differ from TradingView's security feed.",
            "No settings were selected or adjusted from the refreshed results.",
        ],
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT),
        "overlap_audit": result["overlap_audit"],
        "current_metrics": current["metrics"],
        "previous_metrics": previous["metrics"],
        "current_weekly": current["weekly"],
    }, indent=2))


if __name__ == "__main__":
    main()
