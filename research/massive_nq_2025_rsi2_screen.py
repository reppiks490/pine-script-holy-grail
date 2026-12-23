"""Exploratory 1m RSI(2) mean-reversion screen across the 2025 NQ front month."""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import massive_nq_lead_quarter_transfer as lead
import massive_nq_2025_lead_transfer as year
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nq_2025_rsi2_screen.json")
PERIOD = 2
THRESHOLDS = ((5.0, 95.0), (10.0, 90.0), (15.0, 85.0))
GATES = ((), (20,), (10, 20, 60))
RISK_CAPS = (20.0, 40.0, 80.0)
TARGET_POINTS = 13.0
COOLDOWN_MINUTES = 480
STOP_DISTANCE = 10_000.0


def rsi_wilder(values: list[float], period: int) -> list[float | None]:
    if period < 1:
        raise ValueError("period must be positive")
    out: list[float | None] = [None] * len(values)
    if len(values) <= period:
        return out
    gains: list[float] = []
    losses: list[float] = []
    average_gain = average_loss = 0.0
    for index in range(1, len(values)):
        delta = values[index] - values[index - 1]
        gain, loss = max(delta, 0.0), max(-delta, 0.0)
        if index <= period:
            gains.append(gain)
            losses.append(loss)
            if index == period:
                average_gain = sum(gains) / period
                average_loss = sum(losses) / period
        else:
            average_gain = (average_gain * (period - 1) + gain) / period
            average_loss = (average_loss * (period - 1) + loss) / period
        if index >= period:
            if average_gain == 0 and average_loss == 0:
                out[index] = 50.0
            elif average_loss == 0:
                out[index] = 100.0
            elif average_gain == 0:
                out[index] = 0.0
            else:
                out[index] = 100.0 - 100.0 / (1.0 + average_gain / average_loss)
    return out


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


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    source_start, source_end = date(2025, 1, 1), date(2025, 12, 31)
    contracts: dict[str, dict[str, Any]] = {}
    all_days: list[date] = []
    for ticker, filename, active_start, active_end in year.ACTIVE_CONTRACTS:
        source = year.DATA_DIR / filename
        raw, provenance = stress.load_contract(source, ticker, source_start, source_end)
        ha10 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 10))
        ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
        std60 = grid.aggregate_utc(raw, 60)
        d10, _ = rr.supertrend(ha10, 14, 3.0)
        d20, _ = rr.supertrend(ha20, 14, 3.0)
        d60, _ = rr.supertrend(std60, 14, 3.0)
        contexts = (
            grid.map_context(raw, ha10, d10, 10),
            grid.map_context(raw, ha20, d20, 20),
            grid.map_context(raw, std60, d60, 60),
        )
        _, raw_days = rr.rth_calendar(raw)
        active_days = [day for day in raw_days if active_start <= day <= active_end]
        all_days.extend(active_days)
        contracts[ticker] = {
            "raw": raw,
            "rsi": rsi_wilder([bar.c for bar in raw], PERIOD),
            "contexts": contexts,
            "provenance": provenance,
            "active_start": active_start,
            "active_end": active_end,
            "days": active_days,
        }
    all_days = sorted(set(all_days))
    split_index = max(1, min(len(all_days) - 1, int(len(all_days) * 0.70)))
    split_day = all_days[split_index]
    rows = []
    for oversold, overbought in THRESHOLDS:
        for gates in GATES:
            for risk in RISK_CAPS:
                trades: list[rr.Trade] = []
                for data in contracts.values():
                    raw = data["raw"]
                    rsi_values = data["rsi"]
                    c10, c20, c60 = data["contexts"]
                    start, end = data["active_start"], data["active_end"]
                    signals: dict[int, rr.Signal] = {}
                    context = {bar.ts: (None, None) for bar in raw}
                    for index in range(1, len(raw)):
                        timestamp = raw[index].ts
                        active_day = rr.et_datetime(timestamp).date()
                        current, previous = rsi_values[index], rsi_values[index - 1]
                        if not (start <= active_day <= end) or current is None or previous is None:
                            continue
                        direction = (
                            1 if previous < oversold and current >= oversold
                            else -1 if previous > overbought and current <= overbought
                            else 0
                        )
                        if direction == 0:
                            continue
                        stop_reference = (
                            raw[index].c - direction * STOP_DISTANCE
                        )
                        htf = ((10, c10[index]), (20, c20[index]), (60, c60[index]))
                        signals[timestamp] = rr.Signal(timestamp, direction, stop_reference, htf)
                    signals, _ = lead.filter_boundary(signals)
                    window_trades, _ = stress.simulate_pine_orders(
                        raw, signals, context,
                        target_points=TARGET_POINTS,
                        max_initial_risk_points=risk,
                        cooldown_minutes=COOLDOWN_MINUTES,
                        gates=gates,
                    )
                    trades.extend(window_trades)
                trades.sort(key=lambda trade: trade.entry_ts)
                full = stress.metric(trades, None, None, all_days)
                train = stress.metric(trades, all_days[0], split_day, all_days)
                later = stress.metric(trades, split_day, None, all_days)
                full_weeks = stress.complete_week_counts(trades, all_days)
                train_trades = [
                    trade for trade in trades if rr.et_datetime(trade.entry_ts).date() < split_day
                ]
                later_trades = [
                    trade for trade in trades if rr.et_datetime(trade.entry_ts).date() >= split_day
                ]
                train_days = [day for day in all_days if day < split_day]
                later_days = [day for day in all_days if day >= split_day]
                train_weeks = stress.complete_week_counts(train_trades, train_days)
                later_weeks = stress.complete_week_counts(later_trades, later_days)
                full_below = sum(week["completed_trades"] < 3 for week in full_weeks)
                train_below = sum(week["completed_trades"] < 3 for week in train_weeks)
                later_below = sum(week["completed_trades"] < 3 for week in later_weeks)
                rows.append({
                    "rsi_period": PERIOD,
                    "oversold": oversold,
                    "overbought": overbought,
                    "gate_minutes": list(gates),
                    "risk_cap_points": risk,
                    "target_points": TARGET_POINTS,
                    "full": compact(full),
                    "train": compact(train),
                    "later": compact(later),
                    "weeks_below_three": {
                        "full": full_below,
                        "train": train_below,
                        "later": later_below,
                    },
                    "passes": {
                        "full": passes_goal(full, full_below),
                        "train": passes_goal(train, train_below),
                        "later": passes_goal(later, later_below),
                    },
                })
    result = {
        "status": "2025_rsi2_mean_reversion_screen_not_untouched_final_holdout",
        "split": {
            "sessions": len(all_days),
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "mechanism": {
            "rsi_period": PERIOD,
            "entry": "cross back above oversold for long / back below overbought for short",
            "threshold_pairs": [list(pair) for pair in THRESHOLDS],
            "gates_minutes": [list(gates) for gates in GATES],
            "risk_caps_points": list(RISK_CAPS),
            "target_points": TARGET_POINTS,
            "cooldown_minutes": COOLDOWN_MINUTES,
            "stop": "fixed risk cap, no trailing stop",
            "costs": {
                "slippage_ticks_per_market_side": stress.FILL_COSTS["slippage_ticks"],
                "commission_per_side_usd": stress.COMMISSION,
                "point_value_usd": stress.FILL_COSTS["point_value"],
            },
        },
        "sources": {ticker: data["provenance"] for ticker, data in contracts.items()},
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
            "The screen uses the post-selection 2025 1m front-month chain and overlaps prior 5m MNQ proxy research.",
            "The signal family is exploratory and uses no separate overnight or volume filter.",
            "No RSI2 row is a Pine candidate until its full entry/exit behavior is independently implemented and verified.",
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
        "grid_combinations": result["grid_combinations"],
        "pass_counts": result["pass_counts"],
        "top_full_ranked": [
            {"oversold": row["oversold"], "overbought": row["overbought"],
             "gate_minutes": row["gate_minutes"], "risk_cap_points": row["risk_cap_points"],
             "full": row["full"], "later": row["later"]}
            for row in result["top_full_ranked"][:5]
        ],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
