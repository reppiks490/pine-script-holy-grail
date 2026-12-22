"""Fixed ICARUS timing proxy. Run python -B mnq_5m_supertrend_locked_proxy.py.

MNQ 5m OHLC supplies signals and prices. NQ-equivalent dollar economics
are illustrative. This does not reconstruct 1m signals or intrabar prices.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import trading_research as tr
import nq_1m_supertrend_ride_research as rr

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv"
PINE = ROOT / "icarus_free_1m_supertrend_candidate.pine"
SPLIT = int(datetime(2025, 10, 1, tzinfo=timezone.utc).timestamp())
STEP, GATE = 300, 1200
ATR, FACTOR, TARGET, CAP, GAP = 14, 3.5, 20., 80., 360
CAPITAL, TICK, FEE = 100000., .25, 2.50
COST = dict(slippage_ticks=2, point_value=20.)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat()


def day(ts):
    return rr.et_datetime(ts).date()


def read_source():
    if sha(DATA) != "2fba11ce4e0a0297602630a8642ac1e67e3d59691beb22d4799d8842d945b486":
        raise ValueError("The archived MNQ export changed")
    bars = [tr.Bar(b.ts - STEP, b.o, b.h, b.l, b.c, b.v) for b in tr.read_bars(DATA)]
    for i, b in enumerate(bars):
        if (b.ts % STEP or (i and b.ts <= bars[i-1].ts)
                or not b.l <= min(b.o, b.c) <= max(b.o, b.c) <= b.h
                or any(x % TICK for x in (b.o, b.h, b.l, b.c))):
            raise ValueError(f"Bad timestamp or price at row {i+2}")
    return bars


def contexts(bars):
    # All available Globex bars participate in both recursive indicators.
    # CME 17:00 Chicago is on a 20m grid in both DST regimes.
    samples = tr.resample_bars(bars, 20, base_minutes=5, cme_session=True)
    ha = tr.heikin_ashi_bars(samples)
    ends = [b.ts + GATE for b in ha]
    d20, _ = rr.supertrend(ha, ATR, FACTOR)
    mapped = [rr.latest_confirmed(ends, d20, b.ts) for b in bars]
    d5, line = rr.supertrend(bars, ATR, FACTOR)
    counts = Counter(b.ts // GATE * GATE for b in bars)
    if list(counts) != [b.ts for b in samples]:
        raise ValueError("Unexpected 20m alignment")
    return d5, line, mapped, dict(
        observed_20m_buckets=len(samples),
        children_per_20m_histogram={str(k): v for k, v in sorted(Counter(counts.values()).items())},
        incomplete_observed_20m_buckets=sum(v != 4 for v in counts.values()),
    )


def replay(bars, d5, line, mapped):
    rth, days = rr.rth_calendar(bars)
    last = {day(b.ts): b.ts for b in rth}
    gaps = {b.ts for a, b in zip(rth, rth[1:]) if day(a.ts) == day(b.ts) and b.ts != a.ts + STEP}
    events = [(t, "internal_rth_gaps") for t in sorted(gaps)]
    events.extend((t, "early_end_dates") for t in last.values() if rr.et_minute(t) < 955)
    trades = []
    pos = pending_entry = last_entry = None
    pending_close = False
    for i, b in enumerate(bars):
        active = rr.is_rth(b.ts)
        can_submit = rr.is_rth(b.ts + STEP)
        if not active and not can_submit:
            if pos or pending_close or pending_entry:
                raise ValueError("Unexpected overnight exposure")
            continue
        if b.ts in gaps and pos:
            events.append((b.ts, "gaps_while_position_open"))
        closed_this_bar = False
        if pending_close:
            trades.append(rr.close_trade(pos, b.ts, b.o, "supertrend_flip", **COST))
            closed_this_bar = True
            pending_close = False
            pos = None
        if pending_entry:
            sig = pending_entry
            pending_entry = None
            if b.ts != sig.ts + STEP or not active:
                events.append((sig.ts, "missed_next_open_entries"))
            else:
                if pos or (last_entry is not None and b.ts - last_entry < GAP * 60):
                    raise ValueError("Spacing or position constraint violated")
                last_entry = b.ts
                pos = rr.open_trade(sig, b, TARGET, CAP, commission_per_side=FEE, **COST)
                # Pine's relative loss ticks reference a projected entry at
                # signal close. Reset to the actual fill-based stop at close.
                pos["fill_stop"] = pos["stop"]
                side = sig.direction
                projected = bars[i-1].c + side * COST["slippage_ticks"] * TICK
                dist = side * (projected - sig.st_line)
                risk = min(CAP, dist) if dist > 0 else CAP
                pos["stop"] = pos["entry"] - side * TICK * max(1, math.ceil(risk / TICK))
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
            closed = rr.touch_exit(pos, b, **COST)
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
        if active and b.ts == last[day(b.ts)]:
            if pos:
                trades.append(rr.close_trade(pos, b.ts + STEP, b.c, "session_close", **COST))
                pos = None
            continue
        flip = i > 0 and d5[i-1] is not None and d5[i] is not None and d5[i-1] != d5[i]
        if can_submit and flip:
            opposite = bool(pos and d5[i] != pos["direction"])
            pending_close = opposite
            cooldown = last_entry is None or b.ts + STEP - last_entry >= GAP * 60
            if (opposite or (not pos and not closed_this_bar)) and cooldown and mapped[i] == d5[i]:
                pending_entry = rr.Signal(b.ts, d5[i], line[i], ((20, mapped[i]),))
        if pos and not pending_close and d5[i] == pos["direction"]:
            if d5[i] > 0 and line[i] < b.c:
                pos["stop"] = max(pos["stop"], rr.floor_tick(line[i]))
            elif d5[i] < 0 and line[i] > b.c:
                pos["stop"] = min(pos["stop"], rr.ceil_tick(line[i]))
    if pos or pending_entry or pending_close:
        raise ValueError("Truncated position or order")
    return trades, events, days


def summarize(trades, events, days, start, end):
    selected = [t for t in trades if start <= t.entry_ts < end]
    for t in selected:
        if day(t.entry_ts) != day(t.exit_ts) or not rr.is_rth(t.entry_ts) or t.exit_ts >= end:
            raise ValueError("Trade spans a day, session or split")
    dates = [d for d in days if start <= int(datetime(d.year,d.month,d.day,12,tzinfo=rr.ET).timestamp()) < end]
    positions = [tr.PositionResult("ST", t.direction, i, t.entry_ts, t.pnl, 1, t.exit_ts,
                                  (t.exit_ts - t.entry_ts)//STEP, (t.pnl,))
                 for i, t in enumerate(selected)]
    s = tr.summarize(positions, start, end, initial_capital=CAPITAL, tf_minutes=5)
    m = rr.metrics(selected, None, None, dates)
    if s["net"] != m["net_usd"] or s["profit_factor"] != m["profit_factor"]:
        raise ValueError("Accounting cross-check failed")
    cursor = day(start) - timedelta(days=day(start).weekday())
    week = Counter()
    while cursor <= day(end-1):
        week[cursor] = 0
        cursor += timedelta(days=7)
    for t in selected:
        d = day(t.entry_ts)
        week[d - timedelta(days=d.weekday())] += 1
    diagnostic = Counter({name: 0 for name in (
        "early_end_dates", "internal_rth_gaps", "gaps_while_position_open", "missed_next_open_entries",
        "dual_touch_stop_first", "dual_touch_open_inside_bracket",
        "target_touch_without_trade_through", "same_open_reversals",
        "entry_bar_exits", "relative_first_stop_differs")})
    diagnostic.update(name for ts, name in events if start <= ts < end)
    # A dual touch still closes in the same bar whichever order filled first.
    # Bracket order cannot change the next decision or the spacing timer here.
    duals = {ts for ts, name in events if name == "dual_touch_open_inside_bracket"}
    uncertain = [t for t in selected if t.exit_ts in duals and t.exit_reason == "stop"]
    target_net = TARGET * COST["point_value"] - 2 * FEE
    delta = sum(target_net - t.pnl for t in uncertain)
    diagnostic["dual_touches_on_entry_bar"] = sum(t.entry_ts == t.exit_ts for t in uncertain)
    diagnostic["net_delta_if_all_ambiguous_targets_first_usd"] = delta
    diagnostic["net_if_all_ambiguous_targets_first_usd"] = m["net_usd"] + delta
    return dict(
        start_utc=utc(start), end_exclusive_utc=utc(end), **m,
        wilson95_win_rate_pct=s["win_rate_wilson95"], max_daily_close_drawdown_usd=s["max_drawdown"],
        max_daily_close_drawdown_pct_of_initial=100*s["max_drawdown"]/CAPITAL,
        sharpe_daily=s["sharpe_daily"], sortino_daily=s["sortino_daily"], calmar_daily=s["calmar_daily"],
        worst_trade_usd=min(t.pnl for t in selected),
        minimum_entry_gap_minutes=min((b.entry_ts-a.entry_ts)//60 for a,b in zip(selected,selected[1:])),
        trades_per_elapsed_week=s["trades_per_week"], observed_calendar_weeks=len(week),
        median_trades_per_calendar_week=s["median_trades_per_week"],
        weeks_below_three=sum(v < 3 for v in week.values()),
        calendar_weeks_by_trade_count={str(k): v for k, v in sorted(Counter(week.values()).items())},
        execution_diagnostics=diagnostic)


def run():
    bars = read_source()
    d5, line, mapped, metadata = contexts(bars)
    trades, events, days = replay(bars, d5, line, mapped)
    start, end = bars[0].ts, bars[-1].ts + STEP
    spans = dict(full=(start,end), train=(start,SPLIT), later=(SPLIT,end))
    metrics = {name: summarize(trades, events, days, a, z) for name,(a,z) in spans.items()}
    for field in ("trades", "wins", "losses", "net_usd", "sessions"):
        if metrics["full"][field] != metrics["train"][field] + metrics["later"][field]:
            raise ValueError(f"Split mismatch in {field}")
    sources = [DATA, PINE, Path(__file__), Path(rr.__file__), Path(tr.__file__),
               ROOT / "icarus-engine/icarus_engine/pine/timeframe.py"]
    return dict(
        scope="Fixed 5m proxy on MNQ OHLC with NQ-equivalent economics. No parameter fitting.",
        source_sha256={str(p.relative_to(ROOT)): sha(p) for p in sources},
        tape=dict(rows=len(bars), close_to_open_shift_seconds=-STEP,
                  first_open_utc=utc(start), last_close_utc=utc(end), **metadata),
        settings=dict(atr=ATR, factor=FACTOR, target_points=TARGET, max_initial_risk_points=CAP,
                      cooldown_minutes=GAP, contracts=1, tick_size=TICK, initial_capital_usd=CAPITAL,
                      commission_per_side_usd=FEE, **COST),
        method=[
            "Extended-hours standard MNQ 5m Supertrend flips. Prior completed 20m HA Supertrend at 5m open. 20m buckets use available bars without interpolation.",
            "Next 5m open in 09:30 to 16:00 New York time. Skip absent scheduled entry opens. Flatten on the last observed RTH close. Opposite flips exit at next available RTH open.",
            "Relative first-bar stop from signal close plus 2 ticks. Fill-based stop reset and trailing after confirmed 5m close. Dual touches stop first. Targets fill on touch at limit, market/stop fills take adverse slippage.",
            "Chronological split by entry at 2025-10-01 00:00 UTC. No indicator reset or tuning. Monday-based ET calendar weeks include zero-trade and partial edge weeks. Average per week uses elapsed time.",
            "trading_research.summarize uses weekday net P&L over fixed initial capital, including zero weekdays and ET endpoint dates. Sharpe and Sortino use zero hurdle and sqrt(252). Calmar is simple annualized net divided by daily close drawdown. Each window starts at $100,000.",
        "The chart interval and source contract both differ from the 1m NQ candidate. Neither native TradingView fills nor within-bar drawdowns are observed. This stress test cannot validate the 1m candidate.",
        ], metrics=metrics)


def markdown(result):
    table, weeks = [], []
    for name, m in result["metrics"].items():
        table.append(f"| {name.title()} | {m['wins']}/{m['trades']} | {m['win_rate_pct']:.2f}% | "
                     f"{m['profit_factor']:.3f} | {m['net_usd']:+,.0f} | "
                     f"{m['max_daily_close_drawdown_usd']:,.0f} | {m['max_trade_close_drawdown_usd']:,.0f} | "
                     f"{m['sharpe_daily']:.3f} | {m['sortino_daily']:.3f} | {m['calmar_daily']:.3f} |")
        dist = m["calendar_weeks_by_trade_count"]
        weeks.append(f"| {name.title()} | {m['trades_per_elapsed_week']:.2f} | "
                     f"{m['weeks_below_three']}/{m['observed_calendar_weeks']} | "
                     + " | ".join(str(dist.get(str(i),0)) for i in range(6)) + " | "
                     + str(sum(v for k,v in dist.items() if int(k)>5)) + " |")
    m = result["metrics"]["full"]
    a = m["execution_diagnostics"]
    return f"""# Locked ICARUS rules on a 5-minute MNQ proxy

This stress test changes both instrument and timeframe. MNQ bars supply the signals and price ranges. The dollars assume NQ contract economics. **These results cannot establish the 1-minute NQ strategy's performance.**

The stop-first replay lost **${-m['net_usd']:,.0f}**. The average winning trade earned ${m['average_win_usd']:,.0f} while the average loss cost ${-m['average_loss_usd']:,.0f}. All {a['dual_touches_on_entry_bar']} ambiguous exits occurred on entry bars. If every one had hit its target first, net would rise to **+${a['net_if_all_ambiguous_targets_first_usd']:,.0f}** with the same trade count. The 5m data cannot resolve that ordering, so even the sign of the net depends on the fill assumption.

The {m['sessions']} observed regular sessions run from September 20, 2024 through September 18, 2026. The later period begins October 1, 2025 at 00:00 UTC. Both periods use identical settings and continuous indicator history. No inputs were fitted.

| Period | Wins/trades | Win rate | PF | Net USD | Daily DD USD | Trade DD USD | Sharpe | Sortino | Calmar |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(table)}

Daily and trade drawdowns measure closed equity. Risk ratios use weekday P&L on $100,000, a zero hurdle and 252 trading days. Calmar divides simple annualized net by maximum daily drawdown. Intrabar drawdown can be larger.

## Weekly distribution

The final columns count Monday-based New York calendar weeks at each trade count. Partial edge weeks are included. The average uses elapsed weeks.

| Period | Avg/week | Weeks below 3 | 0 | 1 | 2 | 3 | 4 | 5 | 6+ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(weeks)}

## Execution and data limits

- Shifted {result['tape']['rows']:,} confirmed MNQ 5m close stamps back five minutes. Standard 5m Supertrend and 20m Heikin Ashi Supertrend both use ATR 14 and factor 3.5 over extended hours. Only 20m intervals completed by the signal bar's open are visible. {result['tape']['incomplete_observed_20m_buckets']} observed 20m buckets use fewer than four source bars.
- Confirmed flips enter at the next regular-session open, at least 360 minutes apart. A 20-point target and 80-point initial risk cap use a relative first-bar bracket. Stops reset to fill-based levels and trail after each 5m close. One contract uses $20 per point, $2.50 per side and two ticks adverse slippage on market and stop orders.
- {a['dual_touch_stop_first']} bars reached both levels and were scored stop first. {a['target_touch_without_trade_through']} limit exits only touched the target. Neither exact intrabar order nor queue priority is observed.
- Positions flatten at the last observed regular-session close, including {a['early_end_dates']} early endings. There were {a['internal_rth_gaps']} internal regular-session gaps, {a['gaps_while_position_open']} with an open position. No missing prices were interpolated.

Run `python -B mnq_5m_supertrend_locked_proxy.py` in the workspace. The companion JSON records source hashes, full precision and execution diagnostics.
"""


if __name__ == "__main__":
    data = run()
    note = markdown(data)
    Path(__file__).with_suffix(".json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    Path(__file__).with_suffix(".md").write_text(note)
    print(note)
