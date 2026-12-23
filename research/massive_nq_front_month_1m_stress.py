"""Frozen ICARUS candidate replay on a Massive NQ single-contract 1m export.

This is a cross-source stress replay, not an untouched final holdout: the same
calendar period was previously examined with coarser Yahoo 5m data. Raw Massive
bars stay outside this repository. The default stops NQZ6 on 2026-12-11, before
the front-month liquidity shifted to NQH7. Run with:

    python -B research/massive_nq_front_month_1m_stress.py

The default path is a local export assembled from Massive futures aggregate
tables for NQZ6 (through its 2026-12-18 expiry) and NQH7 (2026-12-21 onward).
The primary result uses NQZ6 only to avoid stitching across the contract roll.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

import nq_1m_supertrend_ride_research as rr


DEFAULT_SOURCE = Path(
    "/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv"
)
DEFAULT_OUTPUT = Path(
    "research/massive_nq_1m_stress_NQZ6_2026-10-01_to_2026-12-11.json"
)
CONTRACT = "NQZ6"
ATR_LENGTH = 14
ATR_FACTOR = 3.5
TARGET_POINTS = 20.0
MAX_INITIAL_RISK_POINTS = 80.0
COOLDOWN_MINUTES = 360
EARLY_CLOSES_ET = {
    date(2025, 1, 20): time(13, 0),
    date(2025, 2, 17): time(13, 0),
    date(2025, 5, 26): time(13, 0),
    date(2025, 6, 19): time(13, 0),
    date(2025, 7, 3): time(13, 15),
    date(2025, 7, 4): time(13, 0),
    date(2025, 9, 1): time(13, 0),
    date(2025, 11, 27): time(13, 0),
    date(2025, 11, 28): time(13, 15),
    date(2025, 12, 24): time(13, 15),
    date(2026, 1, 19): time(13, 0),
    date(2026, 2, 16): time(13, 0),
    date(2026, 5, 25): time(13, 0),
    date(2026, 7, 3): time(13, 0),
    date(2026, 9, 7): time(13, 0),
    date(2026, 11, 26): time(13, 0),
    date(2026, 11, 27): time(13, 15),
}
TICK = 0.25
FILL_COSTS = {"slippage_ticks": 2, "point_value": 20.0}
COMMISSION = 2.50
MARGIN_PERCENT = 10
INITIAL_CAPITAL = 100_000


def load_contract(path: Path, ticker: str, start_session: date,
                  end_session: date) -> tuple[list[rr.Bar], dict[str, Any]]:
    bars: list[rr.Bar] = []
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"time", "ticker", "open", "high", "low", "close"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"CSV needs columns {sorted(required)}")
        for row in reader:
            if row["ticker"] != ticker:
                continue
            session_day = date.fromisoformat(row["session_end_date"])
            if session_day < start_session or session_day > end_session:
                continue
            bars.append(rr.Bar(
                int(row["time"]),
                float(row["open"]),
                float(row["high"]),
                float(row["low"]),
                float(row["close"]),
            ))
    if not bars:
        raise ValueError(f"No rows for contract {ticker} in {path}")
    duplicate_ts = len(bars) - len({bar.ts for bar in bars})
    non_monotone = sum(bars[i].ts <= bars[i - 1].ts for i in range(1, len(bars)))
    if duplicate_ts or non_monotone:
        raise ValueError(
            f"Invalid timestamps for {ticker}: duplicates={duplicate_ts}, "
            f"nonmonotone={non_monotone}"
        )
    gaps = [bars[i].ts - bars[i - 1].ts for i in range(1, len(bars))]
    first = datetime.fromtimestamp(bars[0].ts, timezone.utc)
    last = datetime.fromtimestamp(bars[-1].ts, timezone.utc)
    return bars, {
        "provider": "Massive futures aggregates",
        "endpoint": "/futures/v1/aggs/{ticker}",
        "interval": "1min",
        "contract": ticker,
        "source_file": str(path.resolve()),
        "source_file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows_for_contract": len(bars),
        "session_end_date_start": start_session.isoformat(),
        "session_end_date_end": end_session.isoformat(),
        "first_bar_utc": first.isoformat(),
        "last_bar_utc": last.isoformat(),
        "median_gap_seconds": sorted(gaps)[len(gaps) // 2] if gaps else None,
        "max_gap_seconds": max(gaps) if gaps else None,
        "duplicate_timestamps": duplicate_ts,
    }


def aggregate_utc(raw: list[rr.Bar], minutes: int) -> list[rr.Bar]:
    span = minutes * 60
    groups: dict[int, list[rr.Bar]] = defaultdict(list)
    for bar in raw:
        groups[(bar.ts // span) * span].append(bar)
    return [
        rr.Bar(ts, group[0].o, max(b.h for b in group),
               min(b.l for b in group), group[-1].c)
        for ts, group in sorted(groups.items())
    ]


def build_frozen_signals(raw: list[rr.Bar]) -> tuple[
        dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], dict[str, Any]]:
    directions, lines = rr.supertrend(raw, ATR_LENGTH, ATR_FACTOR)
    ha20 = rr.heikin_ashi_bars(aggregate_utc(raw, 20))
    htf_directions, _ = rr.supertrend(ha20, ATR_LENGTH, ATR_FACTOR)
    htf_ends = [bar.ts + 20 * 60 for bar in ha20]
    mapped_htf = [
        htf_directions[bisect.bisect_right(htf_ends, bar.ts) - 1]
        if bisect.bisect_right(htf_ends, bar.ts) > 0 else None
        for bar in raw
    ]
    st_context = {
        bar.ts: (directions[i], lines[i])
        for i, bar in enumerate(raw)
    }
    signals: dict[int, rr.Signal] = {}
    for i in range(1, len(raw)):
        if (directions[i] is None or directions[i - 1] is None
                or lines[i] is None or directions[i] == directions[i - 1]):
            continue
        signals[raw[i].ts] = rr.Signal(
            raw[i].ts, int(directions[i]), float(lines[i]),
            ((20, mapped_htf[i]),),
        )
    return signals, st_context, {
        "entry_signal": f"confirmed 1m Supertrend({ATR_LENGTH}, {ATR_FACTOR}) flip",
        "gate": "previous completed 20m Heikin Ashi Supertrend, derived from 1m standard OHLC",
        "one_minute_ready_bars": sum(value is not None for value in directions),
        "one_minute_flip_signals": len(signals),
        "mapped_20m_ready_bars": sum(value is not None for value in mapped_htf),
    }


def simulate_pine_orders(raw: list[rr.Bar], signals: dict[int, rr.Signal],
                         st_context: dict[int, tuple[int | None, float | None]],
                         *, target_points: float = TARGET_POINTS,
                         max_initial_risk_points: float = MAX_INITIAL_RISK_POINTS,
                         cooldown_minutes: int = COOLDOWN_MINUTES,
                         gates: tuple[int, ...] = (20,),
                         break_even_trigger_points: float | None = None,
                         break_even_lock_points: float = 0.0,
                         max_hold_minutes: int | None = None,
                         ) -> tuple[list[rr.Trade], dict[str, Any]]:
    """Frozen extended-chart variant of f82d3d6's simulate_pine_order_model.

    This branch's Pine tracks actual fill times and carries the submitted
    session deadline through chart gaps. Prices come from standard bars.
    """
    if break_even_trigger_points is not None and break_even_trigger_points <= 0:
        raise ValueError("break_even_trigger_points must be positive or None")
    if break_even_lock_points < 0:
        raise ValueError("break_even_lock_points must be nonnegative")
    if break_even_trigger_points is None and break_even_lock_points:
        raise ValueError("break_even_lock_points requires a break-even trigger")
    if max_hold_minutes is not None and max_hold_minutes <= 0:
        raise ValueError("max_hold_minutes must be positive or None")
    trades: list[rr.Trade] = []
    pos = pending = last_entry = deadline = None
    different_stops = 0
    max_margin = 0.0
    min_headroom = None
    equity = INITIAL_CAPITAL
    for bar in raw:
        closed = False
        rebase_stop = None
        if pending is not None:
            signal, signal_close, enter = pending
            pending = None
            if pos is not None:
                trades.append(rr.close_trade(pos, bar.ts, bar.o, "supertrend_flip", **FILL_COSTS))
                equity += trades[-1].pnl
                pos = None
                closed = True
            if enter:
                pos = rr.open_trade(signal, bar, target_points, max_initial_risk_points,
                                    commission_per_side=COMMISSION, **FILL_COSTS)
                if break_even_trigger_points is not None:
                    pos["break_even_active"] = False
                last_entry = bar.ts
                margin = pos["entry"] * FILL_COSTS["point_value"] * MARGIN_PERCENT / 100
                max_margin = max(max_margin, margin)
                headroom = equity - COMMISSION - margin
                min_headroom = headroom if min_headroom is None else min(min_headroom, headroom)

                # Pine attaches loss ticks at submission. Rebase to the actual
                # fill and signal Supertrend only if the first bar survives.
                side = signal.direction
                projected = signal_close + side * 2 * TICK
                distance = side * (projected - signal.st_line)
                risk = min(distance, max_initial_risk_points) if distance > 0 else max_initial_risk_points
                loss_ticks = max(1, math.ceil(risk / TICK - 1e-10))
                rebase_stop = pos["stop"]
                pos["stop"] = pos["entry"] - side * loss_ticks * TICK
                different_stops += pos["stop"] != rebase_stop

        if (pos is not None and max_hold_minutes is not None
                and rr.is_rth(bar.ts)
                and bar.ts - pos["entry_ts"] >= max_hold_minutes * 60):
            trade = rr.time_exit_at_open(
                pos, bar, slippage_ticks=FILL_COSTS["slippage_ticks"],
                point_value=FILL_COSTS["point_value"]
            )
            if pos.get("break_even_active") and trade.exit_reason == "stop":
                trade.exit_reason = "break_even_stop"
            trades.append(trade)
            equity += trade.pnl
            pos = None
            closed = True

        if pos is not None:
            trade = rr.touch_exit(pos, bar, **FILL_COSTS)
            if trade is not None:
                if pos.get("break_even_active") and trade.exit_reason == "stop":
                    trade.exit_reason = "break_even_stop"
                trades.append(trade)
                equity += trade.pnl
                pos = None
                closed = True
            elif rebase_stop is not None:
                pos["stop"] = rebase_stop

        now = bar.ts + 60
        if deadline is not None and now >= deadline:
            if pos is not None:
                trades.append(rr.close_trade(pos, now, bar.c, "session_close", **FILL_COSTS))
                equity += trades[-1].pnl
                pos = None
            deadline = None
            continue
        if pos is None:
            deadline = None

        signal = signals.get(bar.ts)
        if signal is not None and not closed:
            local = rr.et_datetime(bar.ts)
            close = EARLY_CLOSES_ET.get(local.date(), time(16, 0))
            cutoff = int(datetime.combine(local.date(), close, tzinfo=rr.ET).timestamp())
            opposite = pos is not None and signal.direction != pos["direction"]
            if rr.is_rth(now) and now < cutoff - 60 and (opposite or pos is None):
                spaced = last_entry is None or now - last_entry >= cooldown_minutes * 60
                enter = spaced and rr.gate_pass(signal, gates)
                if enter or opposite:
                    pending = signal, bar.c, enter
                    deadline = cutoff
                    continue
        if pos is not None:
            direction, line = st_context[bar.ts]
            if direction == pos["direction"] and line is not None:
                if direction > 0 and line < bar.c:
                    pos["stop"] = max(pos["stop"], rr.floor_tick(line))
                elif direction < 0 and line > bar.c:
                    pos["stop"] = min(pos["stop"], rr.ceil_tick(line))
            if break_even_trigger_points is not None:
                favorable_excursion = (
                    bar.h - pos["entry"] if pos["direction"] > 0
                    else pos["entry"] - bar.l
                )
                if favorable_excursion >= break_even_trigger_points:
                    pos["break_even_active"] = True
                if pos.get("break_even_active"):
                    break_even_stop = (
                        pos["entry"] + pos["direction"] * break_even_lock_points
                    )
                    if pos["direction"] > 0:
                        pos["stop"] = max(pos["stop"], rr.floor_tick(break_even_stop))
                    else:
                        pos["stop"] = min(pos["stop"], rr.ceil_tick(break_even_stop))
    return trades, {
        "first_bar_stops_differing_from_fill_based": different_stops,
        "max_estimated_entry_margin_usd": max_margin,
        "min_estimated_entry_margin_headroom_usd": min_headroom,
        "open_position_at_end": pos is not None,
        "pending_order_at_end": pending is not None,
    }


def wilson_interval(wins: int, n: int, z: float = 1.959963984540054) -> tuple[float | None, float | None]:
    if n <= 0:
        return None, None
    p = wins / n
    z2 = z * z
    denominator = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denominator
    radius = z * math.sqrt((p * (1 - p) + z2 / (4 * n)) / n) / denominator
    return 100 * (center - radius), 100 * (center + radius)


def complete_week_counts(trades: list[rr.Trade], session_days: list[date]) -> list[dict[str, Any]]:
    if not session_days:
        return []
    first = session_days[0]
    last = session_days[-1]
    first_monday = first - timedelta(days=first.weekday())
    if first.weekday() != 0:
        first_monday += timedelta(days=7)
    last_monday = last - timedelta(days=last.weekday())
    if last.weekday() < 4:
        last_monday -= timedelta(days=7)
    entries: Counter[tuple[int, int]] = Counter()
    for trade in trades:
        local_day = rr.et_datetime(trade.entry_ts).date()
        iso = local_day.isocalendar()
        entries[(iso.year, iso.week)] += 1
    weeks = []
    monday = first_monday
    while monday <= last_monday:
        friday = monday + timedelta(days=4)
        iso = monday.isocalendar()
        session_count = sum(monday <= day <= friday for day in session_days)
        weeks.append({
            "iso_week": f"{iso.year}-W{iso.week:02d}",
            "monday_et": monday.isoformat(),
            "friday_et": friday.isoformat(),
            "observed_rth_sessions": session_count,
            "completed_trades": entries[(iso.year, iso.week)],
        })
        monday += timedelta(days=7)
    return weeks


def metric(trades: list[rr.Trade], start: date | None, end: date | None,
           session_days: list[date]) -> dict[str, Any]:
    result = rr.metrics(trades, start, end, session_days)
    lower, upper = wilson_interval(result["wins"], result["trades"])
    result["win_rate_wilson95_interval_pct"] = [lower, upper]
    return result


def run(source: Path, ticker: str, start_session: date,
        end_session: date) -> dict[str, Any]:
    raw, source_info = load_contract(source, ticker, start_session, end_session)
    _, session_days = rr.rth_calendar(raw)
    if len(session_days) < 2:
        raise ValueError("At least two RTH sessions are required for a split")
    signals, st_context, signal_info = build_frozen_signals(raw)
    trades, order_info = simulate_pine_orders(raw, signals, st_context)
    split_index = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_day = session_days[split_index]
    weeks = complete_week_counts(trades, session_days)
    return {
        "status": "cross_source_stress_replay_not_untouched_final_holdout",
        "source": source_info,
        "settings": {
            "chart": "standard 1m NQ front-month contract",
            "supertrend_length": ATR_LENGTH,
            "supertrend_factor": ATR_FACTOR,
            "confirmed_htf_gate": "20m Heikin Ashi Supertrend",
            "target_points": TARGET_POINTS,
            "maximum_initial_risk_points": MAX_INITIAL_RISK_POINTS,
            "cooldown_minutes": COOLDOWN_MINUTES,
            "order_model": "Python extended-session chart, next available open, fill-based cooldown, stop-first OHLC ties",
            "first_bar_stop": "Relative ticks projected from signal close plus two adverse ticks, rebased after a surviving entry bar",
            "commission_per_side_usd": COMMISSION,
            "slippage_ticks_per_market_fill": FILL_COSTS["slippage_ticks"],
            "point_value_usd": FILL_COSTS["point_value"],
            "early_close_overrides_et": {day.isoformat(): close.strftime("%H:%M")
                                          for day, close in EARLY_CLOSES_ET.items()},
            "initial_capital_usd": INITIAL_CAPITAL,
            "simulated_margin_percent": MARGIN_PERCENT,
        },
        "signal_diagnostics": signal_info,
        "order_diagnostics": order_info,
        "rth_sessions": len(session_days),
        "rth_first_date_et": session_days[0].isoformat(),
        "rth_last_date_et": session_days[-1].isoformat(),
        "all": metric(trades, None, None, session_days),
        "train": metric(trades, session_days[0], split_day, session_days),
        "holdout": metric(trades, split_day, None, session_days),
        "split": {
            "train_sessions": split_index,
            "train_last_date_et": session_days[split_index - 1].isoformat(),
            "holdout_sessions": len(session_days) - split_index,
            "holdout_first_date_et": split_day.isoformat(),
            "holdout_last_date_et": session_days[-1].isoformat(),
        },
        "complete_et_week_counts": weeks,
        "weeks_below_three_trades": [week for week in weeks if week["completed_trades"] < 3],
        "limitations": [
            "Massive NQZ6 is a single dated contract, not TradingView's adjusted NQ1! continuous series.",
            "The 2026-10 through 2026-12 calendar period was previously examined with 5m Yahoo research, so this is a new-feed stress replay, not an untouched temporal holdout.",
            "The replay uses the Python model, not TradingView's broker emulator; Pine compilation and order-fill parity remain unverified.",
            "Illustrative 10% entry margin is compared with closed equity less entry commission. The replay does not enforce order rejection, liquidation or live broker margin.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--ticker", default=CONTRACT)
    parser.add_argument("--start-session", type=date.fromisoformat, default=date(2026, 10, 1))
    parser.add_argument("--end-session", type=date.fromisoformat, default=date(2026, 12, 11))
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run(args.csv, args.ticker, args.start_session, args.end_session)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "source": result["source"],
        "rth_sessions": result["rth_sessions"],
        "all": result["all"],
        "train": result["train"],
        "holdout": result["holdout"],
        "weeks_below_three_trades": result["weeks_below_three_trades"],
        "output": str(args.out),
    }, indent=2))


if __name__ == "__main__":
    main()
