"""Reproduce the locked ICARUS candidate and audit its NQ bracket exits.

Run with python -B nq_1m_100tick_exit_audit.py. All inputs are local.
Only fully contained 100-tick bars supply higher-resolution evidence.
The 1m series supplies the missing boundary prices and all decision times.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

import icarus_1m_st_mtf_grid as grid
import nq_1m_supertrend_ride_research as rr

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = Path("/workspace")
TICKS = WORKSPACE_ROOT / "user_nq_tick_exports/NQ_100tick.csv"
PINE = REPO_ROOT / "pine/icarus_free_1m_supertrend_candidate.pine"
FROZEN = {
    grid.RAW_PATH: "ee98902bbcc6e9c633320f54327d780bd22b1b35564275e0fda6bb02701d389d",
    grid.HA20_PATH: "791b48fbe0c50397537d39c25a91fd509093fb722ba4835cc3abc739c8f6817c",
    grid.ST60_PATH: "0d78edafee6ed71b5ecb8b6b72179531deb4447755f15cb3d77ad9631c9326e5",
    TICKS: "ec0cc7561c5d64522927565e631cb84e3b2e1f6aac08e72d619a8c0291597b12",
}
US = 1_000_000
TICK = 0.25
TP, CAP, GAP = 20, 80, 360
COST = dict(slippage_ticks=2, point_value=20.0)
FEE = 2.50


def source(path):
    resolved = path.resolve()
    try:
        display_path = resolved.relative_to(REPO_ROOT.resolve())
    except ValueError:
        display_path = resolved.relative_to(WORKSPACE_ROOT.resolve())
    return {"file": str(display_path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def local(ts):
    return rr.et_datetime(ts).isoformat()


def tick_rows():
    # The existing seconds loader truncates these fractional timestamps,
    # collapsing distinct bars. Keep integer microseconds until grouping.
    rows = []
    with TICKS.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            us = Decimal(row["time"]) * US
            if us != int(us) or (rows and us <= rows[-1][0]):
                raise ValueError("100-tick times must increase at microsecond precision")
            o, h, l, c = (float(row[k]) for k in ("open", "high", "low", "close"))
            if (not l <= min(o, c) <= max(o, c) <= h
                    or any(x % TICK for x in (o, h, l, c))):
                raise ValueError("invalid 100-tick OHLC")
            # Assign only an exit MINUTE to the replay, never a precise fill time.
            rows.append((int(us), rr.Bar(int(us) // (60 * US) * 60, o, h, l, c)))
    return rows


def align(raw, rows):
    start = max(raw[0].ts, (rows[0][0] + US*60 - 1) // (US*60) * 60)
    end = min(raw[-1].ts + 60, rows[-1][0] // (US*60) * 60)
    minutes = {b.ts: b for b in raw if start <= b.ts < end and rr.is_rth(b.ts)}
    if not minutes:
        raise ValueError("no whole overlapping RTH minutes")
    by_start = defaultdict(list)
    for _, bar in rows:
        if bar.ts in minutes:
            by_start[bar.ts].append(bar)

    def outside(b, children):
        return sum(t.l < b.l or t.h > b.h for t in children)

    # Every row except the last start inside a minute has its successor
    # inside that same minute. Discard the last start even when it might
    # have finished before the boundary. Never borrow the previous start.
    safe = {}
    daily = defaultdict(Counter)
    for ts, b in minutes.items():
        group = by_start[ts]
        inside = group[:-1]
        safe[ts] = inside
        counts = daily[local(ts)[:10]]
        counts.update(
            minutes=1, starts=len(group), contained=len(inside),
            minutes_with_contained=int(bool(inside)),
            possible_crossers_excluded=len(group) - len(inside),
            naive_start_bucket_out_of_range=outside(b, group),
            assumed_end_timestamp_out_of_range=outside(b, group[1:]),
            contained_out_of_range=outside(b, inside),
            contained_exact_ohlc=int(bool(inside) and
                (inside[0].o, max(t.h for t in inside), min(t.l for t in inside), inside[-1].c)
                == (b.o, b.h, b.l, b.c)),
        )
    totals = Counter()
    for day in daily.values():
        totals.update(day)
    if totals["contained_out_of_range"]:
        raise ValueError("100-tick prices inconsistent with 1m OHLC")
    coverage = dict(
        whole_minute_start_et=local(start), whole_minute_end_exclusive_et=local(end),
        first_rth_open_et=local(min(minutes)), last_rth_close_et=local(max(minutes)+60),
        rth_dates=len(daily), full_390_minute_dates=sum(d["minutes"] == 390 for d in daily.values()),
        rth_totals=totals, rth_by_date=dict(daily),
    )
    return safe, coverage


def touches(pos, bar):
    if pos["direction"] > 0:
        return bar.l <= pos["stop"], bar.h >= pos["target"]
    return bar.h >= pos["stop"], bar.l <= pos["target"]


def check_bracket(pos, bar, children, audit):
    parent = rr.touch_exit(pos, bar, **COST)
    if children is None:
        return parent
    audit["active_minutes"] += 1
    audit["active_minutes_with_contained"] += int(bool(children))
    audit["active_minutes_exact_high_low"] += int(bool(children) and
        (max(t.h for t in children), min(t.l for t in children)) == (bar.h, bar.l))
    if all(touches(pos, bar)):
        # Unseen prices can precede the first interior bar. Preserve stop-first.
        audit["dual_touch_minutes"] += 1
        audit["fallback_stop"] += 1
        return parent
    for child in children:
        close = rr.touch_exit(pos, child, **COST)
        if close is None:
            continue
        if parent is None or parent.exit_reason != close.exit_reason:
            raise ValueError("contained trigger outside its parent")
        audit["contained_" + close.exit_reason] += 1
        if close.exit_reason == "target":
            crossed = (child.h > pos["target"] if pos["direction"] > 0
                       else child.l < pos["target"])
            audit["first_contained_hit_through_target"] += int(crossed)
            audit["any_contained_through_target"] += int(any(
                t.h > pos["target"] if pos["direction"] > 0 else t.l < pos["target"]
                for t in children))
        elif parent.pnl < close.pnl:
            return parent  # never improve a stop gap at the 1m open
        return close
    if parent is not None:
        audit["fallback_" + parent.exit_reason] += 1
        audit["fallback_no_contained_bars"] += int(not children)
    return parent


def replay(raw, signals, context, safe):
    """Chart-close decisions, next-open entries, Pine-relative first bar stop."""
    rth, _ = rr.rth_calendar(raw)
    lookup = {b.ts: b for b in raw}
    history = []
    audit = Counter({k: 0 for k in (
        "dual_touch_minutes", "contained_target", "contained_stop",
        "fallback_target", "fallback_stop", "fallback_no_contained_bars")})
    pos = last_entry = last_close_bar = None
    for i, b in enumerate(rth):
        sig = signals.get(b.ts - 60)
        if sig and pos and sig.direction != pos["direction"]:
            history.append(rr.close_trade(pos, b.ts, b.o, "supertrend_flip", **COST))
            pos = None
        if (sig and not pos and last_close_bar != b.ts - 60 and rr.gate_pass(sig, (20,))
                and (last_entry is None or b.ts - last_entry >= 60 * GAP)):
            pos = rr.open_trade(sig, b, TP, CAP, commission_per_side=FEE, **COST)
            last_entry = b.ts
            side = sig.direction
            projected = lookup[sig.ts].c + side * TICK * COST["slippage_ticks"]
            dist = side * (projected - sig.st_line)
            risk = min(CAP, dist) if dist > 0 else CAP
            reset_stop = pos["stop"]
            pos["stop"] = pos["entry"] - side * TICK * max(1, math.ceil(risk / TICK))
            if b.ts in safe and reset_stop != pos["stop"]:
                audit["first_bar_stop_differs_from_fill_based"] += 1
        if not pos:
            continue
        closed = check_bracket(pos, b, safe.get(b.ts), audit)
        if closed is not None:
            history.append(closed)
            pos = None
            last_close_bar = b.ts
            continue
        if b.ts == last_entry:
            pos["stop"] = reset_stop
        if i+1 == len(rth) or rr.et_datetime(rth[i+1].ts).date() != rr.et_datetime(b.ts).date():
            history.append(rr.close_trade(pos, b.ts + 60, b.c, "session_close", **COST))
            pos = None
            continue
        direction, line = context[b.ts]
        if direction == pos["direction"] and line is not None:
            if direction > 0 and line < b.c:
                pos["stop"] = max(pos["stop"], rr.floor_tick(line))
            elif direction < 0 and line > b.c:
                pos["stop"] = min(pos["stop"], rr.ceil_tick(line))
    return history, audit


def report():
    pine = PINE.read_text()
    defaults = ("stLength = input.int(14,", "stFactor = input.float(3.5,",
                "targetPts = input.float(20.0,", "maxInitialRiskPts = input.float(80.0,",
                "cooldownMinutes = input.int(360,", 'gateMode = input.string("20m HA",',
                "commission_value=2.50,", "slippage=2,")
    if not all(value in pine for value in defaults):
        raise ValueError("Recheck frozen candidate settings against the Pine file.")
    for path, sha in FROZEN.items():
        if source(path)["sha256"] != sha:
            raise ValueError(f"{path.name} changed. This study is specific to the frozen exports.")
    raw, info = rr.load_bars(grid.RAW_PATH)
    if info["ohlc_violations"] or info["off_nq_tick_ohlc_values"] or any(b.ts % 60 for b in raw):
        raise ValueError("invalid standard minute bars")
    ha20, _ = rr.load_bars(grid.HA20_PATH)
    st60, _ = rr.load_bars(grid.ST60_PATH)
    signals, context = grid.build_signals(raw, ha20, st60, 14, 3.5)
    rows = tick_rows()
    safe, coverage = align(raw, rows)
    # Keep the same indicator warm-up, trades and cooldown before the common
    # interval. Never restart a partially covered day in a fresh account.
    baseline, _ = replay(raw, signals, context, {})
    reference = rr.simulate(raw, signals, context, TP, CAP, (20,),
                            cooldown_minutes=GAP, commission_per_side=FEE, **COST)
    if baseline != reference:
        raise ValueError("Pine-relative first-bar replay differs from the archived grid")
    hybrid, audit = replay(raw, signals, context, safe)
    days = sorted({rr.et_datetime(ts).date() for ts in safe})

    def window(trades):
        if any(t.entry_ts < min(safe) <= t.exit_ts for t in trades):
            raise ValueError("position spans first common minute")
        return [t for t in trades if t.entry_ts in safe]

    base, hybrid = window(baseline), window(hybrid)
    if sum(audit[k] for k in ("contained_target", "contained_stop", "fallback_stop",
                              "fallback_target")) != len(hybrid):
        raise ValueError("the scored sample contains a non-bracket exit")
    a = {t.entry_ts: t for t in base}
    b = {t.entry_ts: t for t in hybrid}
    changed = sum(a.get(k) != b.get(k) for k in a.keys() | b.keys())
    no_interior = [local(t.exit_ts) for t in hybrid if not safe[t.exit_ts]]
    return dict(
        study="Frozen 1m NQ ICARUS candidate. Partial 100-tick execution audit on development data.",
        inputs=dict(atr=14, factor=3.5, gate="confirmed native 20m HA", target_points=TP,
                    cap_points=CAP, spacing_minutes=GAP, contracts=1, tick_size=TICK,
                    fee_per_side_usd=FEE, **COST),
        sources=[source(path) for path in (PINE, *FROZEN, Path(grid.__file__), Path(rr.__file__))],
        tick_export=dict(rows=len(rows), first_start_et=local(rows[0][0]/US),
                         last_start_et=local(rows[-1][0]/US)),
        coverage=coverage, audit=audit, matches_archived_1m_replay=True,
        exit_minutes_without_contained_bars_et=no_interior,
        baseline_1m=rr.metrics(base, None, None, days),
        partial_100tick_with_1m_fallback=rr.metrics(hybrid, None, None, days),
        changed_trades_at_minute_precision=changed,
        limitations=[
            "100-tick OHLC aggregates are not trade-by-trade NQ tape. Exact fills and queue position are unobserved.",
            "Only bars with the next timestamp inside the same minute qualify. Missing triggers use 1m OHLC. Dual touches use stop first.",
            "September inputs participated in selection. No independent returns, native TradingView parity or live performance inferred.",
        ])


def markdown(result):
    c, a = result["coverage"], result["audit"]
    m = c["rth_totals"]
    if (result["exit_minutes_without_contained_bars_et"] != ["2026-09-07T10:38:00-04:00"]
            or a["fallback_stop"] != 1 or a["fallback_target"] or a["dual_touch_minutes"]):
        raise ValueError("Unexpected ambiguity profile. Review this sample-specific narrative.")
    table = []
    for title, name in (("1m baseline", "baseline_1m"),
                        ("Contained 100-tick bars with 1m fallback", "partial_100tick_with_1m_fallback")):
        r = result[name]
        table.append(f"| {title} | {r['trades']} | {r['wins']} | {r['win_rate_pct']:.2f}% | "
                     f"{r['profit_factor']:.3f} | +${r['net_usd']:,.0f} | "
                     f"${r['max_trade_close_drawdown_usd']:,.0f} |")
    return f"""# NQ bracket audit for the locked ICARUS 1m candidate

Contained 100-tick bars show price trading through **{a['any_contained_through_target']} targets**. The one losing trade remains in the comparison. Its Sep 7 exit minute had no fully contained 100-tick bar, so the 1m stop stands. The partial replay changed **{result['changed_trades_at_minute_precision']} trades** at minute precision.

| Replay | Trades | Wins | Win rate | Profit factor | Net | Max closed-trade drawdown |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(table)}

Both runs cover the same whole minutes from **Sep 3, 2026 at 10:32 ET** through the last regular session on **Sep 21 at 16:00 ET**. There are {c['rth_dates']} observed regular-session dates, including {c['full_390_minute_dates']} full 390-minute sessions, Sep 3's partial overlap and Sep 7's shortened session. Sep 3's trade finished before the tick export began. Both runs retain earlier indicator and cooldown history.

## How much the 100-tick export establishes

- **{m['contained']:,} of {m['starts']:,} starts** in the overlapping regular hours had another start inside the same minute. All stayed inside the corresponding 1m price range. Treating timestamps as closes instead produces {m['assumed_end_timestamp_out_of_range']:,} range violations.
- Grouping by start minute alone includes {m['naive_start_bucket_out_of_range']:,} bars outside their assigned minute's price range. We exclude the final start in each minute, which may cross into later minutes. The retained bars cover parts of {m['minutes_with_contained']:,} of {m['minutes']:,} minutes, including {a['active_minutes_with_contained']} of {a['active_minutes']} minutes with live brackets.
- **{a['dual_touch_minutes']} live minutes touched both levels.** The replay always assigns the stop first on a dual touch. When contained bars miss a trigger, 1m OHLC determines the exit. The Sep 7 stop at 10:38 ET was the only fallback.
- The 100-tick export contains OHLC aggregates. It lacks trade-by-trade NQ tape, so it cannot establish the first exact touch, queue position, slippage or a broker fill. With no dual touches, the unchanged result is a consistency check. These few trades were already used in research and provide no new out-of-sample evidence.

## Frozen rules and reproduction

Standard 1m Supertrend (ATR 14, factor 3.5) uses the prior completed native 20m Heikin Ashi direction at the signal bar's open. The grid helper also computes 10m and 60m context, which do not gate trades. Confirmed flips enter at the next regular-session open with at least 360 minutes between entries. The target is 20 points and the maximum initial stop distance is 80 points. The first bar uses the Pine-relative stop, then fill-based levels trail after each 1m close. Baseline trades matched the archived grid replay. No inputs were tuned.

One NQ contract at $20 per point costs $2.50 per side plus two 0.25-point ticks of adverse slippage on market and stop fills. Target limits fill at their specified price. Drawdown uses closed trades only. This Python comparison does not establish native TradingView parity.

Run `python -B nq_1m_100tick_exit_audit.py` in the workspace. The companion JSON records source hashes, exact time boundaries, daily coverage and aggregate metrics.
"""


if __name__ == "__main__":
    data = report()
    doc = markdown(data)
    Path(__file__).with_suffix(".json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    Path(__file__).with_suffix(".md").write_text(doc)
    print(doc)
