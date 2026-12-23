"""Predeclared ORB + confirmed HTF HA Supertrend replay.

One-shot evaluation of a public GitHub ORB rule on available NQ 1m bars.
The strategy is deliberately not parameter-optimized. See handoff.md for the
mechanism, event timing, dataset limitations, and split interpretation.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, "/workspace")
import nq_1m_supertrend_ride_research as nr  # noqa: E402

ROOT = Path(__file__).resolve().parent
TAPES = {
    "user_nq1_dev": Path("/workspace/user_nq_chart_exports/NQ1!_1_3.csv"),
    "yahoo_nqf_forward_check": Path("/workspace/nq_yahoo_NQF_1m_2026-12-14_to_latest.csv"),
}
ET = nr.ET
TICK = 0.25
SLIPPAGE_TICKS_PER_SIDE = 2
SLIP = SLIPPAGE_TICKS_PER_SIDE * TICK
COMMISSION_PER_SIDE = 2.50
POINT_VALUE = 20.0
TP_POINTS = 13.0
OR_START = 9 * 60 + 30
OR_END = 9 * 60 + 45
LAST_SIGNAL_MINUTE = 12 * 60
CONTEXT_SCOPE = "overnight_to_0830_plus_rth"
GATE_MODES = ("none", "ha_st20", "ha_st10_and_20")


def minute(ts: int) -> int:
    d = datetime.fromtimestamp(ts, timezone.utc).astimezone(ET)
    return d.hour * 60 + d.minute


def date_key(ts: int) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(ET).date().isoformat()


def latest(ends: list[int], dirs: list[int | None], asof: int) -> int | None:
    i = bisect.bisect_right(ends, asof) - 1
    return dirs[i] if i >= 0 else None


def pythash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rth_bars_by_date(raw: list[nr.Bar]) -> dict[str, list[nr.Bar]]:
    out: dict[str, list[nr.Bar]] = defaultdict(list)
    for b in raw:
        if nr.is_rth(b.ts):
            out[date_key(b.ts)].append(b)
    return dict(out)


def gate_maps(raw: list[nr.Bar]) -> dict[int, tuple[list[int], list[int | None]]]:
    context = [b for b in raw if nr.context_included(b, CONTEXT_SCOPE)]
    out = {}
    for tf in (10, 20):
        standard, ends = nr.aggregate_minutes(context, tf, CONTEXT_SCOPE)
        ha = nr.heikin_ashi_bars(standard)
        dirs, _ = nr.supertrend(ha, 14, 3.5)
        out[tf] = (ends, dirs)
    return out


def breakout_signals(raw: list[nr.Bar], gate_mode: str, range_minutes: int):
    maps = gate_maps(raw)
    days = rth_bars_by_date(raw)
    range_end = OR_START + range_minutes
    signals: list[dict] = []
    diagnostics = {"rth_days": len(days), "valid_or_days": 0, "missing_or_days": [],
                   "first_breaks": 0, "gate_rejections": 0, "missing_htf_gate": 0}
    for day, bars in sorted(days.items()):
        opening = [b for b in bars if OR_START <= minute(b.ts) < range_end]
        opening.sort(key=lambda b: b.ts)
        expected = list(range(OR_START, range_end))
        got = [minute(b.ts) for b in opening]
        if len(opening) != range_minutes or got != expected:
            diagnostics["missing_or_days"].append(day)
            continue
        diagnostics["valid_or_days"] += 1
        hi, lo = max(b.h for b in opening), min(b.l for b in opening)
        for b in bars:
            m = minute(b.ts)
            if m < range_end or m >= LAST_SIGNAL_MINUTE:
                continue
            direction = 1 if b.c > hi else -1 if b.c < lo else 0
            if not direction:
                continue
            diagnostics["first_breaks"] += 1
            states = {tf: latest(ends, dirs, b.ts) for tf, (ends, dirs) in maps.items()}
            if gate_mode == "ha_st20":
                needed = (20,)
            elif gate_mode == "ha_st10_and_20":
                needed = (10, 20)
            else:
                needed = ()
            if needed and any(states[tf] is None for tf in needed):
                diagnostics["missing_htf_gate"] += 1
                break
            if needed and any(states[tf] != direction for tf in needed):
                diagnostics["gate_rejections"] += 1
                break  # source's first-break-only policy: a rejected first break ends the day
            entry_bar = next((x for x in bars if x.ts == b.ts + 60), None)
            if entry_bar is None:
                break
            signals.append({"day": day, "signal_ts": b.ts, "direction": direction,
                            "or_high": hi, "or_low": lo, "range_width": hi - lo,
                            "signal_close": b.c, "entry_bar_ts": entry_bar.ts,
                            "ha10_st": states[10], "ha20_st": states[20]})
            break
    return signals, diagnostics


def simulate(raw: list[nr.Bar], signal_rows: list[dict], stop_mode: str,
             max_hold_minutes: int | None = None) -> list[dict]:
    if max_hold_minutes is not None and max_hold_minutes < 1:
        raise ValueError("max_hold_minutes must be positive or None")
    by_ts = {b.ts: b for b in raw}
    rth_days = rth_bars_by_date(raw)
    trades = []
    for s in signal_rows:
        direction = s["direction"]
        entrybar = by_ts.get(s["entry_bar_ts"])
        if entrybar is None:
            continue
        entry = entrybar.o + direction * SLIP
        if stop_mode == "middle":
            stop = (s["or_high"] + s["or_low"]) / 2.0
        else:
            outer_stop = s["or_low"] if direction > 0 else s["or_high"]
            cap = int(stop_mode.removeprefix("cap_")) if stop_mode.startswith("cap_") else None
            stop = (entry - direction * min(abs(entry - outer_stop), cap)
                    if cap is not None else outer_stop)
        target = entry + direction * TP_POINTS
        exit_price = None
        exit_reason = None
        exit_ts = None
        bars = [b for b in rth_days[s["day"]] if b.ts >= entrybar.ts]
        for b in bars:
            # Check open gaps first. A stop crossed at the open fills at the
            # open plus adverse slippage; an ordinary stop fills at level +/- slip.
            open_stop = b.o <= stop if direction > 0 else b.o >= stop
            if open_stop:
                exit_price = b.o - direction * SLIP
                exit_reason, exit_ts = "stop_gap", b.ts + 60
                break
            open_target = b.o >= target if direction > 0 else b.o <= target
            if open_target:
                exit_price = target
                exit_reason, exit_ts = "target_gap", b.ts + 60
                break
            stop_touch = b.l <= stop if direction > 0 else b.h >= stop
            target_touch = b.h >= target if direction > 0 else b.l <= target
            # OHLC cannot resolve which extreme came first: assume stop first.
            if stop_touch:
                exit_price = stop - direction * SLIP
                exit_reason, exit_ts = "stop", b.ts + 60
                break
            if target_touch:
                exit_price = target
                exit_reason, exit_ts = "target", b.ts + 60
                break
            if (max_hold_minutes is not None
                    and b.ts + 60 - entrybar.ts >= max_hold_minutes * 60):
                # A Pine implementation can use an immediate close on this
                # confirmed bar. Slippage is applied to the market exit.
                exit_price = b.c - direction * SLIP
                exit_reason, exit_ts = "time_exit", b.ts + 60
                break
            if b.ts == rth_days[s["day"]][-1].ts:
                exit_price = b.c - direction * SLIP
                exit_reason, exit_ts = "session_close", b.ts + 60
                break
        if exit_price is None:
            b = rth_days[s["day"]][-1]
            exit_price = b.c - direction * SLIP
            exit_reason, exit_ts = "session_close", b.ts + 60
        gross = (exit_price - entry) * direction * POINT_VALUE
        net = gross - 2 * COMMISSION_PER_SIDE
        trade = {**s, "entry_price": entry, "stop_price": stop,
                 "stop_distance_pts": round(abs(entry - stop), 2),
                 "target_price": target, "exit_ts": exit_ts,
                 "exit_price": exit_price, "exit_reason": exit_reason,
                 "gross_usd": round(gross, 2), "net_usd": round(net, 2),
                 "net_points": round(net / POINT_VALUE, 4), "win": net > 0}
        if max_hold_minutes is not None:
            trade["max_hold_minutes"] = max_hold_minutes
        trades.append(trade)
    return trades


def metrics(trades: list[dict], tape_days: int) -> dict:
    wins = [x for x in trades if x["win"]]
    losses = [x for x in trades if not x["win"]]
    net = sum(x["net_usd"] for x in trades)
    gross_win = sum(x["net_usd"] for x in wins)
    gross_loss = abs(sum(x["net_usd"] for x in losses))
    stop_distances = [x["stop_distance_pts"] for x in trades]
    equity = peak = dd = 0.0
    for x in trades:
        equity += x["net_usd"]
        peak = max(peak, equity)
        dd = max(dd, peak - equity)
    weeks: dict[str, int] = defaultdict(int)
    for x in trades:
        d = datetime.fromisoformat(x["day"])
        year, week, _ = d.isocalendar()
        weeks[f"{year}-W{week:02d}"] += 1
    return {"trades": len(trades), "wins": len(wins), "losses": len(losses),
            "win_rate_pct": round(100 * len(wins) / len(trades), 2) if trades else None,
            "net_usd": round(net, 2), "expectancy_usd": round(net / len(trades), 2) if trades else None,
            "profit_factor": round(gross_win / gross_loss, 3) if gross_loss else None,
            "max_close_to_close_drawdown_usd": round(dd, 2),
            "median_initial_stop_distance_pts": round(sorted(stop_distances)[len(stop_distances)//2], 2) if stop_distances else None,
            "max_initial_stop_distance_pts": max(stop_distances, default=None),
            "target_to_median_initial_risk": round(TP_POINTS / sorted(stop_distances)[len(stop_distances)//2], 3) if stop_distances else None,
            "avg_win_usd": round(sum(x["net_usd"] for x in wins) / len(wins), 2) if wins else None,
            "avg_loss_usd": round(sum(x["net_usd"] for x in losses) / len(losses), 2) if losses else None,
            "best_week_trade_count": max(weeks.values(), default=0),
            "weeks": dict(sorted(weeks.items())), "tape_rth_days": tape_days,
            "trades_per_5_rth_days": round(5 * len(trades) / tape_days, 2) if tape_days else None,
            "exit_reasons": {r: sum(x["exit_reason"] == r for x in trades)
                             for r in sorted({x["exit_reason"] for x in trades})}}


def run_one(label: str, path: Path) -> dict:
    raw, source = nr.load_bars(path)
    rth_days = rth_bars_by_date(raw)
    result = {"tape": label, "source": source, "market_replay": {}}
    for range_minutes in (5, 15):
        result["market_replay"][f"orb_{range_minutes}m"] = {}
        for stop_mode in ("other_side", "middle", "cap_20", "cap_40", "cap_80"):
            result["market_replay"][f"orb_{range_minutes}m"][stop_mode] = {}
            for gate in GATE_MODES:
                signals, diag = breakout_signals(raw, gate, range_minutes)
                trades = simulate(raw, signals, stop_mode)
                result["market_replay"][f"orb_{range_minutes}m"][stop_mode][gate] = {
                    "diagnostics": diag, "metrics": metrics(trades, len(rth_days)), "trades": trades}
    return result


def main() -> None:
    results = {label: run_one(label, path) for label, path in TAPES.items()}
    results["mechanism"] = {
        "rule": "Compare the public source's documented 5-minute and default 15-minute NY 09:30 opening ranges; first 1m close beyond either edge; one first break only; no entries at or after 12:00 ET; 13-point target; stop at opposite OR edge, source-supported OR midpoint, or a fixed 20/40/80pt cap on the opposite-edge risk; flatten at last RTH bar.",
        "htf_gate": "optional ablation only: latest confirmed 10m and/or 20m Heikin-Ashi Supertrend(14, 3.5), matching the current shared NQ 1m candidate's HTF parameters; gate state is read as-of signal-bar open, before signal close.",
        "note": "HA gates are causal and non-repainting; this is a fixed-rule ablation, not a tuning sweep. The source documents 5, 15, 30, and 60-minute ranges; this probe compares 5m scalp range with the 15m default, and stop choices explicitly in the source plus three risk caps already used in the shared NQ work. Fixed 13pt target is substituted to meet the shared research target floor.",
        "entry": "Next 1m open with 2 ticks adverse slippage; if missing, do not trade.",
        "costs": {"slippage_ticks_per_market_side": SLIPPAGE_TICKS_PER_SIDE, "tick_points": TICK,
                  "commission_usd_per_side": COMMISSION_PER_SIDE, "point_value_usd_per_point": POINT_VALUE,
                  "limit_target_slippage": 0, "stop_first_same_bar": True},
        "data_split": "Sep NQ1! is development only. Dec Yahoo NQ=F is a later independent-feed cross-check, but not a clean locked same-contract holdout and only spans six RTH sessions.",
        "context_scope": "Overnight 18:00-08:30 ET plus RTH; 08:30-09:30 ET bars are excluded to match the existing local overnight-context study convention.",
        "external_source": {
            "repository": "TradingSignalBot/tradingview-strategies",
            "commit": "431040f88dd5f42aca041a64ab49ef06bfc3324b",
            "path": "indicators/opening-range-breakout.pine",
            "blob_sha": "b15c048349541b5986ad05359f7172eb7bd2c33d",
            "url": "https://github.com/TradingSignalBot/tradingview-strategies/blob/431040f88dd5f42aca041a64ab49ef06bfc3324b/indicators/opening-range-breakout.pine",
            "license": "MIT per source header",
            "performance_claims": "The source is an indicator that draws signals/levels and emits alerts; it does not provide a strategy backtest or verified performance figures.",
        },
    }
    out = ROOT / "orb_ha_replay_20261222.json"
    out.write_text(json.dumps(results, indent=2) + "\n")
    print(out)
    for label, res in results.items():
        if not isinstance(res, dict) or "market_replay" not in res:
            continue
        print(label, res["source"]["sha256"])
        for orb, stops in res["market_replay"].items():
            for stop_mode, rows in stops.items():
                for gate, row in rows.items():
                    print(orb, stop_mode, gate, row["metrics"])


if __name__ == "__main__":
    main()
