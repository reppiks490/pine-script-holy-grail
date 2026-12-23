"""Screen an overnight-range breakout with confirmed NQ HTF context in 2025."""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import massive_nq_2025_lead_transfer as year
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nq_2025_overnight_range_screen.json")
GATES = ((), (20,), (10, 20), (10, 20, 60))
LAST_SIGNAL_MINUTES = (12 * 60, 14 * 60, 15 * 60)
RISK_CAPS = (20.0, 40.0, 60.0, 80.0, 100.0)
TARGET_POINTS = 13.0
COOLDOWN_MINUTES = 480


def overnight_range_by_rth_day(bars: list[rr.Bar]) -> dict[date, tuple[float, float]]:
    grouped: dict[date, list[rr.Bar]] = defaultdict(list)
    for bar in bars:
        local = rr.et_datetime(bar.ts)
        minute = local.hour * 60 + local.minute
        if minute >= 18 * 60:
            rth_day = local.date() + timedelta(days=1)
        elif minute < 8 * 60 + 30:
            rth_day = local.date()
        else:
            continue
        grouped[rth_day].append(bar)
    return {
        day: (max(bar.h for bar in session), min(bar.l for bar in session))
        for day, session in grouped.items() if session
    }


def compact(metrics: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "losses", "win_rate_pct",
        "win_rate_wilson95_interval_pct", "profit_factor", "net_usd",
        "expectancy_usd_per_trade", "trades_per_5_sessions",
        "max_trade_close_drawdown_usd",
    )
    return {key: metrics.get(key) for key in keys}


def passes_goal(metrics: dict[str, Any], weeks_below_three: int = 0) -> bool:
    return (
        metrics.get("win_rate_pct", 0.0) >= 92.0
        and metrics.get("profit_factor") is not None
        and metrics["profit_factor"] >= 2.1
        and metrics.get("trades_per_5_sessions", 0.0) >= 3.0
        and weeks_below_three == 0
    )


def prepare_contract(ticker: str, filename: str, start: date, end: date) -> dict[str, Any]:
    source = year.DATA_DIR / filename
    raw, provenance = stress.load_contract(source, ticker, date(2025, 1, 1), date(2025, 12, 31))
    d1, line1 = rr.supertrend(raw, 14, 3.0)
    ha10 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 10))
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    d10, _ = rr.supertrend(ha10, 14, 3.0)
    d20, _ = rr.supertrend(ha20, 14, 3.0)
    d60, _ = rr.supertrend(standard60, 14, 3.0)
    contexts = (
        grid.map_context(raw, ha10, d10, 10),
        grid.map_context(raw, ha20, d20, 20),
        grid.map_context(raw, standard60, d60, 60),
    )
    rth_by_day: dict[date, list[rr.Bar]] = defaultdict(list)
    for bar in raw:
        day = rr.et_datetime(bar.ts).date()
        if start <= day <= end and rr.is_rth(bar.ts):
            rth_by_day[day].append(bar)
    for bars in rth_by_day.values():
        bars.sort(key=lambda bar: bar.ts)
    _, raw_days = rr.rth_calendar(raw)
    days = [day for day in raw_days if start <= day <= end]
    st_context = {bar.ts: (d1[index], line1[index]) for index, bar in enumerate(raw)}
    return {
        "ticker": ticker,
        "source": provenance,
        "raw": raw,
        "rth_by_day": rth_by_day,
        "overnight_range": overnight_range_by_rth_day(raw),
        "contexts": contexts,
        "st_context": st_context,
        "active_start": start,
        "active_end": end,
        "days": days,
    }


def build_signals(contract: dict[str, Any], gate: tuple[int, ...], cutoff: int) -> dict[int, rr.Signal]:
    c10, c20, c60 = contract["contexts"]
    index = {bar.ts: i for i, bar in enumerate(contract["raw"])}
    signals: dict[int, rr.Signal] = {}
    for day, bars in contract["rth_by_day"].items():
        levels = contract["overnight_range"].get(day)
        if levels is None:
            continue
        overnight_high, overnight_low = levels
        for bar in bars:
            local = rr.et_datetime(bar.ts)
            minute = local.hour * 60 + local.minute
            if minute < 570 or minute >= cutoff:
                continue
            direction = 1 if bar.c > overnight_high else -1 if bar.c < overnight_low else 0
            if direction == 0:
                continue
            i = index[bar.ts]
            htf = ((10, c10[i]), (20, c20[i]), (60, c60[i]))
            if gate and any(state is None or state != direction for tf, state in htf if tf in gate):
                continue
            stop_reference = overnight_low if direction > 0 else overnight_high
            signals[bar.ts] = rr.Signal(bar.ts, direction, stop_reference, htf)
            break
    return signals


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    contracts = [
        prepare_contract(ticker, filename, start, end)
        for ticker, filename, start, end in year.ACTIVE_CONTRACTS
    ]
    days = sorted({day for contract in contracts for day in contract["days"]})
    split_index = max(1, min(len(days) - 1, int(len(days) * 0.70)))
    split_day = days[split_index]
    rows = []
    for gate in GATES:
        for cutoff in LAST_SIGNAL_MINUTES:
            prepared = [
                (contract, build_signals(contract, gate, cutoff))
                for contract in contracts
            ]
            for risk in RISK_CAPS:
                trades: list[rr.Trade] = []
                for contract, signals in prepared:
                    window_trades, _ = stress.simulate_pine_orders(
                        contract["raw"], signals, contract["st_context"],
                        target_points=TARGET_POINTS,
                        max_initial_risk_points=risk,
                        cooldown_minutes=COOLDOWN_MINUTES,
                        gates=gate,
                    )
                    trades.extend(window_trades)
                trades.sort(key=lambda trade: trade.entry_ts)
                full = stress.metric(trades, None, None, days)
                train = stress.metric(trades, days[0], split_day, days)
                later = stress.metric(trades, split_day, None, days)
                full_weeks = stress.complete_week_counts(trades, days)
                train_trades = [
                    trade for trade in trades if rr.et_datetime(trade.entry_ts).date() < split_day
                ]
                later_trades = [
                    trade for trade in trades if rr.et_datetime(trade.entry_ts).date() >= split_day
                ]
                train_days = [day for day in days if day < split_day]
                later_days = [day for day in days if day >= split_day]
                train_weeks = stress.complete_week_counts(train_trades, train_days)
                later_weeks = stress.complete_week_counts(later_trades, later_days)
                below = {
                    "full": sum(week["completed_trades"] < 3 for week in full_weeks),
                    "train": sum(week["completed_trades"] < 3 for week in train_weeks),
                    "later": sum(week["completed_trades"] < 3 for week in later_weeks),
                }
                rows.append({
                    "gate_minutes": list(gate),
                    "last_signal_minute_et": cutoff,
                    "risk_cap_points": risk,
                    "target_points": TARGET_POINTS,
                    "full": compact(full),
                    "train": compact(train),
                    "later": compact(later),
                    "weeks_below_three": below,
                    "passes": {
                        "full": passes_goal(full, below["full"]),
                        "train": passes_goal(train, below["train"]),
                        "later": passes_goal(later, below["later"]),
                    },
                })
    result = {
        "status": "2025_overnight_range_breakout_screen_not_untouched_final_holdout",
        "mechanism": {
            "range": "prior ET 18:00 through current ET 08:29 standard OHLC high/low",
            "signal": "first RTH close beyond overnight range that agrees with selected confirmed HTF gate",
            "gates_minutes": [list(gate) for gate in GATES],
            "last_signal_minute_et": list(LAST_SIGNAL_MINUTES),
            "target_points": TARGET_POINTS,
            "risk_caps_points": list(RISK_CAPS),
            "cooldown_minutes": COOLDOWN_MINUTES,
        },
        "split": {
            "sessions": len(days),
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "sources": {contract["ticker"]: contract["source"] for contract in contracts},
        "grid_combinations": len(rows),
        "pass_counts": {
            key: sum(row["passes"][key] for row in rows)
            for key in ("full", "train", "later")
        },
        "top_full_ranked": sorted(
            rows,
            key=lambda row: (
                row["full"]["profit_factor"] or 0.0,
                row["full"]["win_rate_pct"] or 0.0,
                row["full"]["net_usd"] or 0.0,
            ),
            reverse=True,
        )[:10],
        "rows": rows,
        "limitations": [
            "This exploratory rule is evaluated on the post-selection 2025 1m chain; 2025 overlaps prior 5m MNQ proxy work.",
            "Overnight range levels use standard OHLC from Massive 1m aggregates; the source's full market depth is not available.",
            "No row cleared the combined acceptance contract; no Pine implementation is promoted.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run(args.output)
    print(json.dumps({
        "status": result["status"],
        "combinations": result["grid_combinations"],
        "pass_counts": result["pass_counts"],
        "top_full_profiles": [
            {"gate_minutes": row["gate_minutes"],
             "cutoff": row["last_signal_minute_et"],
             "risk_cap_points": row["risk_cap_points"],
             "full": row["full"], "weeks_below_three": row["weeks_below_three"]["full"]}
            for row in result["top_full_ranked"][:5]
        ],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
