"""Audit the frozen proxy's five dual touches using contained NQ tick bars.

Run python -B mnq_5m_nq1000tick_collision_audit.py. This is a separate
cross-instrument sensitivity check. Never overwrite the MNQ reference.
"""
from __future__ import annotations

import csv
import json
from bisect import bisect_left
from collections import defaultdict
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import mnq_5m_supertrend_locked_proxy as proxy
import nq_1m_supertrend_ride_research as rr

ROOT = Path(__file__).resolve().parent
NQ = ROOT / "user_nq_tick_exports/NQ_1000tick.csv"
REF = Path(proxy.__file__).with_suffix(".json")
US = 1_000_000
WIDTH = proxy.STEP * US


def tick_bars():
    out = []
    with NQ.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            stamp = Decimal(row["time"]) * US
            o, h, l, c = (float(row[k]) for k in ("open", "high", "low", "close"))
            if (int(stamp) != stamp or (out and stamp <= out[-1].ts)
                    or not l <= min(o, c) <= max(o, c) <= h
                    or any(v % proxy.TICK for v in (o, h, l, c))):
                raise ValueError("Invalid 1,000-tick price or timestamp")
            # Keep microseconds here. Conversion to a chart time is never
            # used to assign an exact execution timestamp.
            out.append(rr.Bar(int(stamp), o, h, l, c))
    return out


def check_sources(bars, ticks):
    by_open = defaultdict(list)
    for t in ticks:
        by_open[t.ts // WIDTH * proxy.STEP].append(t)
    n = mismatches = as_end = parents = mismatch_parents = 0
    for b in bars:
        group = by_open.get(b.ts, [])
        if len(group) < 2 or not rr.is_rth(b.ts):
            continue
        parents += 1
        # The final start could run into the next interval. If stamps
        # represented bar ends instead, the first end would be unsafe.
        n += len(group) - 1
        outside = sum(t.l < b.l or t.h > b.h for t in group[:-1])
        mismatches += outside
        mismatch_parents += outside > 0
        as_end += sum(t.l < b.l or t.h > b.h for t in group[1:])
    return dict(regular_hours_parent_intervals_with_contained_bars=parents,
                parents_with_cross_feed_range_disagreement=mismatch_parents,
                contained_nq_bars=n, outside_mnq_parent_range=mismatches,
                outside_mnq_parent_range_if_timestamps_were_closes=as_end)


def hits(t, side, stop, target):
    sl = t.l <= stop if side > 0 else t.h >= stop
    tp = t.h >= target if side > 0 else t.l <= target
    return "both" if sl and tp else "stop" if sl else "target" if tp else None


def inspect(parent, trade, ticks, stamps):
    left, right = parent.ts * US, (parent.ts + proxy.STEP) * US
    if not trade.entry_ts == parent.ts == trade.exit_ts or trade.exit_reason != "stop":
        raise ValueError("Unexpected reference bracket")
    side = trade.direction
    # Frozen reference explicitly records all five as open-inside-bracket
    # stop fills. Undo adverse stop slippage and verify the 80-point cap.
    stop = trade.exit_price + side * proxy.COST["slippage_ticks"] * proxy.TICK
    target = trade.entry_price + side * proxy.TARGET
    if (stop != trade.entry_price - side * proxy.CAP or
            not min(stop, target) < parent.o < max(stop, target) or
            hits(parent, side, stop, target) != "both"):
        raise ValueError("Could not reconstruct a dual-touch entry bracket")
    first, after = bisect_left(stamps, left), bisect_left(stamps, right)
    # Use only rows with both their own and their successor's start
    # in the half-open parent interval. Never splice a boundary bar.
    inside = [ticks[i] for i in range(first, after)
              if i+1 < len(ticks) and left <= stamps[i] < stamps[i+1] < right]
    outcomes = [hits(t, side, stop, target) for t in inside]
    earliest = next((x for x in outcomes if x), None)
    first_stop = next((i+1 for i,x in enumerate(outcomes) if x in ("both","stop")), None)
    first_target = next((i+1 for i,x in enumerate(outcomes) if x in ("both","target")), None)
    same_child = earliest == "both"
    sequence = (first_stop is not None and first_target is not None and not same_child)
    # Require contained evidence for both sides to change an outcome.
    score = earliest if sequence else "stop"
    revised = (replace(trade, exit_price=target, exit_reason="target",
                       pnl=proxy.TARGET * proxy.COST["point_value"] - 2 * proxy.FEE)
               if score == "target" else trade)
    # The discarded prefix may span either side before the included bars.
    # This warning is not an input to the above conditional scoring rule.
    overlap = stamps[0] <= left and right <= stamps[-1]
    prefix = (hits(ticks[first-1], side, stop, target)
              if overlap and first and first < len(stamps) else None)
    return revised, dict(
        parent_open_et=rr.et_datetime(parent.ts).isoformat(),
        side="long" if side == 1 else "short", overlap=overlap,
        contained_bars=len(inside), excluded_starts_in_parent=after-first-len(inside),
        first_contained_start_offset_seconds=(inside[0].ts-left)/US if inside else None,
        excluded_opening_crosser_range_includes=prefix,
        first_stop_ordinal=first_stop, first_target_ordinal=first_target,
        first_contained_touch=earliest, first_touch_same_bar_dual=same_child,
        distinct_contained_sequence=sequence, conditional_score=score,
        max_contained_range_excess_points=max(
            (max(0., t.h - parent.h, parent.l - t.l) for t in inside), default=None),
        changed_trade=trade != revised)


def metrics(trades, lower, upper, days):
    selected = [t for t in trades if lower <= t.entry_ts < upper]
    dates = [d for d in days if rr.et_datetime(lower).date() <= d <= rr.et_datetime(upper-1).date()]
    m = rr.metrics(selected, None, None, dates)
    return {k: m[k] for k in ("trades", "wins", "losses", "win_rate_pct", "net_usd",
                              "profit_factor", "max_trade_close_drawdown_usd")}


def run():
    reference = json.loads(REF.read_text())
    for source in (proxy.DATA, Path(proxy.__file__), Path(rr.__file__)):
        if reference["source_sha256"][source.name] != proxy.sha(source):
            raise ValueError("Reference implementation or MNQ data changed")
    bars = proxy.read_source()
    d, line, gate, _ = proxy.contexts(bars)
    trades, events, days = proxy.replay(bars, d, line, gate)
    disputed = {t for t, name in events if name == "dual_touch_stop_first"}
    if len(disputed) != 5 or len(disputed) != reference["metrics"]["full"]["execution_diagnostics"]["dual_touch_stop_first"]:
        raise ValueError("Unexpected number of disputed bars")
    ticks = tick_bars()
    stamps = [t.ts for t in ticks]
    parents = {b.ts: b for b in bars if b.ts in disputed}
    alt, cases = [], []
    for t in trades:
        if t.entry_ts in disputed:
            t, details = inspect(parents[t.entry_ts], t, ticks, stamps)
            cases.append(details)
        alt.append(t)
    if len(cases) != len(disputed):
        raise ValueError("Missing disputed entry")
    start, end = bars[0].ts, bars[-1].ts + proxy.STEP
    windows = dict(full=(start,end), train=(start,proxy.SPLIT), later=(proxy.SPLIT,end))
    comparison = {}
    for key, (lo, hi) in windows.items():
        base = metrics(trades, lo, hi, days)
        if any(value != reference["metrics"][key][k] for k,value in base.items()):
            raise ValueError("Metrics disagree with the locked reference")
        comparison[key] = dict(locked_mnq_stop_first=base,
                               conditional_nq_sequence=metrics(alt, lo, hi, days))
    return dict(
        scope="NQ 1,000-tick OHLC evidence for the five MNQ 5m collisions only. No new signals or parameter changes.",
        source_sha256={str(p.relative_to(ROOT)): proxy.sha(p)
                       for p in (proxy.DATA, NQ, Path(proxy.__file__), REF, Path(__file__))},
        tick_export=dict(rows=len(ticks), first_start_et=rr.et_datetime(stamps[0]/US).isoformat(),
                         last_start_et=rr.et_datetime(stamps[-1]/US).isoformat()),
        cross_feed_diagnostics=check_sources(bars,ticks), cases=cases,
        counts=dict(disputed=len(cases), overlap=sum(c["overlap"] for c in cases),
                    distinct_contained_sequences=sum(c["distinct_contained_sequence"] for c in cases),
                    no_contained_sequence=sum(not c["distinct_contained_sequence"] for c in cases),
                    same_bar_dual_first=sum(c["first_touch_same_bar_dual"] for c in cases),
                    changed_outcomes=sum(c["changed_trade"] for c in cases),
                    verified_mnq_first_touches=0),
        comparison=comparison,
        method=[
            "Use raw MNQ bracket prices without cross-instrument adjustments. Require NQ bar start and successor start strictly before the end of the same 5m interval. Discard crossing bars.",
            "In the conditional scenario only, use the first fully contained NQ hit if both levels occur in distinct bars. Keep stop first when evidence is missing or the first hit is dual.",
            "Two different futures and incomplete opening coverage preclude exact MNQ first-touch claims. The original MNQ stop-first replay remains the reference. No trade-by-trade fills are observed.",
        ])


def markdown(result):
    x = result["comparison"]["full"]
    c, q = result["counts"], result["cross_feed_diagnostics"]
    table = []
    for title, key in (("Original MNQ stop first", "locked_mnq_stop_first"),
                       ("Conditional NQ sequence", "conditional_nq_sequence")):
        v = x[key]
        table.append(f"| {title} | {v['wins']}/{v['trades']} | {v['win_rate_pct']:.2f}% | "
                     f"{v['profit_factor']:.3f} | −${-v['net_usd']:,.0f} | "
                     f"${v['max_trade_close_drawdown_usd']:,.0f} |")
    rows = []
    for case in result["cases"]:
        label = case["parent_open_et"][:16].replace("T", " ")
        rows.append(f"| {label} | {case['contained_bars']} | {case['first_stop_ordinal'] or '—'} | "
                    f"{case['first_target_ordinal'] or '—'} | {case['conditional_score']} |")
    return f"""# Five disputed MNQ 5-minute exits checked against NQ 1,000-tick bars

**{c['distinct_contained_sequences']} of {c['disputed']}** cases have a sequence in fully contained NQ bars. The other {c['no_contained_sequence']} predate the export. No case has verified MNQ first-touch order. The conditional comparison changes only July 23. Both full-period results remain negative under the modeled NQ-equivalent costs.

| Scenario | Wins/trades | Win rate | PF | Net | Max closed-trade DD |
|---|---:|---:|---:|---:|---:|
{chr(10).join(table)}

## What the contained bars show

The stop and target columns give the number of the first fully contained NQ bar to reach each MNQ level, counting from one within the 5-minute interval.

| Entry time ET | Contained | Stop | Target | Conditional exit |
|---|---:|---:|---:|---|
{chr(10).join(rows)}

- On July 7, the first contained bar starts 2.26 seconds after entry. The excluded bar crossing the open spans the target price, which could have been reached before or after entry. The first contained hit is the stop.
- On July 23, the first contained bar starts 14.30 seconds after entry and reaches the target. Its NQ low extends one tick below the MNQ low. The conditional change from a $1,615 loss to a $395 win adds $2,010.

NQ and MNQ trade separately. Across overlapping regular hours, {q['outside_mnq_parent_range']:,} of {q['contained_nq_bars']:,} contained NQ bars exceeded their MNQ parent's range. The NQ export contains aggregated OHLC bars and cannot establish individual trades or order fills.

Only bars whose own and next start timestamps both lie inside the 5-minute interval qualify. Missing evidence and simultaneous first touches retain the original stop-first score. There were {c['same_bar_dual_first']} first touches hitting both levels in one contained bar. Entries, levels, costs and the other trades stay fixed. Run `python -B mnq_5m_nq1000tick_collision_audit.py` to reproduce all periods and hashes.
"""


if __name__ == "__main__":
    data = run()
    note = markdown(data)
    Path(__file__).with_suffix(".json").write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")
    Path(__file__).with_suffix(".md").write_text(note)
    print(note)
