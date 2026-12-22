#!/usr/bin/env python3
"""Locked-default, causal trade-ledger replay of the pasted Mobius reversal logic.

This is a research emulator over OHLC bars, not a Pine compiler or exchange fill
simulator. It deliberately uses only N=2 confirmed pivots, the pasted default
ATR/target/stop/BE/trail inputs, an explicit no-overlap policy, and next-recorded
bar opens. It records one terminal exit per filled trade and never books partials.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path("/workspace")
OUT = Path(__file__).resolve().parent
TZ = ZoneInfo("America/New_York")
TICK = 0.25
N_PIVOT = 2
ATR_LEN = 5
SL_MULT = 1.0
TP_MULTS = (1.5, 2.5, 4.0)
BE_AFTER_TP1 = True
TRAIL_AFTER_TP2 = True
TRAIL_MULT = 1.0
COOLDOWN_MINUTES = 360
SLIPPAGE_TICKS_PER_SIDE = 2
COMMISSION_PER_SIDE_USD = 2.50
EARLY_CLOSE_ET = {date(2026, 9, 7): (13, 0)}
RTH_OPEN_MINUTE = 9 * 60 + 30
RTH_CLOSE_MINUTE = 16 * 60
Z95 = 1.959963984540054

SOURCES = {
    "NQ_1m_short": {
        "path": Path("/workspace/user_nq_chart_exports/NQ1!_1_3.csv"),
        "interval_seconds": 60,
        "symbol_proxy": "NQ continuous chart export",
        "point_value_usd": 20.0,
    },
    "MNQ_5m_long_proxy": {
        "path": Path("/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv"),
        "interval_seconds": 300,
        "symbol_proxy": "MNQ standard 5m OHLC proxy (not NQ; $2/point)",
        "point_value_usd": 2.0,
    },
}


@dataclass(frozen=True)
class Bar:
    ts: int  # Unix epoch seconds at bar open
    o: float
    h: float
    l: float
    c: float


@dataclass(frozen=True)
class Signal:
    confirm_i: int
    pivot_i: int
    side: int  # +1 long, -1 short
    pivot_px: float
    in_zone: bool
    signal_kind: str


@dataclass
class Trade:
    trade_id: int
    side: int
    signal_i: int
    pivot_i: int
    signal_kind: str
    signal_pivot_px: float
    signal_in_zone: bool
    entry_i: int
    entry_ts: int
    entry_raw_open: float
    entry_fill: float
    entry_atr: float
    initial_stop: float
    tp1: float
    tp2: float
    tp3: float
    active_stop: float
    tp1_hit: bool = False
    tp2_hit: bool = False
    tp1_hit_ts: int | None = None
    tp2_hit_ts: int | None = None
    exit_i: int | None = None
    exit_ts: int | None = None
    exit_reason: str | None = None
    exit_trigger_px: float | None = None
    exit_fill: float | None = None
    raw_gross_points: float | None = None
    net_points: float | None = None
    net_usd: float | None = None


def round_tick(price: float) -> float:
    # Pine math.round on positive NQ/MNQ prices, to the nearest mintick.
    return math.floor(price / TICK + 0.5) * TICK


def parse_bars(path: Path, interval_seconds: int) -> list[Bar]:
    out: list[Bar] = []
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if "time" in row:
                ts = int(row["time"])
            else:
                ts = int(datetime.fromisoformat(row["ts"].replace("Z", "+00:00")).timestamp())
            out.append(Bar(ts, float(row["open"]), float(row["high"]),
                           float(row["low"]), float(row["close"])))
    if not out:
        raise ValueError(f"No bars in {path}")
    if any(b.h < max(b.o, b.c) or b.l > min(b.o, b.c) or b.h < b.l for b in out):
        raise ValueError(f"Invalid OHLC row in {path}")
    if any(out[i].ts >= out[i + 1].ts for i in range(len(out) - 1)):
        raise ValueError(f"Duplicate or unsorted timestamps in {path}")
    # Do not force contiguity: missing bars are retained and next available open
    # is the only executable next-bar proxy, with overnight/session entries blocked.
    return out


def atr_rma(bars: list[Bar], length: int) -> tuple[list[float], list[float]]:
    """Pine ta.atr(length) = ta.rma(ta.tr(true), length), with SMA seed."""
    tr: list[float] = []
    atr: list[float] = []
    seed: list[float] = []
    prev_close: float | None = None
    for b in bars:
        tr_i = b.h - b.l if prev_close is None else max(
            b.h - b.l, abs(b.h - prev_close), abs(b.l - prev_close))
        tr.append(tr_i)
        seed.append(tr_i)
        if len(seed) < length:
            atr.append(math.nan)
        elif len(seed) == length:
            a = sum(seed) / length
            atr.append(a)
        else:
            a = atr[-1] + (tr_i - atr[-1]) / length
            atr.append(a)
        prev_close = b.c
    return tr, atr


def rth_close_ts_for_open(ts: int) -> int:
    et = datetime.fromtimestamp(ts, timezone.utc).astimezone(TZ)
    close_h, close_m = EARLY_CLOSE_ET.get(et.date(), (16, 0))
    close = et.replace(hour=close_h, minute=close_m, second=0, microsecond=0)
    return int(close.astimezone(timezone.utc).timestamp())


def rth_open_ts_for_open(ts: int) -> int:
    et = datetime.fromtimestamp(ts, timezone.utc).astimezone(TZ)
    op = et.replace(hour=9, minute=30, second=0, microsecond=0)
    return int(op.astimezone(timezone.utc).timestamp())


def is_rth_open(ts: int) -> bool:
    et = datetime.fromtimestamp(ts, timezone.utc).astimezone(TZ)
    if et.weekday() >= 5:
        return False
    minute = et.hour * 60 + et.minute
    close_h, close_m = EARLY_CLOSE_ET.get(et.date(), (16, 0))
    close_minute = close_h * 60 + close_m
    return RTH_OPEN_MINUTE <= minute < close_minute


def session_dates(bars: list[Bar], interval_seconds: int) -> list[date]:
    found: set[date] = set()
    for b in bars:
        if is_rth_open(b.ts):
            found.add(datetime.fromtimestamp(b.ts, timezone.utc).astimezone(TZ).date())
        # Last 1m/5m close bar is part of the observed RTH date even though a
        # closing-time-open bar is excluded from entries on an early close.
        end = b.ts + interval_seconds
        et_end = datetime.fromtimestamp(end, timezone.utc).astimezone(TZ)
        if et_end.weekday() < 5 and et_end.hour * 60 + et_end.minute == EARLY_CLOSE_ET.get(et_end.date(), (16, 0))[0] * 60 + EARLY_CLOSE_ET.get(et_end.date(), (16, 0))[1]:
            found.add(et_end.date())
    return sorted(found)


def indicator_events(bars: list[Bar], interval_seconds: int) -> tuple[list[Signal], list[float], dict[str, int]]:
    """Compute causal ATR, N=2 pivots, and source-order Mobius zone tie-breaks."""
    _, atr = atr_rma(bars, ATR_LEN)
    true_ranges, _ = atr_rma(bars, 1)
    # Source Mobius zone width uses rounded SMA(TR, 5), not Wilder ATR.
    sma_tr = [math.nan] * len(bars)
    for i in range(ATR_LEN - 1, len(bars)):
        sma_tr[i] = sum(true_ranges[i - ATR_LEN + 1:i + 1]) / ATR_LEN

    supply_high = supply_atr = supply_stop = math.nan
    demand_low = demand_atr = demand_stop = math.nan
    signals: list[Signal] = []
    counts = Counter()
    trend_len = 5
    for i, b in enumerate(bars):
        current_atr = round_tick(sma_tr[i]) if not math.isnan(sma_tr[i]) else math.nan
        if i >= trend_len:
            higher_highs = sum(1 for j in range(i - trend_len + 1, i + 1)
                               if bars[j].h > bars[j - 1].h) >= 5
            higher_lows = sum(1 for j in range(i - trend_len + 1, i + 1)
                              if bars[j].l > bars[j - 1].l) >= 4
            lower_lows = sum(1 for j in range(i - trend_len + 1, i + 1)
                             if bars[j].l < bars[j - 1].l) >= 5
            lower_highs = sum(1 for j in range(i - trend_len + 1, i + 1)
                              if bars[j].h < bars[j - 1].h) >= 4
            if higher_highs and higher_lows and not math.isnan(current_atr):
                supply_high = b.h
                supply_atr = current_atr
                supply_stop = round_tick(max(bars[i - 1].l, supply_high - supply_atr * 0.7))
            elif not math.isnan(supply_high) and b.h > supply_high:
                supply_high = b.h
                if not math.isnan(supply_atr):
                    supply_stop = round_tick(max(bars[i - 1].l, supply_high - supply_atr * 0.7))
            if lower_lows and lower_highs and not math.isnan(current_atr):
                demand_low = b.l
                demand_atr = current_atr
                demand_stop = round_tick(min(bars[i - 1].h, demand_low + demand_atr * 0.7))
            elif not math.isnan(demand_low) and b.l < demand_low:
                demand_low = b.l
                if not math.isnan(demand_atr):
                    demand_stop = round_tick(min(bars[i - 1].h, demand_low + demand_atr * 0.7))

        if i < 2 * N_PIVOT or math.isnan(atr[i]) or atr[i] <= 0:
            continue
        pivot_high, pivot_low, pivot_i = confirmed_pivots_at(bars, i)
        if not pivot_high and not pivot_low:
            continue
        counts["confirmed_pivot_highs"] += int(pivot_high)
        counts["confirmed_pivot_lows"] += int(pivot_low)
        zone_tol = current_atr * 0.25 if not math.isnan(current_atr) else math.nan
        long_in_zone = (pivot_low and not any(math.isnan(x) for x in (demand_low, demand_stop, zone_tol))
                        and bars[pivot_i].l <= demand_stop + zone_tol
                        and bars[pivot_i].l >= demand_low - zone_tol)
        short_in_zone = (pivot_high and not any(math.isnan(x) for x in (supply_high, supply_stop, zone_tol))
                         and bars[pivot_i].h >= supply_stop - zone_tol
                         and bars[pivot_i].h <= supply_high + zone_tol)
        side = 0
        if pivot_low and pivot_high:
            if long_in_zone and not short_in_zone:
                side = 1
            elif short_in_zone and not long_in_zone:
                side = -1
            else:
                counts["ambiguous_dual_pivots_skipped"] += 1
        elif pivot_low:
            side = 1
        elif pivot_high:
            side = -1
        if side == 0:
            continue
        counts["source_selected_signals"] += 1
        signal = Signal(i, pivot_i, side,
                        bars[pivot_i].l if side > 0 else bars[pivot_i].h,
                        bool(long_in_zone if side > 0 else short_in_zone),
                        "pivot_low" if side > 0 else "pivot_high")
        signals.append(signal)
    counts["bars"] = len(bars)
    return signals, atr, dict(counts)


def adverse_fill(price: float, side: int, is_entry: bool) -> float:
    # 2 ticks adverse on every executed side; entry buys high/sells low,
    # exits close the position in the adverse opposite direction.
    signed = side if is_entry else -side
    return round_tick(price + signed * SLIPPAGE_TICKS_PER_SIDE * TICK)


def close_trade(trade: Trade, bars: list[Bar], i: int, raw_exit_px: float,
                reason: str, point_value: float, interval_seconds: int) -> None:
    trade.exit_i = i
    trade.exit_ts = bars[i].ts + interval_seconds
    trade.exit_reason = reason
    trade.exit_trigger_px = raw_exit_px
    trade.exit_fill = adverse_fill(raw_exit_px, trade.side, is_entry=False)
    trade.raw_gross_points = trade.side * (trade.exit_fill - trade.entry_fill)
    trade.net_points = trade.raw_gross_points - (
        2.0 * COMMISSION_PER_SIDE_USD / point_value)
    trade.net_usd = trade.net_points * point_value


def target_touched(bar: Bar, target: float, side: int) -> bool:
    return bar.h >= target if side > 0 else bar.l <= target


def confirmed_pivots_at(bars: list[Bar], i: int) -> tuple[bool, bool, int | None]:
    """Return pivot-high/pivot-low signals knowable at bar i for N=2."""
    if i < 2 * N_PIVOT:
        return False, False, None
    pivot_i = i - N_PIVOT
    start = i - 2 * N_PIVOT
    high_window = [bars[j].h for j in range(start, i + 1)]
    low_window = [bars[j].l for j in range(start, i + 1)]
    return (bars[pivot_i].h == max(high_window),
            bars[pivot_i].l == min(low_window), pivot_i)


def process_open_trade(trade: Trade, bars: list[Bar], i: int, interval_seconds: int,
                       point_value: float) -> str | None:
    """Use only the stop active at bar open to resolve this bar, then update state.

    If active stop and any target are both touched in one OHLC bar, stop wins.
    TP/BE/trail state learned from this bar is active from the next bar only.
    TP1/TP2 do not reduce quantity; TP3, stop, RTH close, and sample end are
    the only terminal outcomes.
    """
    b = bars[i]
    side = trade.side
    old_tp2 = trade.tp2_hit
    stop = trade.active_stop

    # Gap-through stop: stop market executes from the opening auction, worse of
    # open/stop for the position, then another 2 ticks adverse.
    if side > 0 and b.o <= stop:
        close_trade(trade, bars, i, min(b.o, stop), "stop_gap", point_value, interval_seconds)
        return "stop_gap"
    if side < 0 and b.o >= stop:
        close_trade(trade, bars, i, max(b.o, stop), "stop_gap", point_value, interval_seconds)
        return "stop_gap"

    stop_touched = b.l <= stop if side > 0 else b.h >= stop
    tp1_touched = target_touched(b, trade.tp1, side)
    tp2_touched = target_touched(b, trade.tp2, side)
    tp3_touched = target_touched(b, trade.tp3, side)

    # Conservative unresolved OHLC path: a live stop is assumed to hit before
    # TP1/TP2/TP3 when both stop and a target lie inside the same bar.
    if stop_touched:
        prior_stage = "after_tp2" if old_tp2 else ("after_tp1" if trade.tp1_hit else "initial")
        close_trade(trade, bars, i, stop, f"stop_{prior_stage}", point_value, interval_seconds)
        return f"stop_{prior_stage}"

    if tp1_touched and not trade.tp1_hit:
        trade.tp1_hit = True
        trade.tp1_hit_ts = b.ts + interval_seconds
    if tp2_touched and not trade.tp2_hit:
        trade.tp2_hit = True
        trade.tp2_hit_ts = b.ts + interval_seconds

    # TP3 is terminal. Stop-first above resolves same-bar stop+TP3 ambiguity.
    if tp3_touched:
        close_trade(trade, bars, i, trade.tp3, "tp3", point_value, interval_seconds)
        return "tp3"

    # Transitions from this completed bar take effect only on the next bar.
    if BE_AFTER_TP1 and trade.tp1_hit:
        trade.active_stop = max(trade.active_stop, trade.entry_fill) if side > 0 else min(trade.active_stop, trade.entry_fill)
    if TRAIL_AFTER_TP2 and trade.tp2_hit:
        trail = b.h - trade.entry_atr * TRAIL_MULT if side > 0 else b.l + trade.entry_atr * TRAIL_MULT
        trail = round_tick(trail)
        trade.active_stop = max(trade.active_stop, trail) if side > 0 else min(trade.active_stop, trail)

    close_ts = rth_close_ts_for_open(b.ts)
    if is_rth_open(b.ts) and b.ts + interval_seconds >= close_ts:
        close_trade(trade, bars, i, b.c, "rth_close", point_value, interval_seconds)
        return "rth_close"
    return None


def run_ledger(bars: list[Bar], interval_seconds: int, point_value: float,
               source_label: str) -> dict[str, Any]:
    signals, atr, ind_counts = indicator_events(bars, interval_seconds)
    by_confirm: dict[int, Signal] = {s.confirm_i: s for s in signals}
    if len(by_confirm) != len(signals):
        raise AssertionError("Expected no more than one selected source signal per confirmation bar")
    all_trades: list[Trade] = []
    counts = Counter(ind_counts)
    position: Trade | None = None
    last_entry_ts: int | None = None
    trade_id = 0

    for i, b in enumerate(bars):
        # Position entered at this bar open is created when its prior bar close
        # scheduled it. For simple causal ordering, the scheduled record lives in
        # pending and is filled here before current-bar OHLC exit evaluation.
        # pending is local state set at the end of the prior iteration.
        if i == 0:
            pending: tuple[Signal, int] | None = None

        if pending is not None and pending[1] == i:
            sig, _ = pending
            pending = None
            trade_id += 1
            fill = adverse_fill(b.o, sig.side, is_entry=True)
            use_atr = atr[sig.confirm_i]
            stop = round_tick(fill - sig.side * SL_MULT * use_atr)
            tp1 = round_tick(fill + sig.side * TP_MULTS[0] * use_atr)
            tp2 = round_tick(fill + sig.side * TP_MULTS[1] * use_atr)
            tp3 = round_tick(fill + sig.side * TP_MULTS[2] * use_atr)
            position = Trade(
                trade_id=trade_id, side=sig.side, signal_i=sig.confirm_i,
                pivot_i=sig.pivot_i, signal_kind=sig.signal_kind,
                signal_pivot_px=sig.pivot_px, signal_in_zone=sig.in_zone,
                entry_i=i, entry_ts=b.ts, entry_raw_open=b.o, entry_fill=fill,
                entry_atr=use_atr, initial_stop=stop, tp1=tp1, tp2=tp2, tp3=tp3,
                active_stop=stop,
            )
            last_entry_ts = b.ts
            counts["filled_entries"] += 1

        if position is not None:
            done = process_open_trade(position, bars, i, interval_seconds, point_value)
            if done is not None:
                all_trades.append(position)
                position = None

        sig = by_confirm.get(i)
        if sig is None:
            continue
        counts["all_rth_confirmation_signals"] += int(is_rth_open(b.ts + interval_seconds))
        if position is not None:
            counts["signals_ignored_while_occupied"] += 1
            continue
        if i + 1 >= len(bars):
            counts["signals_without_next_bar"] += 1
            continue
        nb = bars[i + 1]
        signal_et = datetime.fromtimestamp(b.ts + interval_seconds, timezone.utc).astimezone(TZ)
        next_et = datetime.fromtimestamp(nb.ts, timezone.utc).astimezone(TZ)
        if not is_rth_open(nb.ts) or next_et.date() != signal_et.date():
            counts["signals_rejected_next_open_outside_rth"] += 1
            continue
        if last_entry_ts is not None and nb.ts - last_entry_ts < COOLDOWN_MINUTES * 60:
            counts["signals_rejected_cooldown"] += 1
            continue
        counts["eligible_entries_scheduled"] += 1
        pending = (sig, i + 1)

    # End-of-sample is an explicit terminal exit for any remaining open trade.
    if position is not None:
        i = len(bars) - 1
        close_trade(position, bars, i, bars[i].c, "end_of_sample", point_value, interval_seconds)
        all_trades.append(position)
        position = None
        counts["end_of_sample_forced_exits"] += 1
    if pending is not None:
        counts["pending_entries_unfilled_at_sample_end"] += 1

    # Terminal accounting invariant: one and only one exit per filled trade.
    if any(t.exit_reason is None or t.exit_ts is None or t.net_usd is None for t in all_trades):
        raise AssertionError("Nonterminal trade in ledger")
    if len(all_trades) != counts["filled_entries"]:
        raise AssertionError(f"Filled ({counts['filled_entries']}) != terminal ledger ({len(all_trades)})")
    if any(t.entry_i != t.signal_i + 1 for t in all_trades):
        raise AssertionError("A trade did not fill at the next available recorded bar open")
    if any(t.signal_i - t.pivot_i != N_PIVOT for t in all_trades):
        raise AssertionError("A trade used a pivot before its two right-side bars confirmed")
    counts["terminal_trades"] = len(all_trades)
    counts["trade_count_reconciles"] = int(counts["filled_entries"] == counts["terminal_trades"])
    counts["next_open_entry_index_checks_passed"] = sum(t.entry_i == t.signal_i + 1 for t in all_trades)
    counts["two_right_bar_confirmation_checks_passed"] = sum(t.signal_i - t.pivot_i == N_PIVOT for t in all_trades)

    days = session_dates(bars, interval_seconds)
    split_i = max(1, min(len(days) - 1, int(len(days) * 0.70))) if len(days) > 1 else 1
    split_date = days[split_i] if split_i < len(days) else None
    trade_dicts = [trade_to_dict(t, bars, interval_seconds) for t in all_trades]
    full = summarize(all_trades, days, point_value, None, None)
    train = summarize(all_trades, days, point_value, None, split_date)
    later = summarize(all_trades, days, point_value, split_date, None)
    weekly = weekly_summary(all_trades, days)
    return {
        "source": source_label,
        "bars": len(bars),
        "first_bar_utc": datetime.fromtimestamp(bars[0].ts, timezone.utc).isoformat(),
        "last_bar_utc": datetime.fromtimestamp(bars[-1].ts, timezone.utc).isoformat(),
        "interval_seconds": interval_seconds,
        "observed_rth_sessions": len(days),
        "first_rth_date_et": days[0].isoformat() if days else None,
        "last_rth_date_et": days[-1].isoformat() if days else None,
        "chronological_split": {
            "rule": "floor(70% of observed RTH dates) train, remainder later; trades assigned by entry ET date",
            "train_sessions": split_i,
            "later_sessions": len(days) - split_i,
            "later_start_date_et": split_date.isoformat() if split_date else None,
        },
        "parameters": {
            "pivot_left_right_bars": N_PIVOT,
            "trade_pivot_plateaus": "ties count when candidate equals the full five-bar extreme",
            "atr": "Wilder RMA of true range, length 5, seeded with first five true ranges",
            "initial_stop_atr": SL_MULT,
            "tp1_atr": TP_MULTS[0],
            "tp2_atr": TP_MULTS[1],
            "tp3_atr_terminal": TP_MULTS[2],
            "break_even_after_tp1": BE_AFTER_TP1,
            "trail_after_tp2": TRAIL_AFTER_TP2,
            "trail_distance_atr": TRAIL_MULT,
            "trail_atr_basis": "ATR(5) captured at signal confirmation; held fixed per trade, as pasted source",
            "cooldown_minutes_between_filled_entries": COOLDOWN_MINUTES,
            "one_position_at_a_time": True,
            "no_partial_exits": True,
            "entry": "confirmed pivot signal at bar close; fill next available recorded bar open, with 2 adverse ticks",
            "exit_scan": "entry bar is scanned because the next-open fill is live at that bar open",
            "ambiguous_ohlc_order": "active stop first; target/BE/trail states learned from bar i only affect bar i+1",
            "rth": "weekday ET 09:30 to close; explicit 2026-09-07 close at 13:00 ET from the user's supplied NQ tape setup",
            "slippage": "2 adverse ticks on each executed side, including terminal target exits; target exit haircut is deliberately conservative",
            "commission_per_side_usd": COMMISSION_PER_SIDE_USD,
            "point_value_usd": point_value,
            "tick_size_points": TICK,
        },
        "event_counts": dict(counts),
        "metrics": {"full": full, "train": train, "later": later},
        "weekly": weekly,
        "terminal_exit_reasons": dict(Counter(t.exit_reason for t in all_trades)),
        "terminal_trade_count": len(all_trades),
        "trade_ledger": trade_dicts,
    }


def et_date(ts: int) -> date:
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(TZ).date()


def trade_to_dict(t: Trade, bars: list[Bar], interval_seconds: int) -> dict[str, Any]:
    def iso(ts: int | None) -> str | None:
        return datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts is not None else None
    return {
        "trade_id": t.trade_id,
        "side": "long" if t.side > 0 else "short",
        "signal_kind": t.signal_kind,
        "signal_pivot_price": round(t.signal_pivot_px, 4),
        "signal_in_zone": t.signal_in_zone,
        "pivot_bar_open_utc": iso(bars[t.pivot_i].ts),
        "confirm_bar_open_utc": iso(bars[t.signal_i].ts),
        "signal_confirmed_utc": iso(bars[t.signal_i].ts + interval_seconds),
        "entry_bar_open_utc": iso(t.entry_ts),
        "entry_date_et": et_date(t.entry_ts).isoformat(),
        "entry_raw_open": round(t.entry_raw_open, 4),
        "entry_fill_after_slippage": round(t.entry_fill, 4),
        "entry_atr": round(t.entry_atr, 4),
        "initial_stop": round(t.initial_stop, 4),
        "tp1": round(t.tp1, 4),
        "tp2": round(t.tp2, 4),
        "tp3": round(t.tp3, 4),
        "tp1_hit": t.tp1_hit,
        "tp1_first_observed_at_bar_close_utc": iso(t.tp1_hit_ts),
        "tp2_hit": t.tp2_hit,
        "tp2_first_observed_at_bar_close_utc": iso(t.tp2_hit_ts),
        "exit_bar_open_utc": iso(bars[t.exit_i].ts) if t.exit_i is not None else None,
        "exit_bar_close_utc": iso(t.exit_ts),
        "exit_time_precision": ("opening-gap model" if t.exit_reason == "stop_gap" else "bar-close bookkeeping; exact intrabar touch time unknown"),
        "exit_date_et": et_date(t.exit_ts).isoformat() if t.exit_ts is not None else None,
        "exit_reason": t.exit_reason,
        "exit_trigger_price": round(t.exit_trigger_px, 4) if t.exit_trigger_px is not None else None,
        "exit_fill_after_slippage": round(t.exit_fill, 4) if t.exit_fill is not None else None,
        "gross_points_after_slippage": round(t.raw_gross_points, 4) if t.raw_gross_points is not None else None,
        "net_points_after_fees": round(t.net_points, 4) if t.net_points is not None else None,
        "net_usd_after_fees": round(t.net_usd, 2) if t.net_usd is not None else None,
    }


def wilson_interval(wins: int, n: int) -> dict[str, float | None]:
    if n <= 0:
        return {"low_pct": None, "high_pct": None}
    p = wins / n
    z2 = Z95 * Z95
    denom = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denom
    half = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return {"low_pct": 100 * max(0.0, center - half), "high_pct": 100 * min(1.0, center + half)}


def summarize(trades: list[Trade], days: list[date], point_value: float,
              start: date | None, end: date | None) -> dict[str, Any]:
    selected = [t for t in trades if (start is None or et_date(t.entry_ts) >= start)
                and (end is None or et_date(t.entry_ts) < end)]
    session_subset = [d for d in days if (start is None or d >= start) and (end is None or d < end)]
    net = [float(t.net_usd) for t in selected]
    wins = sum(x > 0 for x in net)
    losses = sum(x < 0 for x in net)
    gross_wins = sum(x for x in net if x > 0)
    gross_losses = -sum(x for x in net if x < 0)
    eq = peak = max_dd = 0.0
    for t in sorted(selected, key=lambda x: (x.exit_ts or 0, x.trade_id)):
        eq += float(t.net_usd)
        peak = max(peak, eq)
        max_dd = max(max_dd, peak - eq)
    observed_weeks = {(d.isocalendar().year, d.isocalendar().week) for d in session_subset}
    return {
        "sessions": len(session_subset),
        "trades": len(selected),
        "terminal_results": len(selected),
        "wins_net_after_costs": wins,
        "losses_net_after_costs": losses,
        "win_rate_pct": 100 * wins / len(selected) if selected else None,
        "win_rate_wilson_95_pct": wilson_interval(wins, len(selected)),
        "profit_factor_net_after_costs": gross_wins / gross_losses if gross_losses > 0 else None,
        "sum_positive_net_trade_pnl_usd": round(gross_wins, 2),
        "sum_negative_net_trade_pnl_abs_usd": round(gross_losses, 2),
        "net_usd": round(sum(net), 2),
        "expectancy_net_usd_per_trade": round(sum(net) / len(net), 2) if net else None,
        "max_closed_equity_drawdown_usd": round(max_dd, 2),
        "trades_per_observed_iso_week": len(selected) / len(observed_weeks) if observed_weeks else None,
        "observed_iso_weeks": len(observed_weeks),
        "weekly_trade_counts": weekly_counts(selected, observed_weeks),
        "exit_reasons": dict(Counter(t.exit_reason for t in selected)),
        "accounting_check": {
            "trades_equal_terminal_results": len(selected) == sum(t.exit_reason is not None for t in selected),
            "win_plus_loss_plus_zero_equals_trades": wins + losses + sum(x == 0 for x in net) == len(selected),
        },
    }


def weekly_counts(trades: list[Trade], weeks: set[tuple[int, int]]) -> list[dict[str, int]]:
    counts = Counter((et_date(t.entry_ts).isocalendar().year, et_date(t.entry_ts).isocalendar().week)
                     for t in trades)
    return [{"iso_year": y, "iso_week": w, "trades": counts.get((y, w), 0)}
            for y, w in sorted(weeks)]


def weekly_summary(trades: list[Trade], days: list[date]) -> dict[str, Any]:
    weeks = {(d.isocalendar().year, d.isocalendar().week) for d in days}
    rows = weekly_counts(trades, weeks)
    vals = [x["trades"] for x in rows]
    return {
        "week_definition": "ET ISO week; include all weeks with at least one observed RTH date, including partial edge weeks",
        "observed_weeks": len(rows),
        "total_trades": sum(vals),
        "trades_per_observed_week": sum(vals) / len(vals) if vals else None,
        "median_trades_per_observed_week": statistics.median(vals) if vals else None,
        "weeks_with_at_least_3_trades": sum(v >= 3 for v in vals),
        "weekly_counts": rows,
    }


def run_self_tests() -> list[str]:
    checks: list[str] = []

    # Confirmed pivot: a center high can only signal two bars later.
    hs = [100.0, 101.0, 105.0, 103.0, 102.0]
    ls = [98.0, 99.0, 100.0, 99.5, 99.0]
    pivot_bars = [Bar(j * 60, 100, hs[j], ls[j], 100) for j in range(5)]
    assert confirmed_pivots_at(pivot_bars, 3) == (False, False, None)
    high_confirmed, _, pivot_i = confirmed_pivots_at(pivot_bars, 4)
    assert high_confirmed and pivot_i == 2 and hs[pivot_i] == max(hs)
    checks.append("pivot_is_confirmed_only_after_two_right_bars")

    # OHLC path ambiguity: existing stop wins if stop and TP3 both touched.
    bars = [Bar(0, 100, 121, 89, 105)]
    tr = Trade(1, 1, 0, 0, "pivot_low", 100, False, 0, 0, 100, 100, 10,
               90, 115, 125, 140, 90)
    exit_code = process_open_trade(tr, bars, 0, 60, 20)
    assert exit_code == "stop_initial" and tr.exit_reason == "stop_initial"
    checks.append("active_stop_wins_same_bar_stop_and_target")

    # TP1/TP2 states update after the bar and cannot retroactively stop within it.
    bars = [Bar(0, 100, 130, 101, 120), Bar(60, 121, 122, 110, 111)]
    tr = Trade(2, 1, 0, 0, "pivot_low", 100, False, 0, 0, 100, 100, 10,
               90, 115, 125, 140, 90)
    first = process_open_trade(tr, bars, 0, 60, 20)
    assert first is None and tr.tp1_hit and tr.tp2_hit and tr.active_stop == 120
    # On bar 2, if the newly active trail/BE is crossed, it is a legitimate exit.
    second = process_open_trade(tr, bars, 1, 60, 20)
    assert second == "stop_after_tp2"
    checks.append("tp_be_and_trail_changes_apply_from_next_bar")

    # Next-open fill/slippage is distinct from signal close and in the expected direction.
    assert adverse_fill(100.0, 1, True) == 100.5
    assert adverse_fill(100.0, -1, True) == 99.5
    checks.append("next_open_fill_has_two_ticks_adverse_slippage")

    # Gap-through stop uses opening price, not the stale stop trigger.
    bars = [Bar(0, 88, 95, 87, 90)]
    tr = Trade(3, 1, 0, 0, "pivot_low", 100, False, 0, 0, 100, 100, 10,
               90, 115, 125, 140, 90)
    gap_code = process_open_trade(tr, bars, 0, 60, 20)
    assert gap_code == "stop_gap" and tr.exit_trigger_px == 88
    checks.append("gap_stop_fills_from_open_before_slippage")

    # Sample-end path closes every terminal trade exactly once.
    fake_trade = Trade(4, 1, 0, 0, "pivot_low", 100, False, 0, 0, 100, 100, 10,
                       90, 115, 125, 140, 90)
    close_trade(fake_trade, [Bar(0, 100, 101, 99, 100)], 0, 100,
                "end_of_sample", 20, 60)
    assert fake_trade.exit_reason == "end_of_sample" and fake_trade.net_usd is not None
    checks.append("forced_terminal_exit_records_pnl")

    # Every generated trade is also hard-checked by run_ledger to enter at the
    # next recorded bar open, and signal index must be two bars after its pivot.
    assert confirmed_pivots_at(pivot_bars, 3)[2] is None
    checks.append("pivot_confirmation_waits_for_two_right_bars")
    checks.append("ledger_enforces_next_recorded_bar_open_entry")
    return checks


def main() -> None:
    checks = run_self_tests()
    results: dict[str, Any] = {
        "study": "Causal locked-default Mobius confirmed-pivot trade ledger",
        "self_tests": checks,
        "self_tests_passed": len(checks),
        "sources": {},
    }
    for label, spec in SOURCES.items():
        path = spec["path"]
        bars = parse_bars(path, spec["interval_seconds"])
        source = {
            "path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "rows": len(bars),
            "instrument_proxy": spec["symbol_proxy"],
            "interval_seconds": spec["interval_seconds"],
            "point_value_usd": spec["point_value_usd"],
        }
        replay = run_ledger(bars, spec["interval_seconds"], spec["point_value_usd"], label)
        results["sources"][label] = {**source, "replay": replay}
        ledger_path = OUT / f"trades_{label.lower()}.csv"
        rows = replay["trade_ledger"]
        if rows:
            with ledger_path.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        else:
            ledger_path.write_text("trade_id\n")
        # Also preserve weekly tables independently for easy audit.
        weekly_path = OUT / f"weekly_{label.lower()}.csv"
        with weekly_path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["iso_year", "iso_week", "trades"], lineterminator="\n")
            writer.writeheader()
            writer.writerows(replay["weekly"]["weekly_counts"])
    result_path = OUT / "results.json"
    result_path.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "self_tests": checks,
        "sources": {
            k: {
                "bars": v["rows"],
                "sessions": v["replay"]["observed_rth_sessions"],
                "metrics": v["replay"]["metrics"],
                "weekly": {x: v["replay"]["weekly"][x] for x in (
                    "observed_weeks", "total_trades", "trades_per_observed_week",
                    "weeks_with_at_least_3_trades")},
                "events": v["replay"]["event_counts"],
                "terminal_exit_reasons": v["replay"]["terminal_exit_reasons"],
            } for k, v in results["sources"].items()
        },
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
