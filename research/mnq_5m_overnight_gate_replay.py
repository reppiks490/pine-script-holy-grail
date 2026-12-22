#!/usr/bin/env python3
"""Predeclared overnight-direction filters on the locked 5m MNQ proxy."""
from __future__ import annotations

import hashlib
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta
from pathlib import Path

import nq_1m_supertrend_ride_research as rr

OUT = Path(__file__).resolve().parent


def _load_proxy():
    # Only full replays need the proxy's external /workspace/trading_research.py.
    if "/workspace" in sys.path:
        sys.path.remove("/workspace")
    # Preserve the former workspace-first lookup when an external proxy exists.
    sys.path.insert(0, "/workspace")
    import mnq_5m_supertrend_locked_proxy as base
    return base


def overnight_features(bars):
    by_date = defaultdict(list)
    for bar in bars:
        by_date[rr.et_datetime(bar.ts).date()].append(bar)
    rth, dates = rr.rth_calendar(bars)
    ranges = defaultdict(list)
    for bar in rth:
        ranges[rr.et_datetime(bar.ts).date()].append(bar)
    rth_ranges = {d: max(b.h for b in bs) - min(b.l for b in bs)
                  for d, bs in ranges.items()}
    features = {}
    for d in dates:
        prev = d - timedelta(days=1)
        candidates = [b for b in by_date.get(prev, ()) if rr.et_datetime(b.ts).time() >= time(18)]
        candidates += [b for b in by_date.get(d, ()) if rr.et_datetime(b.ts).time() < time(8, 30)]
        candidates.sort(key=lambda b: b.ts)
        if not candidates:
            continue
        move = candidates[-1].c - candidates[0].o
        prior_dates = [x for x in dates if x < d][-20:]
        prior_ranges = [rth_ranges[x] for x in prior_dates if x in rth_ranges]
        median_range = statistics.median(prior_ranges) if len(prior_ranges) == 20 else None
        features[d] = {
            "overnight_move_points": move,
            "overnight_first_open": candidates[0].o,
            "overnight_last_close_before_0830": candidates[-1].c,
            "overnight_bars": len(candidates),
            "prior_20_rth_median_range_points": median_range,
        }
    return features


def allowed(gate, side, feature):
    if gate == "baseline":
        return True
    if feature is None:
        return False
    move = feature["overnight_move_points"]
    aligned = (move > 0 and side > 0) or (move < 0 and side < 0)
    if gate == "overnight_direction":
        return aligned
    median = feature["prior_20_rth_median_range_points"]
    return bool(aligned and median is not None and abs(move) >= 0.25 * median)


def replay_gated(bars, d5, line, mapped, features, gate):
    base = _load_proxy()
    rth, days = rr.rth_calendar(bars)
    last = {base.day(b.ts): b.ts for b in rth}
    gaps = {b.ts for a, b in zip(rth, rth[1:])
            if base.day(a.ts) == base.day(b.ts) and b.ts != a.ts + base.STEP}
    events = [(t, "internal_rth_gaps") for t in sorted(gaps)]
    events.extend((t, "early_end_dates") for t in last.values() if rr.et_minute(t) < 955)
    trades = []
    pos = pending_entry = last_entry = None
    pending_close = False
    gate_counts = Counter()
    for i, b in enumerate(bars):
        active = rr.is_rth(b.ts)
        can_submit = rr.is_rth(b.ts + base.STEP)
        if not active and not can_submit:
            if pos or pending_close or pending_entry:
                raise ValueError("Unexpected overnight exposure")
            continue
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
                projected = bars[i-1].c + side * base.COST["slippage_ticks"] * base.TICK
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
                if closed.exit_reason == "target" and (
                    b.h if pos["direction"] > 0 else b.l
                ) == pos["target"]:
                    events.append((b.ts, "target_touch_without_trade_through"))
                if b.ts == pos["entry_ts"]:
                    events.append((b.ts, "entry_bar_exits"))
                pos = None
            elif b.ts == pos["entry_ts"]:
                pos["stop"] = pos["fill_stop"]
        if active and b.ts == last[base.day(b.ts)]:
            if pos:
                trades.append(rr.close_trade(pos, b.ts + base.STEP, b.c, "session_close", **base.COST))
                pos = None
            continue
        flip = i > 0 and d5[i-1] is not None and d5[i] is not None and d5[i-1] != d5[i]
        if can_submit and flip:
            opposite = bool(pos and d5[i] != pos["direction"])
            pending_close = opposite
            cooldown = last_entry is None or b.ts + base.STEP - last_entry >= base.GAP * 60
            if (opposite or (not pos and not closed_this_bar)) and cooldown and mapped[i] == d5[i]:
                entry_date = rr.et_datetime(b.ts + base.STEP).date()
                feature = features.get(entry_date)
                gate_counts["eligible_aligned_htf"] += 1
                if allowed(gate, d5[i], feature):
                    pending_entry = rr.Signal(b.ts, d5[i], line[i], ((20, mapped[i]),))
                    gate_counts["gate_pass"] += 1
                else:
                    gate_counts["gate_reject"] += 1
        if pos and not pending_close and d5[i] == pos["direction"]:
            if d5[i] > 0 and line[i] < b.c:
                pos["stop"] = max(pos["stop"], rr.floor_tick(line[i]))
            elif d5[i] < 0 and line[i] > b.c:
                pos["stop"] = min(pos["stop"], rr.ceil_tick(line[i]))
    if pos or pending_entry or pending_close:
        raise ValueError("Truncated position or order")
    return trades, events, days, gate_counts


def main():
    base = _load_proxy()
    bars = base.read_source()
    d5, line, mapped, meta = base.contexts(bars)
    features = overnight_features(bars)
    start, end = bars[0].ts, bars[-1].ts + base.STEP
    spans = {"full": (start, end), "train": (start, base.SPLIT), "later": (base.SPLIT, end)}
    data = {
        "study": "Predeclared overnight direction context on locked 5m MNQ proxy; no tuning.",
        "gates": {
            "baseline": "No overnight gate; identical locked comparison.",
            "overnight_direction": "Permit an RTH entry only when its direction matches the prior 18:00–08:30 ET net price move; exits are never gated.",
            "overnight_direction_and_range": "Same direction alignment and abs overnight move >= 0.25 * median RTH high-low range over the previous 20 completed sessions; exits are never gated.",
        },
        "feature_definition": "Overnight move = last 5m close before 08:30 ET minus first 5m open at/after 18:00 ET on the preceding calendar day. The minimum-range gate uses only the prior 20 complete RTH sessions.",
        "scope": "5m MNQ OHLC with NQ-equivalent dollar economics. This does not validate 1m NQ.",
        "source_sha256": {
            "mnq_5m_data": base.sha(base.DATA),
            "baseline_runner": base.sha(Path(base.__file__)),
            "overnight_runner": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        },
        "tape": {"rows": len(bars), "context": meta},
        "feature_dates": len(features),
        "metrics": {}, "gate_diagnostics": {},
        "baseline_replay_parity": None,
        "limitations": [
            "Development proxy only: MNQ 5m signals and bars differ from NQ 1m execution.",
            "The later split was already used by workshop research and is not untouched validation.",
            "The gates are fixed and not tuned; five-minute OHLC cannot resolve within-bar execution order.",
            "Overnight bars provide price range/move only; the source tape does not establish trade size or queue position.",
        ],
    }
    all_runs = {}
    for gate in ("baseline", "overnight_direction", "overnight_direction_and_range"):
        trades, events, days, diagnostics = replay_gated(bars, d5, line, mapped, features, gate)
        all_runs[gate] = {"trades": trades, "events": events, "days": days, "diagnostics": diagnostics}
        data["gate_diagnostics"][gate] = dict(diagnostics)
        data["metrics"][gate] = {
            name: base.summarize(trades, events, days, lo, hi)
            for name, (lo, hi) in spans.items()
        }
    ref = base.run()["metrics"]
    checks = {}
    for span in spans:
        checks[span] = {field: data["metrics"]["baseline"][span][field] == ref[span][field]
                        for field in ("trades", "wins", "losses", "net_usd", "profit_factor")}
        if not all(checks[span].values()):
            raise AssertionError(f"baseline parity mismatch in {span}: {checks[span]}")
    data["baseline_replay_parity"] = checks
    path = OUT / "mnq_5m_overnight_gate_replay.json"
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(path), "feature_dates": len(features),
                      "metrics": data["metrics"], "gate_diagnostics": data["gate_diagnostics"],
                      "baseline_replay_parity": checks}, indent=2))


if __name__ == "__main__":
    main()
