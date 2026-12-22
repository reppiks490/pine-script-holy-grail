"""Small predeclared session-window screen for the fixed 5m MNQ proxy.

Run: python -B research/mnq_5m_session_window_screen.py

The RTH reference row is a reconciliation check against the existing locked
proxy, not a new experiment. Three fixed entry-time gates are tested. All
Supertrend, HTF, bracket, risk, cooldown, and cost settings remain fixed.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/workspace")
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import mnq_5m_supertrend_locked_proxy as base  # noqa: E402
import nq_1m_supertrend_ride_research as rr  # noqa: E402


# Window minutes are New York local time and test the scheduled next-bar open.
# They were predeclared from conventional RTH liquidity/session boundaries.
WINDOWS = {
    "reference_full_rth": ((570, 960),),
    "delay_open_15m": ((585, 960),),
    "core_10_to_15": ((600, 900),),
    "morning_afternoon_blocks": ((585, 690), (780, 930)),
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def allowed_entry(ts: int, windows: tuple[tuple[int, int], ...]) -> bool:
    minute = rr.et_minute(ts)
    return any(start <= minute < end for start, end in windows)


def replay(bars, d5, line, mapped, windows):
    """Replay base rules, only changing eligibility of a new next-open entry."""
    rth, days = rr.rth_calendar(bars)
    last = {rr.et_datetime(b.ts).date(): b.ts for b in rth}
    gaps = {b.ts for a, b in zip(rth, rth[1:])
            if rr.et_datetime(a.ts).date() == rr.et_datetime(b.ts).date()
            and b.ts != a.ts + base.STEP}
    events = [(t, "internal_rth_gaps") for t in sorted(gaps)]
    events.extend((t, "early_end_dates") for t in last.values() if rr.et_minute(t) < 955)
    trades = []
    pos = pending_entry = last_entry = None
    pending_close = False

    for i, b in enumerate(bars):
        active = rr.is_rth(b.ts)
        can_submit = rr.is_rth(b.ts + base.STEP)
        if not active and not can_submit:
            if pos or pending_close or pending_entry:
                raise ValueError("Unexpected overnight exposure")
            continue
        if b.ts in gaps and pos:
            events.append((b.ts, "gaps_while_position_open"))
        closed_this_bar = False
        if pending_close:
            trades.append(rr.close_trade(pos, b.ts, b.o, "supertrend_flip", **base.COST))
            closed_this_bar = True
            pending_close = False
            pos = None
        if pending_entry:
            sig = pending_entry
            pending_entry = None
            if b.ts != sig.ts + base.STEP or not active:
                events.append((sig.ts, "missed_next_open_entries"))
            else:
                if pos or (last_entry is not None and b.ts - last_entry < base.GAP * 60):
                    raise ValueError("Spacing or position constraint violated")
                last_entry = b.ts
                pos = rr.open_trade(sig, b, base.TARGET, base.CAP,
                                    commission_per_side=base.FEE, **base.COST)
                pos["fill_stop"] = pos["stop"]
                side = sig.direction
                projected = bars[i - 1].c + side * base.COST["slippage_ticks"] * base.TICK
                dist = side * (projected - sig.st_line)
                risk = min(base.CAP, dist) if dist > 0 else base.CAP
                pos["stop"] = pos["entry"] - side * base.TICK * max(1, math.ceil(risk / base.TICK))
                if pos["stop"] != pos["fill_stop"]:
                    events.append((b.ts, "relative_first_stop_differs"))
                if closed_this_bar:
                    events.append((b.ts, "same_open_reversals"))
        if pos:
            lo, hi = sorted((pos["stop"], pos["target"]))
            if b.l <= lo and b.h >= hi:
                events.append((b.ts, "dual_touch_stop_first"))
                if lo < b.o < hi:
                    events.append((b.ts, "dual_touch_open_inside_bracket"))
            closed = rr.touch_exit(pos, b, **base.COST)
            if closed:
                trades.append(closed)
                closed_this_bar = True
                if closed.exit_reason == "target":
                    if (b.h if pos["direction"] > 0 else b.l) == pos["target"]:
                        events.append((b.ts, "target_touch_without_trade_through"))
                if b.ts == pos["entry_ts"]:
                    events.append((b.ts, "entry_bar_exits"))
                pos = None
            elif b.ts == pos["entry_ts"]:
                pos["stop"] = pos["fill_stop"]
        if active and b.ts == last[rr.et_datetime(b.ts).date()]:
            if pos:
                trades.append(rr.close_trade(pos, b.ts + base.STEP, b.c,
                                             "session_close", **base.COST))
                pos = None
            continue
        flip = i > 0 and d5[i - 1] is not None and d5[i] is not None and d5[i - 1] != d5[i]
        if can_submit and flip:
            opposite = bool(pos and d5[i] != pos["direction"])
            pending_close = opposite
            cooldown = last_entry is None or b.ts + base.STEP - last_entry >= base.GAP * 60
            scheduled_open = b.ts + base.STEP
            if ((opposite or (not pos and not closed_this_bar)) and cooldown
                    and mapped[i] == d5[i] and allowed_entry(scheduled_open, windows)):
                pending_entry = rr.Signal(b.ts, d5[i], line[i], ((20, mapped[i]),))
        if pos and not pending_close and d5[i] == pos["direction"]:
            if d5[i] > 0 and line[i] < b.c:
                pos["stop"] = max(pos["stop"], rr.floor_tick(line[i]))
            elif d5[i] < 0 and line[i] > b.c:
                pos["stop"] = min(pos["stop"], rr.ceil_tick(line[i]))
    if pos or pending_entry or pending_close:
        raise ValueError("Truncated position or order")
    return trades, events, days


def run() -> dict:
    bars = base.read_source()
    d5, line, mapped, context_meta = base.contexts(bars)
    start, end = bars[0].ts, bars[-1].ts + base.STEP
    spans = {"full": (start, end), "train": (start, base.SPLIT), "later": (base.SPLIT, end)}
    all_rows = []
    for name, windows in WINDOWS.items():
        trades, events, days = replay(bars, d5, line, mapped, windows)
        metrics = {period: base.summarize(trades, events, days, lo, hi)
                   for period, (lo, hi) in spans.items()}
        all_rows.append({"name": name, "entry_windows_et": windows, "metrics": metrics})

    ref = all_rows[0]["metrics"]["full"]
    if (ref["trades"], ref["wins"], ref["net_usd"]) != (259, 196, -5970.0):
        raise ValueError(f"Reference row did not reconcile with locked baseline: {ref}")
    baseline_trades, baseline_events, baseline_days = base.replay(bars, d5, line, mapped)
    baseline = {period: base.summarize(baseline_trades, baseline_events, baseline_days, lo, hi)
                for period, (lo, hi) in spans.items()}
    if any(all_rows[0]["metrics"][period][field] != baseline[period][field]
           for period in ("full", "train", "later")
           for field in ("trades", "wins", "net_usd", "profit_factor")):
        raise ValueError("Reference row did not match the base replay in every split")

    result = {
        "status": "complete_predeclared_session_gate_screen",
        "scope": "Fixed 5m Supertrend session-window screen on MNQ OHLC. NQ-equivalent economics are illustrative, not MNQ-sized P&L.",
        "selection_policy": "Three session windows were declared before this replay and are all reported. No winner is promoted. The first row is a reference control, not a new variant.",
        "source_sha256": {str(p.relative_to(ROOT)): sha(p) for p in (
            base.DATA, base.PINE, Path(base.__file__), Path(rr.__file__),
            ROOT / "trading_research.py", Path(__file__))},
        "tape": {"rows": len(bars), "sessions": len(rr.rth_calendar(bars)[1]),
                 "first_open_utc": datetime.fromtimestamp(start, timezone.utc).isoformat(),
                 "last_close_utc": datetime.fromtimestamp(end, timezone.utc).isoformat(),
                 "observed_20m_context": context_meta},
        "chronological_split_utc": datetime.fromtimestamp(base.SPLIT, timezone.utc).isoformat(),
        "fixed_settings": {"signal": "5m standard OHLC Supertrend(14,3.5) flip + prior completed 20m extended-session HA Supertrend agreement",
                           "target_points": base.TARGET, "risk_cap_points": base.CAP,
                           "cooldown_minutes": base.GAP, "tick_size": base.TICK,
                           "assumed_contract_point_value_usd": base.COST["point_value"],
                           "commission_per_side_usd": base.FEE,
                           "slippage_ticks_per_side": base.COST["slippage_ticks"],
                           "source_contract": "MNQ 5-minute OHLC, 2-year; P&L illustration uses NQ point value"},
        "variants": all_rows,
        "limitations": [
            "The reference control duplicates the established full-RTH fixed-settings baseline only to confirm exact replay parity. The three added variants only restrict scheduled entry times.",
            "The data source is MNQ 5-minute OHLC, not NQ 1-minute. It cannot resolve within-bar order or fill precision and cannot validate a 1-minute deployment script.",
            "P&L uses NQ point-value economics applied to MNQ signal bars; MNQ contract economics would be one tenth as large before sizing, while actual fees/slippage differ by broker and venue.",
            "The chronological later interval begins 2025-10-01 UTC, but that period has already been seen in earlier project research; it is not an untouched final holdout.",
            "Window screening is a small preregistered sensitivity check, not comprehensive asset or parameter optimization. All tested variants retain fixed original bracket and indicator settings.",
        ],
    }
    out_json = REPO / "research/mnq_5m_session_window_screen_2026-12-22.json"
    out_md = REPO / "handoffs/2026-12-22_mnq_5m_session_window_screen.md"
    out_json.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    lines = [
        "# Chronological RTH session-window variant screen", "",
        "This is a bounded sensitivity screen on the existing fixed 5m MNQ proxy. The reference row reconciles the fixed baseline; the three extra rows change only entry-time eligibility. Indicator and bracket settings do not change.", "",
        "## Result", "",
        "None of the three new session gates meets the requested operating profile. Training P&L is negative for every gate; the best later-split win rate is 83.54% (core 10:00–15:00) and the best later PF is 1.273 (morning/afternoon blocks), with only 1.57–1.79 trades/week and every new gate below the 3/week pace. They are not candidates for promotion. The later gains do not survive the earlier split and later data is not a fresh holdout.", "",
        "## What is new", "",
        "The only new experiments are three predeclared entry-time eligibility filters: delay new entries until 09:45 ET; permit entries from 10:00 to 15:00 ET; or permit 09:45–11:30 and 13:00–15:30 ET. The fixed reference is repeated as a parity control. This does not repeat the previous 14,400-case 1m grid or the 240-case 5m target/risk/cooldown grid.", "",
        f"Data: {len(bars):,} bars; {len(rr.rth_calendar(bars)[1])} observed RTH sessions; {result['tape']['first_open_utc']} through {result['tape']['last_close_utc']}. Split: {result['chronological_split_utc']}.", "",
        "**Instrument limit:** 5m MNQ OHLC drives signals/exits, with NQ $20/point economics for comparison. It is not NQ 1m performance. Later data was previously examined and is not a fresh holdout.", "",
        "| Variant | Window ET | Split | Win % | Trades | /week | PF | Net ($) | Daily close DD ($) | Sortino | Calmar | <3 trades/week |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in all_rows:
        win = ", ".join(f"{a // 60:02d}:{a % 60:02d}-{b // 60:02d}:{b % 60:02d}" for a, b in row["entry_windows_et"])
        for period in ("train", "later", "full"):
            m = row["metrics"][period]
            lines.append(f"| {row['name']} | {win} | {period} | {m['win_rate_pct']:.2f}% | {m['trades']} | {m['trades_per_elapsed_week']:.2f} | {m['profit_factor']:.3f} | {m['net_usd']:+,.0f} | {m['max_daily_close_drawdown_usd']:,.0f} | {m['sortino_daily']:.3f} | {m['calmar_daily']:.3f} | {m['weeks_below_three']}/{m['observed_calendar_weeks']} |")
    lines += ["", "## Method", "",
              "A signal is the fixed 5m Supertrend flip with prior completed 20m extended-hours Heikin-Ashi Supertrend agreement. Eligible scheduled next-bar opens are restricted by the row's fixed New York time window. Existing same-day exits, stops, target, cooldown, RTH flattening, adverse market slippage and commission remain fixed. If an opposite flip occurs while a position is open, the position still closes on the next available open; a reverse entry occurs only if its scheduled entry open is inside the row window.", "",
              "Train/later metrics are split by entry timestamp at 2025-10-01 UTC; continuous indicator history is retained. Bars and OHLC fills do not resolve intrabar ordering, and stop-first is used on bracket dual touches. Results are diagnostic and no row was promoted.", "",
              "## Reproduce", "",
              "`python -B research/mnq_5m_session_window_screen.py`", "",
              "Output JSON contains full/train/later weekly counts, win-rate Wilson bounds, daily close drawdown, trade drawdown, Sharpe, Sortino, Calmar and execution diagnostics. Source SHA-256 values are recorded in the JSON.", ""]
    out_md.write_text("\n".join(lines))
    return result


if __name__ == "__main__":
    result = run()
    print(f"Wrote {REPO / 'research/mnq_5m_session_window_screen_2026-12-22.json'}")
    for row in result["variants"]:
        m = row["metrics"]
        print(row["name"], "train", m["train"]["trades"], f"{m['train']['win_rate_pct']:.1f}%",
              f"PF {m['train']['profit_factor']:.3f}", f"${m['train']['net_usd']:,.0f}",
              "later", m["later"]["trades"], f"{m['later']['win_rate_pct']:.1f}%",
              f"PF {m['later']['profit_factor']:.3f}", f"${m['later']['net_usd']:,.0f}")
