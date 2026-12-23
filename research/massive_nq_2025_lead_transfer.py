"""Replay the fixed screened lead across the 2025 NQ front-month roll chain.

Raw Massive exports and standardized contract files stay outside the repo. Each
contract is replayed with its own warmup history; signals are admitted only
while that contract was the active front month.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import massive_nq_lead_quarter_transfer as lead
import nq_1m_supertrend_ride_research as rr


DATA_DIR = Path("/workspace/nq_validation_data")
DEFAULT_OUTPUT = Path("research/massive_nq_2025_lead_transfer.json")
PROFILE = {
    "length": 14,
    "factor": 3.0,
    "gates_minutes": (10, 20, 60),
    "target_points": 13.0,
    "risk_cap_points": 100.0,
    "cooldown_minutes": 480,
}
ACTIVE_CONTRACTS = (
    ("NQH5", "nqh5_2025_full_1m.csv", date(2025, 1, 1), date(2025, 3, 20)),
    ("NQM5", "nqm5_2025_full_1m.csv", date(2025, 3, 21), date(2025, 6, 19)),
    ("NQU5", "nqu5_2025_full_1m.csv", date(2025, 6, 20), date(2025, 9, 18)),
    ("NQZ5", "nqz5_2025_full_1m.csv", date(2025, 9, 19), date(2025, 12, 18)),
    ("NQH6", "nqh6_2025_full_1m.csv", date(2025, 12, 19), date(2025, 12, 31)),
)
BRACKET_TARGETS = (13.0, 15.0, 20.0, 25.0, 30.0, 40.0)
BRACKET_RISK_CAPS = (15.0, 20.0, 25.0, 30.0, 40.0, 60.0, 80.0, 100.0)
BREAK_EVEN_TRIGGERS = (4.0, 6.0, 8.0, 10.0, 13.0)
BREAK_EVEN_LOCKS = (0.0, 1.0, 2.0, 4.0)
TIME_EXIT_HOLDS = (None, 5, 10, 15, 20, 30, 45, 60, 90, 120)
START_EQUITY = 100_000.0
SESSIONS_PER_YEAR = 252


def compact(metrics: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "losses", "win_rate_pct",
        "win_rate_wilson95_interval_pct", "profit_factor", "net_usd",
        "expectancy_usd_per_trade", "average_win_usd", "average_loss_usd",
        "trades_per_5_sessions", "max_trade_close_drawdown_usd", "exit_reasons",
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


def overnight_drift_by_rth_day(bars: list[rr.Bar]) -> dict[date, float]:
    """Return close(08:29 ET) minus open(18:00 ET) for each RTH date."""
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

    drift: dict[date, float] = {}
    for rth_day, session in grouped.items():
        session.sort(key=lambda bar: bar.ts)
        first_evening = next(
            (bar for bar in session
             if rr.et_datetime(bar.ts).hour * 60 + rr.et_datetime(bar.ts).minute >= 18 * 60),
            None,
        )
        last_before_0830 = max(
            (bar for bar in session
             if rr.et_datetime(bar.ts).hour * 60 + rr.et_datetime(bar.ts).minute < 8 * 60 + 30),
            key=lambda bar: bar.ts,
            default=None,
        )
        if first_evening is not None and last_before_0830 is not None:
            drift[rth_day] = last_before_0830.c - first_evening.o
    return drift


def overnight_direction_sensitivity(
    prepared: list[
        tuple[list[rr.Bar], dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], dict[date, float]]
    ],
    session_days: list[date],
    split_day: date,
) -> dict[str, Any]:
    modes = (("not_opposed", 0.0, False), ("aligned", 0.0, True),
             ("aligned_10", 10.0, True), ("aligned_20", 20.0, True))
    train_days = [day for day in session_days if day < split_day]
    later_days = [day for day in session_days if day >= split_day]
    results = []
    for label, threshold, strict in modes:
        trades: list[rr.Trade] = []
        for raw, signals, context, drift in prepared:
            filtered = {}
            for timestamp, signal in signals.items():
                overnight_move = drift.get(rr.et_datetime(timestamp).date())
                if overnight_move is None:
                    continue
                signed_move = signal.direction * overnight_move
                if (signed_move > threshold if strict else signed_move >= threshold):
                    filtered[timestamp] = signal
            window_trades, _ = stress.simulate_pine_orders(
                raw, filtered, context,
                target_points=PROFILE["target_points"],
                max_initial_risk_points=PROFILE["risk_cap_points"],
                cooldown_minutes=PROFILE["cooldown_minutes"],
                gates=PROFILE["gates_minutes"],
            )
            trades.extend(window_trades)
        trades.sort(key=lambda trade: trade.entry_ts)
        full = stress.metric(trades, None, None, session_days)
        train = stress.metric(trades, session_days[0], split_day, session_days)
        later = stress.metric(trades, split_day, None, session_days)
        weeks = stress.complete_week_counts(trades, session_days)
        results.append({
            "mode": label,
            "minimum_signed_overnight_drift_points": threshold,
            "full": compact(full),
            "train": compact(train),
            "later": compact(later),
            "full_et_weeks": len(weeks),
            "full_et_weeks_below_three_trades": sum(
                week["completed_trades"] < 3 for week in weeks
            ),
        })
    return {
        "definition": "RTH signal direction times overnight close at 08:29 ET minus open at 18:00 ET on the prior evening",
        "ranking": "predeclared ablation only; no mode is promoted from this reused 2025 sample",
        "modes": results,
    }


def side_sensitivity(
    prepared: list[
        tuple[list[rr.Bar], dict[int, rr.Signal], dict[int, tuple[int | None, float | None]]]
    ],
    session_days: list[date],
    split_day: date,
) -> list[dict[str, Any]]:
    results = []
    for label, direction in (("long_only", 1), ("short_only", -1)):
        trades: list[rr.Trade] = []
        for raw, signals, context in prepared:
            filtered = {
                timestamp: signal for timestamp, signal in signals.items()
                if signal.direction == direction
            }
            window_trades, _ = stress.simulate_pine_orders(
                raw, filtered, context,
                target_points=PROFILE["target_points"],
                max_initial_risk_points=PROFILE["risk_cap_points"],
                cooldown_minutes=PROFILE["cooldown_minutes"],
                gates=PROFILE["gates_minutes"],
            )
            trades.extend(window_trades)
        trades.sort(key=lambda trade: trade.entry_ts)
        full = stress.metric(trades, None, None, session_days)
        train = stress.metric(trades, session_days[0], split_day, session_days)
        later = stress.metric(trades, split_day, None, session_days)
        weeks = stress.complete_week_counts(trades, session_days)
        results.append({
            "mode": label,
            "full": compact(full),
            "train": compact(train),
            "later": compact(later),
            "full_et_weeks": len(weeks),
            "full_et_weeks_below_three_trades": sum(
                week["completed_trades"] < 3 for week in weeks
            ),
        })
    return results


def break_even_sensitivity(
    prepared: list[tuple[list[rr.Bar], dict[int, rr.Signal], dict[int, tuple[int | None, float | None]]]],
    session_days: list[date],
    split_day: date,
) -> dict[str, Any]:
    train_days = [day for day in session_days if day < split_day]
    later_days = [day for day in session_days if day >= split_day]
    rows = []
    for trigger in BREAK_EVEN_TRIGGERS:
        for lock in BREAK_EVEN_LOCKS:
            trades: list[rr.Trade] = []
            for raw, signals, context in prepared:
                window_trades, _ = stress.simulate_pine_orders(
                    raw, signals, context,
                    target_points=PROFILE["target_points"],
                    max_initial_risk_points=PROFILE["risk_cap_points"],
                    cooldown_minutes=PROFILE["cooldown_minutes"],
                    gates=PROFILE["gates_minutes"],
                    break_even_trigger_points=trigger,
                    break_even_lock_points=lock,
                )
                trades.extend(window_trades)
            trades.sort(key=lambda trade: trade.entry_ts)
            full = stress.metric(trades, None, None, session_days)
            train = stress.metric(trades, session_days[0], split_day, session_days)
            later = stress.metric(trades, split_day, None, session_days)
            full_weeks = stress.complete_week_counts(trades, session_days)
            train_trades = [
                trade for trade in trades if rr.et_datetime(trade.entry_ts).date() < split_day
            ]
            later_trades = [
                trade for trade in trades if rr.et_datetime(trade.entry_ts).date() >= split_day
            ]
            train_weeks = stress.complete_week_counts(train_trades, train_days)
            later_weeks = stress.complete_week_counts(later_trades, later_days)
            full_below = sum(week["completed_trades"] < 3 for week in full_weeks)
            train_below = sum(week["completed_trades"] < 3 for week in train_weeks)
            later_below = sum(week["completed_trades"] < 3 for week in later_weeks)
            rows.append({
                "trigger_points": trigger,
                "lock_points": lock,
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
    ranked = sorted(
        rows,
        key=lambda row: (
            row["train"]["profit_factor"] or 0.0,
            row["train"]["win_rate_pct"] or 0.0,
            row["train"]["net_usd"] or 0.0,
        ),
        reverse=True,
    )
    return {
        "combinations": len(rows),
        "trigger_points": list(BREAK_EVEN_TRIGGERS),
        "lock_points": list(BREAK_EVEN_LOCKS),
        "activation_timing": "arm after a confirmed 1m bar reaches the trigger; new stop is effective on the next bar",
        "ranking": "train PF, then win rate, then net; later split does not rank",
        "pass_counts": {
            key: sum(row["passes"][key] for row in rows)
            for key in ("full", "train", "later")
        },
        "top_training_ranked": ranked[:10],
        "rows": rows,
    }


def time_exit_sensitivity(
    prepared: list[tuple[list[rr.Bar], dict[int, rr.Signal], dict[int, tuple[int | None, float | None]]]],
    session_days: list[date],
    split_day: date,
) -> dict[str, Any]:
    train_days = [day for day in session_days if day < split_day]
    later_days = [day for day in session_days if day >= split_day]
    rows = []
    for hold in TIME_EXIT_HOLDS:
        trades: list[rr.Trade] = []
        for raw, signals, context in prepared:
            window_trades, _ = stress.simulate_pine_orders(
                raw, signals, context,
                target_points=PROFILE["target_points"],
                max_initial_risk_points=PROFILE["risk_cap_points"],
                cooldown_minutes=PROFILE["cooldown_minutes"],
                gates=PROFILE["gates_minutes"],
                max_hold_minutes=hold,
            )
            trades.extend(window_trades)
        trades.sort(key=lambda trade: trade.entry_ts)
        full = stress.metric(trades, None, None, session_days)
        train = stress.metric(trades, session_days[0], split_day, session_days)
        later = stress.metric(trades, split_day, None, session_days)
        full_weeks = stress.complete_week_counts(trades, session_days)
        train_trades = [
            trade for trade in trades if rr.et_datetime(trade.entry_ts).date() < split_day
        ]
        later_trades = [
            trade for trade in trades if rr.et_datetime(trade.entry_ts).date() >= split_day
        ]
        train_weeks = stress.complete_week_counts(train_trades, train_days)
        later_weeks = stress.complete_week_counts(later_trades, later_days)
        full_below = sum(week["completed_trades"] < 3 for week in full_weeks)
        train_below = sum(week["completed_trades"] < 3 for week in train_weeks)
        later_below = sum(week["completed_trades"] < 3 for week in later_weeks)
        holds = [
            (trade.exit_ts - trade.entry_ts) / 60.0 for trade in trades
        ]
        rows.append({
            "max_hold_minutes": hold,
            "full": compact(full),
            "train": compact(train),
            "later": compact(later),
            "median_actual_hold_minutes": sorted(holds)[len(holds) // 2] if holds else None,
            "max_actual_hold_minutes": max(holds) if holds else None,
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
    ranked = sorted(
        rows,
        key=lambda row: (
            row["train"]["profit_factor"] or 0.0,
            row["train"]["win_rate_pct"] or 0.0,
            row["train"]["net_usd"] or 0.0,
        ),
        reverse=True,
    )
    return {
        "holds_minutes": list(TIME_EXIT_HOLDS),
        "definition": "At the first available RTH 1m open at or after the holding limit, preserve stop/target open gaps first, otherwise close at market with two adverse ticks.",
        "ranking": "train PF, then win rate, then net; later split does not rank",
        "pass_counts": {
            key: sum(row["passes"][key] for row in rows)
            for key in ("full", "train", "later")
        },
        "top_training_ranked": ranked[:5],
        "rows": rows,
    }


def bracket_sensitivity(
    prepared: list[tuple[list[rr.Bar], dict[int, rr.Signal], dict[int, tuple[int | None, float | None]]]],
    session_days: list[date], split_day: date,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    train_days = [day for day in session_days if day < split_day]
    later_days = [day for day in session_days if day >= split_day]
    for target in BRACKET_TARGETS:
        for risk in BRACKET_RISK_CAPS:
            trades: list[rr.Trade] = []
            for raw, signals, context in prepared:
                window_trades, _ = stress.simulate_pine_orders(
                    raw, signals, context,
                    target_points=target,
                    max_initial_risk_points=risk,
                    cooldown_minutes=PROFILE["cooldown_minutes"],
                    gates=PROFILE["gates_minutes"],
                )
                trades.extend(window_trades)
            trades.sort(key=lambda trade: trade.entry_ts)
            full = stress.metric(trades, None, None, session_days)
            train = stress.metric(trades, session_days[0], split_day, session_days)
            later = stress.metric(trades, split_day, None, session_days)
            full_weeks = stress.complete_week_counts(trades, session_days)
            train_trades = [trade for trade in trades if rr.et_datetime(trade.entry_ts).date() < split_day]
            later_trades = [trade for trade in trades if rr.et_datetime(trade.entry_ts).date() >= split_day]
            train_weeks = stress.complete_week_counts(train_trades, train_days)
            later_weeks = stress.complete_week_counts(later_trades, later_days)
            full_below = sum(week["completed_trades"] < 3 for week in full_weeks)
            train_below = sum(week["completed_trades"] < 3 for week in train_weeks)
            later_below = sum(week["completed_trades"] < 3 for week in later_weeks)
            rows.append({
                "target_points": target,
                "risk_cap_points": risk,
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
    ranked = sorted(
        rows,
        key=lambda row: (
            row["train"]["profit_factor"] or 0.0,
            row["train"]["win_rate_pct"] or 0.0,
            row["train"]["net_usd"] or 0.0,
        ),
        reverse=True,
    )
    return {
        "combinations": len(rows),
        "targets_points": list(BRACKET_TARGETS),
        "risk_caps_points": list(BRACKET_RISK_CAPS),
        "ranking": "train PF, then win rate, then net; later split does not rank",
        "pass_counts": {
            key: sum(row["passes"][key] for row in rows)
            for key in ("full", "train", "later")
        },
        "top_training_ranked": ranked[:10],
        "rows": rows,
    }


def session_close_risk(trades: list[rr.Trade], session_days: list[date]) -> dict[str, Any]:
    day_pnl: dict[date, float] = defaultdict(float)
    for trade in trades:
        day_pnl[rr.et_datetime(trade.exit_ts).date()] += trade.pnl

    equity = peak = START_EQUITY
    max_drawdown = max_drawdown_pct = 0.0
    returns: list[float] = []
    for day in session_days:
        pnl = day_pnl[day]
        returns.append(pnl / equity if equity > 0 else 0.0)
        equity += pnl
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)
        max_drawdown_pct = max(max_drawdown_pct, (peak - equity) / peak if peak > 0 else 0.0)

    mean = sum(returns) / len(returns) if returns else 0.0
    stdev = (math.sqrt(sum((value - mean) ** 2 for value in returns) / (len(returns) - 1))
             if len(returns) > 1 else 0.0)
    downside = (math.sqrt(sum(min(value, 0.0) ** 2 for value in returns) / len(returns))
                if returns else 0.0)
    cagr = ((equity / START_EQUITY) ** (SESSIONS_PER_YEAR / len(session_days)) - 1
            if session_days and equity > 0 else None)
    ordered_pnl = [trade.pnl for trade in sorted(trades, key=lambda item: item.entry_ts)]
    longest_loss_streak = streak = 0
    for pnl in ordered_pnl:
        streak = streak + 1 if pnl < 0 else 0
        longest_loss_streak = max(longest_loss_streak, streak)
    return {
        "initial_equity_usd": START_EQUITY,
        "ending_equity_usd": equity,
        "session_close_max_drawdown_usd": max_drawdown,
        "session_close_max_drawdown_pct_of_peak_equity": 100 * max_drawdown_pct,
        "daily_return_sharpe_annualized_252": mean / stdev * math.sqrt(SESSIONS_PER_YEAR) if stdev else None,
        "daily_return_sortino_annualized_252": mean / downside * math.sqrt(SESSIONS_PER_YEAR) if downside else None,
        "daily_return_calmar_annualized_252": cagr / max_drawdown_pct if cagr is not None and max_drawdown_pct else None,
        "longest_consecutive_loss_streak": longest_loss_streak,
    }


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    all_trades: list[rr.Trade] = []
    all_days: list[date] = []
    periods: list[dict[str, Any]] = []
    prepared: list[tuple[
        list[rr.Bar], dict[int, rr.Signal], dict[int, tuple[int | None, float | None]]
    ]] = []
    overnight_prepared: list[
        tuple[
            list[rr.Bar], dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], dict[date, float]
        ]
    ] = []
    source_start = date(2025, 1, 1)
    source_end = date(2025, 12, 31)

    for ticker, filename, active_start, active_end in ACTIVE_CONTRACTS:
        source = DATA_DIR / filename
        raw, provenance = stress.load_contract(source, ticker, source_start, source_end)
        ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
        standard60 = grid.aggregate_utc(raw, 60)
        signals, context = grid.build_signals(
            raw, ha20, standard60, PROFILE["length"], PROFILE["factor"]
        )
        signals, boundary_excluded = lead.filter_boundary(signals)
        signals = {
            timestamp: signal for timestamp, signal in signals.items()
            if active_start <= rr.et_datetime(timestamp).date() <= active_end
        }
        prepared.append((raw, signals, context))
        overnight_prepared.append((raw, signals, context, overnight_drift_by_rth_day(raw)))
        trades, order_info = stress.simulate_pine_orders(
            raw, signals, context,
            target_points=PROFILE["target_points"],
            max_initial_risk_points=PROFILE["risk_cap_points"],
            cooldown_minutes=PROFILE["cooldown_minutes"],
            gates=PROFILE["gates_minutes"],
        )
        _, raw_days = rr.rth_calendar(raw)
        active_days = [day for day in raw_days if active_start <= day <= active_end]
        metrics = stress.metric(trades, None, None, active_days)
        weeks = stress.complete_week_counts(trades, active_days)
        periods.append({
            "contract": ticker,
            "active_front_month_start_et": active_start.isoformat(),
            "active_front_month_end_et": active_end.isoformat(),
            "source": provenance,
            "boundary_signals_excluded": boundary_excluded,
            "full": compact(metrics),
            "full_et_weeks": weeks,
            "full_et_weeks_below_three_trades": sum(
                week["completed_trades"] < 3 for week in weeks
            ),
            "order_diagnostics": order_info,
        })
        all_trades.extend(trades)
        all_days.extend(active_days)

    all_days = sorted(set(all_days))
    all_trades.sort(key=lambda trade: trade.entry_ts)
    full = stress.metric(all_trades, None, None, all_days)
    split_index = max(1, min(len(all_days) - 1, int(len(all_days) * 0.70)))
    split_day = all_days[split_index]
    train = stress.metric(all_trades, all_days[0], split_day, all_days)
    later = stress.metric(all_trades, split_day, None, all_days)
    weeks = stress.complete_week_counts(all_trades, all_days)
    bracket_results = bracket_sensitivity(prepared, all_days, split_day)
    overnight_results = overnight_direction_sensitivity(
        overnight_prepared, all_days, split_day
    )
    side_results = side_sensitivity(prepared, all_days, split_day)
    break_even_results = break_even_sensitivity(prepared, all_days, split_day)
    time_exit_results = time_exit_sensitivity(prepared, all_days, split_day)
    result = {
        "status": "post_selection_cross_year_transfer_not_untouched_final_holdout",
        "profile": {
            "length": PROFILE["length"],
            "factor": PROFILE["factor"],
            "gates_minutes": list(PROFILE["gates_minutes"]),
            "target_points": PROFILE["target_points"],
            "risk_cap_points": PROFILE["risk_cap_points"],
            "cooldown_minutes": PROFILE["cooldown_minutes"],
            "strict_09_30_boundary_guard": True,
        },
        "costs": {
            "point_value_usd_per_point": stress.FILL_COSTS["point_value"],
            "adverse_slippage_ticks_per_market_side": stress.FILL_COSTS["slippage_ticks"],
            "commission_usd_per_contract_side": stress.COMMISSION,
        },
        "active_contract_roll_windows": [
            {"contract": ticker, "start_et": start.isoformat(), "end_et": end.isoformat()}
            for ticker, _, start, end in ACTIVE_CONTRACTS
        ],
        "periods": periods,
        "pooled_calendar_2025": {
            "sessions": len(all_days),
            "full": compact(full),
            "chronological_70_30_split": {
                "train_sessions": split_index,
                "first_later_session_et": split_day.isoformat(),
                "train": compact(train),
                "later": compact(later),
            },
            "full_et_weeks": weeks,
            "full_et_weeks_below_three_trades": sum(
                week["completed_trades"] < 3 for week in weeks
            ),
            "session_close_risk": session_close_risk(all_trades, all_days),
        },
        "fixed_signal_bracket_sensitivity": bracket_results,
        "overnight_direction_sensitivity": overnight_results,
        "directional_sensitivity": side_results,
        "break_even_stop_sensitivity": break_even_results,
        "time_exit_sensitivity": time_exit_results,
        "limitations": [
            "The profile was selected on 2026 NQZ6 and is not a pristine 2025 holdout.",
            "The 2025 calendar overlaps prior 5-minute MNQ proxy research; this is a 1-minute contract-transfer replay, not untouched validation.",
            "Each dated contract has its own indicator warmup; signals are allowed only inside the active front-month window.",
            "Massive OHLC aggregates and the Python order model do not establish TradingView compilation or broker-emulator parity.",
            "Session-close drawdown omits intraday floating equity and unmodeled queue or market-depth effects.",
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
    pooled = result["pooled_calendar_2025"]
    print(json.dumps({
        "status": result["status"],
        "sessions": pooled["sessions"],
        "trades": pooled["full"]["trades"],
        "wins": pooled["full"]["wins"],
        "win_rate_pct": pooled["full"]["win_rate_pct"],
        "profit_factor": pooled["full"]["profit_factor"],
        "net_usd": pooled["full"]["net_usd"],
        "trades_per_5_sessions": pooled["full"]["trades_per_5_sessions"],
        "weeks_below_three": pooled["full_et_weeks_below_three_trades"],
        "bracket_pass_counts": result["fixed_signal_bracket_sensitivity"]["pass_counts"],
        "overnight_modes": [
            {
                "mode": row["mode"],
                "full": {
                    "trades": row["full"]["trades"],
                    "win_rate_pct": row["full"]["win_rate_pct"],
                    "profit_factor": row["full"]["profit_factor"],
                    "trades_per_5_sessions": row["full"]["trades_per_5_sessions"],
                    "weeks_below_three": row["full_et_weeks_below_three_trades"],
                },
            }
            for row in result["overnight_direction_sensitivity"]["modes"]
        ],
        "directional_modes": [
            {
                "mode": row["mode"],
                "full": {
                    "trades": row["full"]["trades"],
                    "win_rate_pct": row["full"]["win_rate_pct"],
                    "profit_factor": row["full"]["profit_factor"],
                    "net_usd": row["full"]["net_usd"],
                    "trades_per_5_sessions": row["full"]["trades_per_5_sessions"],
                    "weeks_below_three": row["full_et_weeks_below_three_trades"],
                },
            }
            for row in result["directional_sensitivity"]
        ],
        "break_even_pass_counts": result["break_even_stop_sensitivity"]["pass_counts"],
        "time_exit_pass_counts": result["time_exit_sensitivity"]["pass_counts"],
        "top_time_exit_training_profiles": [
            {
                "max_hold_minutes": row["max_hold_minutes"],
                "full": row["full"],
                "later": row["later"],
            }
            for row in result["time_exit_sensitivity"]["top_training_ranked"][:3]
        ],
        "top_break_even_training_profiles": [
            {
                "trigger_points": row["trigger_points"],
                "lock_points": row["lock_points"],
                "full": {
                    "trades": row["full"]["trades"],
                    "win_rate_pct": row["full"]["win_rate_pct"],
                    "profit_factor": row["full"]["profit_factor"],
                    "net_usd": row["full"]["net_usd"],
                    "trades_per_5_sessions": row["full"]["trades_per_5_sessions"],
                    "weeks_below_three": row["weeks_below_three"]["full"],
                },
                "later": {
                    "trades": row["later"]["trades"],
                    "win_rate_pct": row["later"]["win_rate_pct"],
                    "profit_factor": row["later"]["profit_factor"],
                    "net_usd": row["later"]["net_usd"],
                    "trades_per_5_sessions": row["later"]["trades_per_5_sessions"],
                },
            }
            for row in result["break_even_stop_sensitivity"]["top_training_ranked"][:5]
        ],
        "top_bracket_training_profiles": [
            {
                "target_points": row["target_points"],
                "risk_cap_points": row["risk_cap_points"],
                "full": row["full"],
                "later": row["later"],
            }
            for row in result["fixed_signal_bracket_sensitivity"]["top_training_ranked"][:3]
        ],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
