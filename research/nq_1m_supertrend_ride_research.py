"""Short-sample NQ 1m Supertrend-ride research, regular OHLC only.

The study uses confirmed 1m Supertrend flips for entries, with optional
confirmed 10m/20m/60m Supertrend direction gates. Trades are entered at the
next 1m open, use a capped initial Supertrend stop that trails only after a
bar closes, and take a fixed point target. A reversal flip exits at the next
1m open; if the matching higher-timeframe gate agrees, the strategy reverses
there. Positions are flattened at the end of the RTH day.

Only the archived, tick-aligned NQ1! 1m standard-OHLC export is used. The
available sample is short, so every result is descriptive screening only.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import math
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, date, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from typing import Any


ET = ZoneInfo("America/New_York")
DEFAULT_TAPE = Path("data/NQ1!_1_3.csv")
SOURCE_MEMBER = "chart_types.zip :: Csv files for different chart types/CME_MINI_DL_NQ1!, 1 3.csv"
BASE_ST_LENGTH = 10
BASE_ST_FACTOR = 3.0
HTF_MINUTES = (10, 20, 60)
TP_TARGETS = (13.0, 15.0, 18.0, 20.0, 25.0, 30.0, 40.0, 50.0)
MAX_RISKS = (20.0, 30.0, 40.0, 60.0, 80.0, 100.0)
GATE_COMBOS = (
    (), (10,), (20,), (60,), (10, 20), (10, 60), (20, 60), (10, 20, 60),
)


@dataclass(frozen=True, slots=True)
class Bar:
    ts: int
    o: float
    h: float
    l: float
    c: float


@dataclass(frozen=True, slots=True)
class Signal:
    ts: int
    direction: int
    st_line: float
    htf: tuple[tuple[int, int | None], ...]

    @property
    def matched_htfs(self) -> int:
        return sum(1 for _, d in self.htf if d is not None and d == self.direction)


@dataclass(slots=True)
class Trade:
    direction: int
    entry_ts: int
    entry_price: float
    exit_ts: int
    exit_price: float
    pnl: float
    exit_reason: str
    tag_matches: int


def load_bars(path: Path) -> tuple[list[Bar], dict[str, Any]]:
    raw: list[Bar] = []
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        need = {"time", "open", "high", "low", "close"}
        if not need.issubset(reader.fieldnames or []):
            raise ValueError(f"CSV needs columns {sorted(need)}")
        for r in reader:
            raw.append(Bar(int(float(r["time"])), float(r["open"]),
                           float(r["high"]), float(r["low"]), float(r["close"])))
    if not raw:
        raise ValueError("no bars in CSV")
    duplicate_ts = len(raw) - len({b.ts for b in raw})
    non_monotone = sum(raw[i].ts <= raw[i - 1].ts for i in range(1, len(raw)))
    if duplicate_ts or non_monotone:
        raise ValueError(f"source timestamps invalid: duplicates={duplicate_ts}, nonmonotone={non_monotone}")
    bad_ohlc = sum(b.l > min(b.o, b.c) or b.h < max(b.o, b.c) or b.l > b.h for b in raw)
    off_tick = sum(abs(x / 0.25 - round(x / 0.25)) > 1e-8
                   for b in raw for x in (b.o, b.h, b.l, b.c))
    gaps = [raw[i].ts - raw[i - 1].ts for i in range(1, len(raw))]
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    first = datetime.fromtimestamp(raw[0].ts, timezone.utc)
    last = datetime.fromtimestamp(raw[-1].ts, timezone.utc)
    return raw, {
        "path": str(path.resolve()),
        "archive_member": SOURCE_MEMBER,
        "sha256": sha,
        "rows": len(raw),
        "first_utc": first.isoformat(),
        "last_utc": last.isoformat(),
        "median_gap_seconds": sorted(gaps)[len(gaps) // 2] if gaps else None,
        "max_gap_seconds": max(gaps) if gaps else None,
        "duplicate_timestamps": duplicate_ts,
        "non_monotone_timestamps": non_monotone,
        "ohlc_violations": bad_ohlc,
        "off_nq_tick_ohlc_values": off_tick,
    }


def et_datetime(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(ET)


def et_minute(ts: int) -> int:
    d = et_datetime(ts)
    return d.hour * 60 + d.minute


def is_rth(ts: int) -> bool:
    d = et_datetime(ts)
    m = d.hour * 60 + d.minute
    return d.weekday() < 5 and 9 * 60 + 30 <= m < 16 * 60


def context_included(bar: Bar, scope: str) -> bool:
    if scope == "rth_only":
        return is_rth(bar.ts)
    d = et_datetime(bar.ts)
    m = d.hour * 60 + d.minute
    return is_rth(bar.ts) or d.weekday() < 5 and m < 8 * 60 + 30 or m >= 18 * 60


def rma(values: list[float], length: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    if length <= 0:
        raise ValueError("Supertrend ATR length must be positive")
    if len(values) < length:
        return out
    value = sum(values[:length]) / length
    out[length - 1] = value
    for i in range(length, len(values)):
        value = (value * (length - 1) + values[i]) / length
        out[i] = value
    return out


def supertrend(bars: list[Bar], length: int, factor: float) -> tuple[list[int | None], list[float | None]]:
    """Compute causal Wilder Supertrend with +1 bullish and -1 bearish."""
    trs: list[float] = []
    prev_close: float | None = None
    for b in bars:
        tr = b.h - b.l if prev_close is None else max(
            b.h - b.l, abs(b.h - prev_close), abs(b.l - prev_close))
        trs.append(tr)
        prev_close = b.c
    atrs = rma(trs, length)
    directions: list[int | None] = [None] * len(bars)
    lines: list[float | None] = [None] * len(bars)
    upper: list[float | None] = [None] * len(bars)
    lower: list[float | None] = [None] * len(bars)
    prev_dir: int | None = None
    for i, b in enumerate(bars):
        atr = atrs[i]
        if atr is None:
            continue
        mid = (b.h + b.l) / 2.0
        basic_up = mid + factor * atr
        basic_dn = mid - factor * atr
        if i == 0 or upper[i - 1] is None or lower[i - 1] is None:
            final_up, final_dn = basic_up, basic_dn
        else:
            prev_up = float(upper[i - 1])
            prev_dn = float(lower[i - 1])
            prior_close = bars[i - 1].c
            final_up = basic_up if basic_up < prev_up or prior_close > prev_up else prev_up
            final_dn = basic_dn if basic_dn > prev_dn or prior_close < prev_dn else prev_dn
        upper[i], lower[i] = final_up, final_dn
        if prev_dir is None:
            # Pine ta.supertrend() seeds its returned direction at +1, which
            # is bearish; the research code uses +1 bullish / -1 bearish.
            direction = -1
        elif prev_dir > 0:
            direction = -1 if b.c < final_dn else 1
        else:
            direction = 1 if b.c > final_up else -1
        directions[i] = direction
        lines[i] = final_dn if direction > 0 else final_up
        prev_dir = direction
    return directions, lines


def context_segment(ts: int, scope: str) -> tuple[int, int] | None:
    """Return ET segment start/end UTC seconds for HTF bin alignment."""
    local = et_datetime(ts)
    m = local.hour * 60 + local.minute
    if is_rth(ts):
        start = datetime.combine(local.date(), time(9, 30), ET)
        end = datetime.combine(local.date(), time(16, 0), ET)
    elif scope != "rth_only" and (m >= 18 * 60 or (local.weekday() < 5 and m < 8 * 60 + 30)):
        session_date = local.date() if m >= 18 * 60 else local.date() - timedelta(days=1)
        start = datetime.combine(session_date, time(18, 0), ET)
        end = datetime.combine(session_date + timedelta(days=1), time(8, 30), ET)
    else:
        return None
    return int(start.timestamp()), int(end.timestamp())


def aggregate_minutes(bars: list[Bar], minutes: int, scope: str) -> tuple[list[Bar], list[int]]:
    """Aggregate standard 1m candles in ET session-aligned HTF buckets."""
    seconds = minutes * 60
    groups: dict[tuple[int, int], list[Bar]] = {}
    ends: dict[tuple[int, int], int] = {}
    for b in bars:
        segment = context_segment(b.ts, scope)
        if segment is None:
            continue
        segment_start, segment_end = segment
        bucket = (b.ts - segment_start) // seconds
        group_start = segment_start + bucket * seconds
        key = (segment_start, bucket)
        groups.setdefault(key, []).append(b)
        ends[key] = min(group_start + seconds, segment_end)
    ordered = sorted(groups, key=lambda key: key[0] + key[1] * seconds)
    out: list[Bar] = []
    end_times: list[int] = []
    for key in ordered:
        group = groups[key]
        group_start = key[0] + key[1] * seconds
        out.append(Bar(group_start, group[0].o, max(x.h for x in group),
                       min(x.l for x in group), group[-1].c))
        end_times.append(ends[key])
    return out, end_times


def confirmed_htf_map(context_bars: list[Bar], minutes: int,
                      scope: str, candle_source: str) -> tuple[list[int], list[int | None]]:
    htf_bars, ends = aggregate_minutes(context_bars, minutes, scope)
    if candle_source == "heikin_ashi":
        htf_bars = heikin_ashi_bars(htf_bars)
    elif candle_source != "standard":
        raise ValueError("candle_source must be standard or heikin_ashi")
    dirs, _ = supertrend(htf_bars, BASE_ST_LENGTH, BASE_ST_FACTOR)
    return ends, dirs


def heikin_ashi_bars(bars: list[Bar]) -> list[Bar]:
    """Convert completed standard HTF bars to causal Heikin Ashi OHLC."""
    out: list[Bar] = []
    prev_ha_open: float | None = None
    prev_ha_close: float | None = None
    for b in bars:
        ha_close = (b.o + b.h + b.l + b.c) / 4.0
        ha_open = ((b.o + b.c) / 2.0 if prev_ha_open is None or prev_ha_close is None
                   else (prev_ha_open + prev_ha_close) / 2.0)
        ha_high = max(b.h, ha_open, ha_close)
        ha_low = min(b.l, ha_open, ha_close)
        out.append(Bar(b.ts, ha_open, ha_high, ha_low, ha_close))
        prev_ha_open, prev_ha_close = ha_open, ha_close
    return out


def latest_confirmed(ends: list[int], directions: list[int | None], close_ts: int) -> int | None:
    idx = bisect.bisect_right(ends, close_ts) - 1
    return directions[idx] if idx >= 0 else None


def make_signals(raw_bars: list[Bar], scope: str, *,
                 htf_mapping: str,
                 htf_candle_source: str = "standard") -> tuple[
        dict[int, Signal], dict[int, tuple[int | None, float | None]], dict[str, Any]]:
    if htf_mapping not in ("pine_previous", "signal_close"):
        raise ValueError("htf_mapping must be pine_previous or signal_close")
    context_bars = [b for b in raw_bars if context_included(b, scope)]
    dirs, lines = supertrend(context_bars, BASE_ST_LENGTH, BASE_ST_FACTOR)
    context_by_ts = {b.ts: (dirs[i], lines[i]) for i, b in enumerate(context_bars)}
    htf_maps = {tf: confirmed_htf_map(context_bars, tf, scope,
                                      htf_candle_source)
                for tf in HTF_MINUTES}
    signals: dict[int, Signal] = {}
    for i in range(1, len(context_bars)):
        direction = dirs[i]
        prev_direction = dirs[i - 1]
        line = lines[i]
        if direction is None or prev_direction is None or line is None or direction == prev_direction:
            continue
        b = context_bars[i]
        # For the non-repainting request.security(...[1], lookahead_on) pattern,
        # historical HTF data maps to the 1m chart bar's opening timestamp.
        # A value whose HTF interval ends at this 1m bar's close only appears
        # on the next 1m bar, which opens at that boundary.
        htf_asof = b.ts if htf_mapping == "pine_previous" else b.ts + 60
        htf_state = tuple((tf, latest_confirmed(htf_maps[tf][0], htf_maps[tf][1], htf_asof))
                          for tf in HTF_MINUTES)
        signals[b.ts] = Signal(b.ts, int(direction), float(line), htf_state)
    return signals, context_by_ts, {
        "context_bars": len(context_bars),
        "base_st_ready_bars": sum(d is not None for d, _ in context_by_ts.values()),
        "confirmed_htf_ready_bars": {str(tf): sum(d is not None for d in htf_maps[tf][1])
                                     for tf in HTF_MINUTES},
        "base_flip_count": len(signals),
    }


def gate_pass(signal: Signal, gates: tuple[int, ...]) -> bool:
    if not gates:
        return True
    states = dict(signal.htf)
    return all(states.get(tf) == signal.direction for tf in gates)


def floor_tick(price: float, mintick: float = 0.25) -> float:
    return math.floor(price / mintick + 1e-10) * mintick


def ceil_tick(price: float, mintick: float = 0.25) -> float:
    return math.ceil(price / mintick - 1e-10) * mintick


def rth_calendar(raw_bars: list[Bar]) -> tuple[list[Bar], list[date]]:
    rth = [b for b in raw_bars if is_rth(b.ts)]
    days = sorted({et_datetime(b.ts).date() for b in rth})
    return rth, days


def open_trade(signal: Signal, bar: Bar, target_pts: float, max_risk_pts: float,
               *, slippage_ticks: int, point_value: float,
               commission_per_side: float) -> dict[str, Any]:
    direction = signal.direction
    slippage = slippage_ticks * 0.25
    entry = bar.o + direction * slippage
    if direction > 0:
        initial_stop = floor_tick(max(entry - max_risk_pts, signal.st_line))
        if initial_stop >= entry:
            initial_stop = floor_tick(entry - max_risk_pts)
        target = entry + target_pts
    else:
        initial_stop = ceil_tick(min(entry + max_risk_pts, signal.st_line))
        if initial_stop <= entry:
            initial_stop = ceil_tick(entry + max_risk_pts)
        target = entry - target_pts
    return {
        "direction": direction,
        "entry_ts": bar.ts,
        "entry": entry,
        "stop": initial_stop,
        "target": target,
        "tag_matches": signal.matched_htfs,
        "fees": 2 * commission_per_side,
    }


def close_trade(pos: dict[str, Any], ts: int, fill: float, reason: str,
                *, slippage_ticks: int, point_value: float) -> Trade:
    slip = slippage_ticks * 0.25
    if reason in ("stop", "supertrend_flip", "session_close", "time_exit"):
        fill -= pos["direction"] * slip
    gross = (fill - pos["entry"]) * pos["direction"] * point_value
    return Trade(pos["direction"], pos["entry_ts"], pos["entry"], ts,
                 fill, gross - pos["fees"], reason, pos["tag_matches"])


def touch_exit(pos: dict[str, Any], bar: Bar, *, slippage_ticks: int,
               point_value: float) -> Trade | None:
    long = pos["direction"] > 0
    stop_hit = bar.l <= pos["stop"] if long else bar.h >= pos["stop"]
    target_hit = bar.h >= pos["target"] if long else bar.l <= pos["target"]
    if stop_hit:
        # Conservative ordering when both stop and target fit inside one 1m bar.
        stop_fill = min(bar.o, pos["stop"]) if long else max(bar.o, pos["stop"])
        return close_trade(pos, bar.ts, stop_fill, "stop",
                           slippage_ticks=slippage_ticks, point_value=point_value)
    if target_hit:
        # Take-profit is a resting limit; fill at the requested limit price.
        return close_trade(pos, bar.ts, pos["target"], "target",
                           slippage_ticks=0, point_value=point_value)
    return None


def time_exit_at_open(pos: dict[str, Any], bar: Bar, *, slippage_ticks: int,
                      point_value: float) -> Trade:
    """Close at the first available open after a holding-time limit.

    At the boundary open, preserve a stop gap at the worse open and a target
    gap at the requested limit. Later intrabar extremes are deliberately not
    considered after the time exit has fired.
    """
    long = pos["direction"] > 0
    if (long and bar.o <= pos["stop"]) or (not long and bar.o >= pos["stop"]):
        return close_trade(pos, bar.ts, bar.o, "stop",
                           slippage_ticks=slippage_ticks,
                           point_value=point_value)
    if (long and bar.o >= pos["target"]) or (not long and bar.o <= pos["target"]):
        return close_trade(pos, bar.ts, pos["target"], "target",
                           slippage_ticks=0, point_value=point_value)
    return close_trade(pos, bar.ts, bar.o, "time_exit",
                       slippage_ticks=slippage_ticks,
                       point_value=point_value)


def simulate(raw_bars: list[Bar], signals: dict[int, Signal],
             st_context: dict[int, tuple[int | None, float | None]],
             target_pts: float, max_risk_pts: float, gates: tuple[int, ...],
             *, slippage_ticks: int = 2, point_value: float = 20.0,
             commission_per_side: float = 2.5,
             cooldown_minutes: int = 0,
             one_entry_per_session: bool = False,
             active_session_days: set[date] | None = None,
             execution_subbars: dict[int, list[Bar]] | None = None,
             max_hold_minutes: int | None = None) -> list[Trade]:
    if max_hold_minutes is not None and max_hold_minutes <= 0:
        raise ValueError("max_hold_minutes must be positive or None")
    rth_bars, _ = rth_calendar(raw_bars)
    trades: list[Trade] = []
    pos: dict[str, Any] | None = None
    pending_flip: Signal | None = None
    last_entry_ts: int | None = None
    last_entry_day: date | None = None

    def entry_allowed(ts: int) -> bool:
        day = et_datetime(ts).date()
        if one_entry_per_session and last_entry_day == day:
            return False
        return last_entry_ts is None or ts - last_entry_ts >= cooldown_minutes * 60

    for i, bar in enumerate(rth_bars):
        if active_session_days is not None and et_datetime(bar.ts).date() not in active_session_days:
            continue
        current_sig = signals.get(bar.ts)
        time_closed_this_bar = False
        if (pos is not None and max_hold_minutes is not None
                and bar.ts - pos["entry_ts"] >= max_hold_minutes * 60):
            trades.append(time_exit_at_open(
                pos, bar, slippage_ticks=slippage_ticks,
                point_value=point_value))
            pos = None
            pending_flip = None
            time_closed_this_bar = True
        # A confirmed trend flip exits at the next available 1m open. If the
        # new direction passes the same HTF gate, reverse at that open.
        if not time_closed_this_bar and pos is not None and pending_flip is not None:
            trades.append(close_trade(pos, bar.ts, bar.o, "supertrend_flip",
                                      slippage_ticks=slippage_ticks,
                                      point_value=point_value))
            pos = None
            if gate_pass(pending_flip, gates) and entry_allowed(bar.ts):
                pos = open_trade(pending_flip, bar, target_pts, max_risk_pts,
                                 slippage_ticks=slippage_ticks,
                                 point_value=point_value,
                                 commission_per_side=commission_per_side)
                last_entry_ts = bar.ts
                last_entry_day = et_datetime(bar.ts).date()
            pending_flip = None
        elif not time_closed_this_bar and pos is None and i > 0:
            candidate = signals.get(bar.ts - 60)
            if candidate is not None and gate_pass(candidate, gates) and entry_allowed(bar.ts):
                pos = open_trade(candidate, bar, target_pts, max_risk_pts,
                                 slippage_ticks=slippage_ticks,
                                 point_value=point_value,
                                 commission_per_side=commission_per_side)
                last_entry_ts = bar.ts
                last_entry_day = et_datetime(bar.ts).date()

        # Evaluate the active stop and target using regular 1m OHLC.
        if pos is not None:
            exbars = (execution_subbars or {}).get(bar.ts, ())
            for exbar in exbars if exbars else (bar,):
                closed = touch_exit(pos, exbar, slippage_ticks=slippage_ticks,
                                    point_value=point_value)
                if closed is not None:
                    trades.append(closed)
                    pos = None
                    break

        # A Supertrend line calculated from this bar's close can only trail a
        # stop for the next bar; it is never tested against this bar's low/high.
        if pos is not None:
            cur_dir, cur_line = st_context.get(bar.ts, (None, None))
            if current_sig is not None and current_sig.direction != pos["direction"]:
                pending_flip = current_sig
            elif cur_dir == pos["direction"] and cur_line is not None:
                if pos["direction"] > 0 and cur_line < bar.c:
                    pos["stop"] = max(pos["stop"], floor_tick(float(cur_line)))
                elif pos["direction"] < 0 and cur_line > bar.c:
                    pos["stop"] = min(pos["stop"], ceil_tick(float(cur_line)))

        # Exit by the final observed regular-session bar to avoid overnight
        # exposure. Bracket touches on that bar were handled just above.
        day = et_datetime(bar.ts).date()
        is_last_session_bar = i + 1 == len(rth_bars) or et_datetime(rth_bars[i + 1].ts).date() != day
        if is_last_session_bar and pos is not None:
            trades.append(close_trade(pos, bar.ts + 60, bar.c, "session_close",
                                      slippage_ticks=slippage_ticks,
                                      point_value=point_value))
            pos = None
            pending_flip = None

    if pos is not None and rth_bars:
        last = rth_bars[-1]
        trades.append(close_trade(pos, last.ts + 60, last.c, "session_close",
                                  slippage_ticks=slippage_ticks,
                                  point_value=point_value))
    return trades


def simulate_pine_order_model(
        raw_bars: list[Bar], signals: dict[int, Signal],
        st_context: dict[int, tuple[int | None, float | None]],
        target_pts: float, max_risk_pts: float, gates: tuple[int, ...],
        *, slippage_ticks: int = 2, point_value: float = 20.0,
        commission_per_side: float = 2.5, cooldown_minutes: int = 0,
        active_session_days: set[date] | None = None,
        execution_subbars: dict[int, list[Bar]] | None = None,
        chart_session: str = "rth",
        session_close_overrides: dict[date, int] | None = None) -> list[Trade]:
    """Replay the current lean Pine candidate's order timing on standard OHLC.

    Signals are evaluated at bar close and market orders fill at the next
    available chart open. Pending orders survive missing-minute or missing-
    close gaps; RTH chart session limits which opens are available.
    Entry-bar brackets use relative tick distances derived from the signal
    close, then surviving positions rebase to the actual fill and trail from
    confirmed 1m Supertrend. Stop-first OHLC collision handling remains an
    explicit conservative Python assumption; this is not TradingView broker
    emulator parity.
    """
    if chart_session not in ("rth", "extended"):
        raise ValueError("chart_session must be 'rth' or 'extended'")
    if target_pts <= 0 or max_risk_pts <= 0:
        raise ValueError("target and maximum risk must be positive")
    if cooldown_minutes < 0 or slippage_ticks < 0 or commission_per_side < 0:
        raise ValueError("cooldown, slippage, and commission must be non-negative")

    tick = 0.25
    slip = slippage_ticks * tick
    close_overrides = session_close_overrides or {}
    close_by_ts = {b.ts: b.c for b in raw_bars}
    rth_bars = ([b for b in raw_bars if is_rth(b.ts)]
                if chart_session == "rth" else list(raw_bars))
    if active_session_days is not None:
        rth_bars = [b for b in rth_bars if et_datetime(b.ts).date() in active_session_days]
    trades: list[Trade] = []
    pos: dict[str, Any] | None = None
    pending: dict[str, Any] | None = None
    last_entry_signal_close_ts: int | None = None

    def close_ts_for(day: date) -> int:
        minute_of_day = int(close_overrides.get(day, 16 * 60))
        hour, minute = divmod(minute_of_day, 60)
        return int(datetime.combine(day, time(hour, minute), ET).timestamp())

    def submit_window(signal: Signal) -> tuple[bool, int]:
        local = et_datetime(signal.ts)
        close_ts = signal.ts + 60
        effective_close = close_ts_for(local.date())
        rth_open = int(datetime.combine(local.date(), time(9, 30), ET).timestamp())
        allowed = (local.weekday() < 5 and close_ts >= rth_open
                   and close_ts < effective_close - 60)
        return allowed, close_ts

    def cooldown_ok(signal_close_ts: int) -> bool:
        return (last_entry_signal_close_ts is None
                or signal_close_ts - last_entry_signal_close_ts >= cooldown_minutes * 60)

    def make_order(signal: Signal, signal_close: float,
                   *, close_existing: bool = False) -> dict[str, Any]:
        # The current Pine declaration hard-codes two ticks of slippage, and
        # f_stop_ticks() uses exactly two ticks when projecting entry. Keep
        # that source rule separate from the Python fill-cost sensitivity.
        projected_entry = signal_close + signal.direction * 2 * tick
        from_st = (projected_entry - signal.st_line if signal.direction > 0
                   else signal.st_line - projected_entry)
        risk_points = min(max_risk_pts, from_st) if from_st > 0 else max_risk_pts
        loss_ticks = max(1, math.ceil(risk_points / tick - 1e-10))
        target_ticks = max(1, math.ceil(target_pts / tick - 1e-10))
        return {
            "signal": signal,
            "signal_close": signal_close,
            "signal_close_ts": signal.ts + 60,
            "loss_ticks": loss_ticks,
            "target_ticks": target_ticks,
            "close_existing": close_existing,
        }

    def enter(order: dict[str, Any], bar: Bar) -> dict[str, Any]:
        signal: Signal = order["signal"]
        direction = signal.direction
        entry = bar.o + direction * slip
        initial_stop = entry - direction * order["loss_ticks"] * tick
        target = entry + direction * order["target_ticks"] * tick
        return {
            "direction": direction,
            "entry_ts": bar.ts,
            "entry": entry,
            "stop": initial_stop,
            "target": target,
            "tag_matches": signal.matched_htfs,
            "fees": 2 * commission_per_side,
            "first_bar": True,
            "pending_st": signal.st_line,
        }

    def rebase_and_trail(position: dict[str, Any], bar: Bar) -> None:
        direction = position["direction"]
        if position["first_bar"]:
            from_st = (position["entry"] - position["pending_st"] if direction > 0
                       else position["pending_st"] - position["entry"])
            risk_points = min(max_risk_pts, from_st) if from_st > 0 else max_risk_pts
            raw_stop = position["entry"] - direction * risk_points
            position["stop"] = floor_tick(raw_stop) if direction > 0 else ceil_tick(raw_stop)
            position["target"] = position["entry"] + direction * target_pts
            position["first_bar"] = False

        current_direction, current_line = st_context.get(bar.ts, (None, None))
        if current_direction == direction and current_line is not None:
            if direction > 0 and current_line < bar.c:
                position["stop"] = max(position["stop"], floor_tick(float(current_line)))
            elif direction < 0 and current_line > bar.c:
                position["stop"] = min(position["stop"], ceil_tick(float(current_line)))

    for i, bar in enumerate(rth_bars):
        day = et_datetime(bar.ts).date()
        closed_this_bar = False
        flip_exit_queued = False

        # Previously submitted market orders fill at the first available open,
        # including after an internal missing-minute gap.
        if pending is not None:
            if pending.get("close_existing"):
                if pos is not None:
                    trades.append(close_trade(
                        pos, bar.ts, bar.o, "supertrend_flip",
                        slippage_ticks=slippage_ticks, point_value=point_value))
                    pos = None
                    closed_this_bar = True
            if pos is None and pending.get("signal") is not None:
                pos = enter(pending, bar)
            pending = None

        # Active brackets are tested before this bar's close signal is handled.
        # An ordinary 1m OHLC bar touching both levels resolves stop-first.
        if pos is not None:
            exbars = (execution_subbars or {}).get(bar.ts, ())
            for exbar in exbars if exbars else (bar,):
                closed = touch_exit(pos, exbar, slippage_ticks=slippage_ticks,
                                    point_value=point_value)
                if closed is not None:
                    trades.append(closed)
                    pos = None
                    closed_this_bar = True
                    break

        time_close = bar.ts + 60
        effective_close = close_ts_for(day)
        eod_bar = is_rth(bar.ts) and time_close >= effective_close

        # Pine's confirmed signal branch runs before its eodBar cancellation.
        current_signal = signals.get(bar.ts)
        if current_signal is not None:
            eligible, signal_close_ts = submit_window(current_signal)
            if eligible and pending is None:
                if pos is not None and current_signal.direction != pos["direction"]:
                    reverse_allowed = (gate_pass(current_signal, gates)
                                       and cooldown_ok(signal_close_ts))
                    signal_close = close_by_ts.get(bar.ts, bar.c)
                    pending = make_order(current_signal, signal_close,
                                         close_existing=True)
                    # A blocked reversal still closes the old position at the
                    # next open, but submits no replacement entry.
                    if reverse_allowed:
                        last_entry_signal_close_ts = signal_close_ts
                    else:
                        pending["signal"] = None
                    flip_exit_queued = True
                elif (pos is None and not closed_this_bar
                      and gate_pass(current_signal, gates)
                      and cooldown_ok(signal_close_ts)):
                    signal_close = close_by_ts.get(bar.ts, bar.c)
                    pending = make_order(current_signal, signal_close)
                    last_entry_signal_close_ts = signal_close_ts

        # The Pine source cancels outstanding orders and flattens at the
        # configured close. Market-close slippage is charged here.
        if eod_bar:
            pending = None
            if pos is not None:
                trades.append(close_trade(
                    pos, time_close, bar.c, "session_close",
                    slippage_ticks=slippage_ticks, point_value=point_value))
                pos = None
                closed_this_bar = True
        elif pos is not None and not flip_exit_queued:
            # A close-confirmed Supertrend trail is live only from the next bar.
            rebase_and_trail(pos, bar)

    return trades


def run_frequency_screen(path: Path, *, slippage_ticks: int = 2,
                         point_value: float = 20.0,
                         commission_per_side: float = 2.5) -> dict[str, Any]:
    """Frequency controls for the leading conservative standard-HTF setup."""
    raw, source = load_bars(path)
    rth_bars, session_days = rth_calendar(raw)
    split_idx = max(1, min(len(session_days) - 1, math.floor(0.70 * len(session_days))))
    split_date = session_days[split_idx]
    signals, st_context, diagnostics = make_signals(
        raw, "overnight_to_0830_plus_rth", htf_mapping="pine_previous",
        htf_candle_source="standard")
    controls = [
        {"label": "no_cooldown", "cooldown_minutes": 0, "one_entry_per_session": False},
        {"label": "cooldown_60m", "cooldown_minutes": 60, "one_entry_per_session": False},
        {"label": "cooldown_120m", "cooldown_minutes": 120, "one_entry_per_session": False},
        {"label": "cooldown_240m", "cooldown_minutes": 240, "one_entry_per_session": False},
        {"label": "cooldown_360m", "cooldown_minutes": 360, "one_entry_per_session": False},
        {"label": "one_entry_per_rth_day", "cooldown_minutes": 0, "one_entry_per_session": True},
    ]
    rows = []
    for control in controls:
        trades = simulate(
            raw, signals, st_context, 13.0, 80.0, (60,),
            slippage_ticks=slippage_ticks, point_value=point_value,
            commission_per_side=commission_per_side,
            cooldown_minutes=int(control["cooldown_minutes"]),
            one_entry_per_session=bool(control["one_entry_per_session"]))
        rows.append({
            **control,
            "context_scope": "overnight_to_0830_plus_rth",
            "htf_gate": "60m_standard",
            "tp_pts": 13.0,
            "max_initial_risk_pts": 80.0,
            "all": metrics(trades, None, None, session_days),
            "train": metrics(trades, session_days[0], split_date, session_days),
            "holdout": metrics(trades, split_date, None, session_days),
        })
    return {
        "status": "short_sample_frequency_screen_only",
        "source": source,
        "base_setup": {"context_scope": "overnight_to_0830_plus_rth",
                       "entry": "regular 1m Supertrend flip, next 1m open",
                       "htf_gate": "confirmed standard-candle 60m Supertrend",
                       "target_pts": 13.0, "max_initial_risk_pts": 80.0},
        "split": {"train_sessions": len(session_days[:split_idx]),
                  "train_last_date_et": session_days[split_idx - 1].isoformat(),
                  "holdout_sessions": len(session_days[split_idx:]),
                  "holdout_first_date_et": split_date.isoformat(),
                  "holdout_last_date_et": session_days[-1].isoformat()},
        "cooldown_rule": "Entries and reversals are blocked until the cooldown has elapsed from the most recent entry. Supertrend exits remain active. One-entry-per-RTH-day also blocks reversals on the same RTH date.",
        "indicator_diagnostics": diagnostics,
        "results": rows,
    }


def load_subbars(path: Path) -> tuple[list[Bar], dict[str, Any]]:
    bars, _ = load_bars(path)
    return bars, {
        "path": str(path.resolve()),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": len(bars),
        "first_utc": datetime.fromtimestamp(bars[0].ts, timezone.utc).isoformat(),
        "last_utc": datetime.fromtimestamp(bars[-1].ts, timezone.utc).isoformat(),
    }


def subbars_by_minute(bars: list[Bar]) -> dict[int, list[Bar]]:
    grouped: dict[int, list[Bar]] = {}
    for b in bars:
        key = (b.ts // 60) * 60
        grouped.setdefault(key, []).append(b)
    for group in grouped.values():
        group.sort(key=lambda x: x.ts)
    return grouped


def run_execution_resolution_screen(
        one_minute_path: Path = DEFAULT_TAPE,
        thirty_second_path: Path = Path("/workspace/user_nq_tick_exports/NQ_30s.csv"),
        one_second_path: Path = Path("/workspace/user_nq_tick_exports/NQ_1s.csv"),
        *, slippage_ticks: int = 2, point_value: float = 20.0,
        commission_per_side: float = 2.5) -> dict[str, Any]:
    """Run same-signal 1m vs 30s/1s exit execution on exact OHLC overlaps."""
    raw, one_minute_source = load_bars(one_minute_path)
    signals, st_context, diagnostics = make_signals(
        raw, "overnight_to_0830_plus_rth", htf_mapping="pine_previous",
        htf_candle_source="standard")
    rth, session_days = rth_calendar(raw)
    comparisons = []
    sources = []
    for label, sub_path, resolution, expected_count in (
            ("30s", thirty_second_path, 30, 2),
            ("1s", one_second_path, 1, 60)):
        sub, sub_source = load_subbars(sub_path)
        by_minute = subbars_by_minute(sub)
        by_day: dict[date, list[Bar]] = {}
        for b in rth:
            by_day.setdefault(et_datetime(b.ts).date(), []).append(b)
        good_days: list[date] = []
        daily_checks = []
        for day in sorted(by_day):
            base_day = by_day[day]
            exact_ohlc_minutes = 0
            covered_minutes = 0
            full_expected_minutes = 0
            counts: dict[int, int] = {}
            for base in base_day:
                children = by_minute.get(base.ts, [])
                counts[len(children)] = counts.get(len(children), 0) + 1
                if children:
                    covered_minutes += 1
                    if len(children) == expected_count:
                        full_expected_minutes += 1
                    aggregate = (children[0].o, max(x.h for x in children),
                                 min(x.l for x in children), children[-1].c)
                    if all(abs(a - b) <= 1e-8 for a, b in zip(
                            aggregate, (base.o, base.h, base.l, base.c))):
                        exact_ohlc_minutes += 1
            complete = (covered_minutes == len(base_day)
                        and exact_ohlc_minutes == len(base_day))
            if label == "30s":
                complete = complete and full_expected_minutes == len(base_day)
            if complete:
                good_days.append(day)
            daily_checks.append({
                "date_et": day.isoformat(),
                "one_minute_rth_bars": len(base_day),
                "subbar_count_distribution_per_minute": {str(k): v for k, v in sorted(counts.items())},
                "minutes_with_subbars": covered_minutes,
                "minutes_with_exact_aggregated_ohlc": exact_ohlc_minutes,
                "minutes_with_expected_subbar_count": full_expected_minutes,
                "accepted_for_ab": complete,
            })
        selected_days = set(good_days)
        base_trades = simulate(
            raw, signals, st_context, 13.0, 80.0, (60,),
            slippage_ticks=slippage_ticks, point_value=point_value,
            commission_per_side=commission_per_side,
            active_session_days=selected_days)
        magnified_trades = simulate(
            raw, signals, st_context, 13.0, 80.0, (60,),
            slippage_ticks=slippage_ticks, point_value=point_value,
            commission_per_side=commission_per_side,
            active_session_days=selected_days,
            execution_subbars=by_minute)

        def signature(t: Trade) -> tuple:
            return (t.direction, t.entry_ts, t.exit_ts, round(t.entry_price, 8),
                    round(t.exit_price, 8), round(t.pnl, 8), t.exit_reason)
        base_signatures = [signature(t) for t in base_trades]
        mag_signatures = [signature(t) for t in magnified_trades]
        base_by_entry = {(t.direction, t.entry_ts): t for t in base_trades}
        mag_by_entry = {(t.direction, t.entry_ts): t for t in magnified_trades}
        changed_entry_keys = sorted(set(base_by_entry) | set(mag_by_entry))
        changed_trades = sum(
            1 for k in changed_entry_keys
            if k not in base_by_entry or k not in mag_by_entry
            or signature(base_by_entry[k]) != signature(mag_by_entry[k]))
        comparisons.append({
            "resolution": label,
            "execution_subbar_seconds": resolution,
            "window_start_date_et": min(good_days).isoformat() if good_days else None,
            "window_end_date_et": max(good_days).isoformat() if good_days else None,
            "rth_sessions": len(good_days),
            "one_minute_bars": sum(len(by_day[d]) for d in good_days),
            "subbars_in_accepted_sessions": sum(
                1 for b in sub if et_datetime(b.ts).date() in selected_days and is_rth(b.ts)),
            "all_one_minute_ohlc_match": all(
                check["accepted_for_ab"] for check in daily_checks
                if date.fromisoformat(check["date_et"]) in selected_days),
            "baseline_1m": metrics(base_trades, None, None, good_days),
            "subbar_execution": metrics(magnified_trades, None, None, good_days),
            "exact_trade_signatures_match": base_signatures == mag_signatures,
            "trades_with_any_signature_change": changed_trades,
            "baseline_signatures": base_signatures,
            "subbar_signatures": mag_signatures,
        })
        sources.append({"resolution": label, **sub_source,
                        "daily_overlap_validation": daily_checks})
    return {
        "status": "same_signal_execution_resolution_ab_only",
        "candidate": {
            "context_scope": "overnight_to_0830_plus_rth",
            "base_signal": "standard OHLC 1m Supertrend flip, ATR 10/factor 3",
            "htf_gate": "confirmed standard OHLC 60m Supertrend, ATR 10/factor 3, pine_previous mapping",
            "target_pts": 13.0,
            "max_initial_risk_pts": 80.0,
        },
        "execution_method": "Entry signals and fills stay on the standard 1m series. Resting stops/targets are checked on subbars within each 1m bar. Stop is assumed first if stop and target are both touched within the same subbar. Trailing-stop updates and flip exits stay at their original 1m close/next-open cadence.",
        "costs": {"point_value_usd_per_point": point_value,
                  "slippage_ticks_per_market_side": slippage_ticks,
                  "commission_usd_per_side": commission_per_side},
        "one_minute_source": one_minute_source,
        "indicator_diagnostics": diagnostics,
        "subbar_sources": sources,
        "comparisons": comparisons,
    }


def metrics(trades: list[Trade], start_day: date | None, end_day: date | None,
            session_days: list[date]) -> dict[str, Any]:
    selected = [t for t in trades
                if (start_day is None or et_datetime(t.entry_ts).date() >= start_day)
                and (end_day is None or et_datetime(t.entry_ts).date() < end_day)]
    pnls = [t.pnl for t in selected]
    wins = [x for x in pnls if x > 0]
    losses = [x for x in pnls if x < 0]
    eq = peak = dd = 0.0
    for pnl in pnls:
        eq += pnl
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    days = [d for d in session_days
            if (start_day is None or d >= start_day) and (end_day is None or d < end_day)]
    exits: dict[str, int] = {}
    for t in selected:
        exits[t.exit_reason] = exits.get(t.exit_reason, 0) + 1
    gross_wins, gross_losses = sum(wins), sum(losses)
    return {
        "sessions": len(days),
        "trades": len(selected),
        "trades_per_session": len(selected) / len(days) if days else 0.0,
        "trades_per_5_sessions": len(selected) * 5.0 / len(days) if days else 0.0,
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": 100.0 * len(wins) / len(selected) if selected else 0.0,
        "net_usd": sum(pnls),
        "expectancy_usd_per_trade": sum(pnls) / len(pnls) if pnls else 0.0,
        "profit_factor": gross_wins / abs(gross_losses) if gross_losses else None,
        "average_win_usd": gross_wins / len(wins) if wins else 0.0,
        "average_loss_usd": gross_losses / len(losses) if losses else 0.0,
        "max_trade_close_drawdown_usd": dd,
        "exit_reasons": exits,
    }


def tag_metrics(trades: list[Trade], start_day: date | None,
                end_day: date | None) -> dict[str, Any]:
    out = {}
    for matches in range(4):
        selected = [t for t in trades if t.tag_matches == matches
                    and (start_day is None or et_datetime(t.entry_ts).date() >= start_day)
                    and (end_day is None or et_datetime(t.entry_ts).date() < end_day)]
        pnls = [t.pnl for t in selected]
        wins = sum(p > 0 for p in pnls)
        out[str(matches)] = {
            "trades": len(selected),
            "wins": wins,
            "win_rate_pct": 100.0 * wins / len(selected) if selected else 0.0,
            "net_usd": sum(pnls),
        }
    return out


def jsonable_gate(gates: tuple[int, ...]) -> str:
    return "none" if not gates else "+".join(f"{x}m" for x in gates)


def run_study(path: Path, *, targets: tuple[float, ...] = TP_TARGETS,
              risks: tuple[float, ...] = MAX_RISKS,
              htf_mapping: str = "pine_previous",
              htf_candle_source: str = "standard",
              slippage_ticks: int = 2, point_value: float = 20.0,
              commission_per_side: float = 2.5) -> dict[str, Any]:
    raw, provenance = load_bars(path)
    rth_bars, session_days = rth_calendar(raw)
    if len(session_days) < 4:
        raise ValueError(f"too few RTH sessions for a train/holdout: {len(session_days)}")
    split_idx = max(1, min(len(session_days) - 1, math.floor(0.70 * len(session_days))))
    split_date = session_days[split_idx]
    train_start, holdout_start, data_end_day = session_days[0], split_date, session_days[-1]
    contexts: dict[str, tuple[dict[int, Signal], dict[int, tuple[int | None, float | None]], dict[str, Any]]] = {}
    diagnostics: dict[str, Any] = {}
    rows: list[dict[str, Any]] = []
    tags: dict[str, Any] = {}
    for scope in ("overnight_to_0830_plus_rth", "rth_only"):
        signals, st_context, ready = make_signals(
            raw, scope, htf_mapping=htf_mapping,
            htf_candle_source=htf_candle_source)
        contexts[scope] = (signals, st_context, ready)
        diagnostics[scope] = ready
        # Regime tag report: no directional gate, target 13, 40-point max initial risk.
        baseline_tag = simulate(raw, signals, st_context, 13.0, 40.0, (),
                                slippage_ticks=slippage_ticks, point_value=point_value,
                                commission_per_side=commission_per_side)
        tags[scope] = {
            "target_pts": 13.0,
            "max_initial_risk_pts": 40.0,
            "no_gate_by_matching_confirmed_htf_count": {
                "train": tag_metrics(baseline_tag, train_start, holdout_start),
                "holdout": tag_metrics(baseline_tag, holdout_start, None),
            },
        }
        for gates in GATE_COMBOS:
            for tp in targets:
                for risk in risks:
                    trades = simulate(raw, signals, st_context, tp, risk, gates,
                                      slippage_ticks=slippage_ticks,
                                      point_value=point_value,
                                      commission_per_side=commission_per_side)
                    rows.append({
                        "context_scope": scope,
                        "htf_gate": jsonable_gate(gates),
                        "tp_pts": tp,
                        "max_initial_risk_pts": risk,
                        "all": metrics(trades, None, None, session_days),
                        "train": metrics(trades, train_start, holdout_start, session_days),
                        "holdout": metrics(trades, holdout_start, None, session_days),
                    })
    return {
        "status": "short_sample_research_screen_only",
        "instrument": "NQ continuous 1m export, standard OHLC",
        "source": provenance,
        "sample_limits": {
            "rth_sessions": len(session_days),
            "session_dates_et": [d.isoformat() for d in session_days],
            "train_first_session_et": train_start.isoformat(),
            "train_last_session_et": session_days[split_idx - 1].isoformat(),
            "holdout_first_session_et": holdout_start.isoformat(),
            "holdout_last_session_et": data_end_day.isoformat(),
            "split_method": "chronological first floor(70% of observed RTH sessions) vs remaining sessions; by entry ET session date",
            "warning": "This is roughly three weeks of 1m history, with only five observed holdout sessions. Holdout metrics are too small to establish stability or annual performance.",
        },
        "method": {
            "entry": "1m Supertrend (ATR 10, factor 3) direction flip at a completed 1m close; enter next contiguous 1m open during 09:30-16:00 ET.",
            "direction_sign": "Internal research convention is +1 bullish / -1 bearish. Pine ta.supertrend() uses direction < 0 for bullish, so port with internal = direction < 0 ? 1 : -1.",
            "higher_timeframe": "10m/20m/60m Supertrend (ATR 10, factor 3); direction is sampled only after each ET-session-aligned bucket end. RTH buckets start 09:30; overnight buckets start 18:00. Final partial session bucket closes at 08:30 or 16:00 ET. No current incomplete bucket is used.",
            "htf_availability_mapping": htf_mapping,
            "htf_mapping_note": ("pine_previous samples the latest HTF interval with end <= the 1m signal bar open time, so a bucket ending at the signal bar close is withheld until the next 1m bar. This is the conservative historical mapping for request.security(HTF, expression[1], lookahead_on); it is not a claim of full Pine parity without a TradingView boundary test." if htf_mapping == "pine_previous" else "signal_close samples HTF intervals ending <= the 1m signal bar close. It may expose the just-ended HTF bucket on a signal bar at the same boundary and is not the conservative historical mapping for request.security(...[1], lookahead_on)."),
            "htf_candle_source": htf_candle_source,
            "overnight_context_to_0830": "1m and HTF indicators include weekday bars before 08:30 ET plus RTH bars; bars 08:30-09:30 ET are omitted. Entries are RTH only.",
            "rth_only": "1m and HTF indicators update only on 09:30-16:00 ET bars. Entries are RTH only.",
            "ride_exit": "Initial stop is the entry-side 1m Supertrend line, capped to max_initial_risk_pts. It ratchets only after a bar close while 1m Supertrend remains in trade direction. Opposite 1m flip exits at next open; a gate-qualified flip reverses at that open. Fixed point target closes at its limit.",
            "intrabar_ambiguity": "If a 1m bar touches both stop and target, stop is assumed first. Stops and market orders pay 2-tick adverse slippage; target limit gets target price. Commission is $2.50 per side for one NQ contract.",
            "flattening": "All positions close at the last observed 1m bar of each RTH date; no overnight trade exposure.",
            "metrics": "PnL is net USD for one NQ contract; all split statistics are by entry date. No annualization is used.",
        },
        "costs": {"point_value_usd_per_point": point_value,
                  "mintick": 0.25, "slippage_ticks_per_market_side": slippage_ticks,
                  "commission_usd_per_side": commission_per_side},
        "fixed_supertrend": {"atr_length": BASE_ST_LENGTH, "factor": BASE_ST_FACTOR,
                             "htf_minutes": list(HTF_MINUTES)},
        "target_sweep_pts": list(targets),
        "max_initial_risk_sweep_pts": list(risks),
        "gate_sweep": [jsonable_gate(g) for g in GATE_COMBOS],
        "indicator_diagnostics": diagnostics,
        "regime_tag_results_no_gate_tp13_risk40": tags,
        "results": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tape", type=Path, default=DEFAULT_TAPE)
    parser.add_argument("--output", type=Path, default=Path("research/nq_1m_supertrend_ride_results.json"))
    parser.add_argument("--tp", default=",".join(str(x) for x in TP_TARGETS))
    parser.add_argument("--risk", default=",".join(str(x) for x in MAX_RISKS))
    parser.add_argument("--slippage-ticks", type=int, default=2)
    parser.add_argument("--commission-per-side", type=float, default=2.5)
    parser.add_argument("--htf-mapping", choices=("pine_previous", "signal_close"),
                        default="pine_previous",
                        help="pine_previous is conservative for request.security(HTF, expr[1], lookahead_on); signal_close is the earlier screen mapping.")
    parser.add_argument("--htf-candle-source", choices=("standard", "heikin_ashi"),
                        default="standard",
                        help="The 1m entry/exit OHLC remains standard; this selects standard or HA HTF gate candles.")
    parser.add_argument("--frequency-screen", action="store_true",
                        help="Run the 60m-gated TP13/risk80 cooldown comparison only.")
    parser.add_argument("--execution-resolution-screen", action="store_true",
                        help="Run the fixed-candidate 1m vs 30s/1s exit execution A/B only.")
    args = parser.parse_args()
    targets = tuple(float(x) for x in args.tp.split(",") if x.strip())
    risks = tuple(float(x) for x in args.risk.split(",") if x.strip())
    if not targets or min(targets) < 13:
        parser.error("all TP targets must be at least 13 points")
    if any(abs(x / 0.25 - round(x / 0.25)) > 1e-8 for x in targets):
        parser.error("all TP targets must be multiples of the NQ 0.25-point tick")
    if not risks or min(risks) <= 0:
        parser.error("all max-risk values must be positive")
    if args.execution_resolution_screen:
        result = run_execution_resolution_screen(
            args.tape, slippage_ticks=args.slippage_ticks,
            commission_per_side=args.commission_per_side)
    elif args.frequency_screen:
        result = run_frequency_screen(
            args.tape, slippage_ticks=args.slippage_ticks,
            commission_per_side=args.commission_per_side)
    else:
        result = run_study(args.tape, targets=targets, risks=risks,
                           htf_mapping=args.htf_mapping,
                           htf_candle_source=args.htf_candle_source,
                           slippage_ticks=args.slippage_ticks,
                           commission_per_side=args.commission_per_side)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summary = {
        "output": str(args.output.resolve()),
        "rows": len(result.get("results", result.get("comparisons", []))),
        "source": result.get("source", result.get("one_minute_source", {})),
    }
    summary["sample"] = result.get("sample_limits", result.get("split", {}))
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
