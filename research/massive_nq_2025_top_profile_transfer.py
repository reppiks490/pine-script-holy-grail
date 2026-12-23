"""Rank 2025 Q1 NQ profiles on train, then transfer the top rows to full 2025."""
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


DEFAULT_OUTPUT = Path("research/massive_nq_2025_top_profile_transfer.json")
LENGTHS = (7, 10, 14, 20)
FACTORS = (2.0, 2.5, 3.0, 3.5)
TARGETS = (13.0, 20.0, 30.0)
RISK_CAPS = (40.0, 80.0, 100.0)
COOLDOWNS = (240, 360, 480)
MIN_TRAIN_TRADES = 10


def compact(metrics: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "win_rate_pct", "win_rate_wilson95_interval_pct",
        "profit_factor", "net_usd", "expectancy_usd_per_trade",
        "trades_per_5_sessions", "max_trade_close_drawdown_usd",
    )
    return {key: metrics.get(key) for key in keys}


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    source_start, source_end = date(2025, 1, 1), date(2025, 12, 31)
    contract_data: dict[str, dict[str, Any]] = {}
    signal_cache: dict[
        tuple[str, int, float],
        tuple[dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], int],
    ] = {}
    for ticker, filename, active_start, active_end in year.ACTIVE_CONTRACTS:
        source = year.DATA_DIR / filename
        raw, provenance = stress.load_contract(source, ticker, source_start, source_end)
        _, raw_days = rr.rth_calendar(raw)
        days = [day for day in raw_days if active_start <= day <= active_end]
        contract_data[ticker] = {
            "raw": raw,
            "provenance": provenance,
            "active_start": active_start,
            "active_end": active_end,
            "days": days,
        }
    all_days = sorted(day for data in contract_data.values() for day in data["days"])
    all_days = sorted(set(all_days))
    q1 = contract_data["NQH5"]
    q1_days = q1["days"]
    q1_split_index = max(1, min(len(q1_days) - 1, int(len(q1_days) * 0.70)))
    q1_split_day = q1_days[q1_split_index]
    full_split_index = max(1, min(len(all_days) - 1, int(len(all_days) * 0.70)))
    full_split_day = all_days[full_split_index]

    def prepared(ticker: str, length: int, factor: float):
        key = (ticker, length, factor)
        if key not in signal_cache:
            data = contract_data[ticker]
            raw = data["raw"]
            ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
            standard60 = grid.aggregate_utc(raw, 60)
            signals, context = grid.build_signals(raw, ha20, standard60, length, factor)
            signals, excluded = lead.filter_boundary(signals)
            signals = {
                timestamp: signal for timestamp, signal in signals.items()
                if data["active_start"] <= rr.et_datetime(timestamp).date() <= data["active_end"]
            }
            signal_cache[key] = (signals, context, excluded)
        return signal_cache[key]

    training_rows: list[dict[str, Any]] = []
    for length in LENGTHS:
        for factor in FACTORS:
            signals, context, boundary = prepared("NQH5", length, factor)
            raw = q1["raw"]
            for gates in grid.GATES:
                for target in TARGETS:
                    for risk in RISK_CAPS:
                        for cooldown in COOLDOWNS:
                            trades, _ = stress.simulate_pine_orders(
                                raw, signals, context,
                                target_points=target,
                                max_initial_risk_points=risk,
                                cooldown_minutes=cooldown,
                                gates=gates,
                            )
                            train = stress.metric(
                                trades, q1_days[0], q1_split_day, q1_days
                            )
                            if train["trades"] >= MIN_TRAIN_TRADES:
                                training_rows.append({
                                    "settings": {
                                        "length": length,
                                        "factor": factor,
                                        "gates_minutes": list(gates),
                                        "target_points": target,
                                        "risk_cap_points": risk,
                                        "cooldown_minutes": cooldown,
                                    },
                                    "nqh5_train": compact(train),
                                    "nqh5_boundary_signals_excluded": boundary,
                                })
    ranked = sorted(
        training_rows,
        key=lambda row: (
            row["nqh5_train"]["profit_factor"] or 0.0,
            row["nqh5_train"]["win_rate_pct"] or 0.0,
            row["nqh5_train"]["net_usd"] or 0.0,
        ),
        reverse=True,
    )[:20]

    transfers: list[dict[str, Any]] = []
    for row in ranked:
        settings = row["settings"]
        all_trades: list[rr.Trade] = []
        per_contract: list[dict[str, Any]] = []
        for ticker, _, _, _ in year.ACTIVE_CONTRACTS:
            data = contract_data[ticker]
            signals, context, boundary = prepared(
                ticker, settings["length"], settings["factor"]
            )
            trades, order_info = stress.simulate_pine_orders(
                data["raw"], signals, context,
                target_points=settings["target_points"],
                max_initial_risk_points=settings["risk_cap_points"],
                cooldown_minutes=settings["cooldown_minutes"],
                gates=tuple(settings["gates_minutes"]),
            )
            trades = [
                trade for trade in trades
                if data["active_start"] <= rr.et_datetime(trade.entry_ts).date() <= data["active_end"]
            ]
            metrics = stress.metric(trades, None, None, data["days"])
            per_contract.append({
                "contract": ticker,
                "full": compact(metrics),
                "boundary_signals_excluded": boundary,
                "order_diagnostics": order_info,
            })
            all_trades.extend(trades)
        all_trades.sort(key=lambda trade: trade.entry_ts)
        full = stress.metric(all_trades, None, None, all_days)
        train = stress.metric(all_trades, all_days[0], full_split_day, all_days)
        later = stress.metric(all_trades, full_split_day, None, all_days)
        full_weeks = stress.complete_week_counts(all_trades, all_days)
        full_below = sum(week["completed_trades"] < 3 for week in full_weeks)
        train_trades = [
            trade for trade in all_trades
            if rr.et_datetime(trade.entry_ts).date() < full_split_day
        ]
        later_trades = [
            trade for trade in all_trades
            if rr.et_datetime(trade.entry_ts).date() >= full_split_day
        ]
        train_days = [day for day in all_days if day < full_split_day]
        later_days = [day for day in all_days if day >= full_split_day]
        train_weeks = stress.complete_week_counts(train_trades, train_days)
        later_weeks = stress.complete_week_counts(later_trades, later_days)
        train_below = sum(week["completed_trades"] < 3 for week in train_weeks)
        later_below = sum(week["completed_trades"] < 3 for week in later_weeks)
        transfers.append({
            "settings": settings,
            "nqh5_train": row["nqh5_train"],
            "full_2025": compact(full),
            "full_2025_train": compact(train),
            "full_2025_later": compact(later),
            "full_2025_weeks_below_three": full_below,
            "passes": {
                "full_2025": year.passes_goal(full, full_below),
                "full_2025_train": year.passes_goal(train, train_below),
                "full_2025_later": year.passes_goal(later, later_below),
            },
            "per_contract": per_contract,
        })

    result = {
        "status": "q1_train_ranked_transfer_not_untouched_final_holdout",
        "grid": {
            "combinations": len(LENGTHS) * len(FACTORS) * len(grid.GATES)
            * len(TARGETS) * len(RISK_CAPS) * len(COOLDOWNS),
            "lengths": list(LENGTHS),
            "factors": list(FACTORS),
            "gates_minutes": [list(gates) for gates in grid.GATES],
            "targets_points": list(TARGETS),
            "risk_caps_points": list(RISK_CAPS),
            "cooldowns_minutes": list(COOLDOWNS),
            "ranking": "NQH5 first 70% PF, then win rate, then net; other windows do not rank",
            "minimum_training_trades": MIN_TRAIN_TRADES,
        },
        "nqh5_split": {
            "sessions": len(q1_days),
            "train_sessions": q1_split_index,
            "first_later_session_et": q1_split_day.isoformat(),
        },
        "full_2025_split": {
            "sessions": len(all_days),
            "train_sessions": full_split_index,
            "first_later_session_et": full_split_day.isoformat(),
        },
        "sources": {
            ticker: data["provenance"] for ticker, data in contract_data.items()
        },
        "pass_counts": {
            key: sum(row["passes"][key] for row in transfers)
            for key in ("full_2025", "full_2025_train", "full_2025_later")
        },
        "top_nqh5_training_ranked_transferred": transfers,
        "limitations": [
            "The 3456-setting screen ranks only on NQH5's first 70% but is a broad repeated search and may overfit that training slice.",
            "NQH5's Q1 2025 dates overlap prior 5-minute MNQ proxy research; later 2025 windows are not pristine final validation.",
            "The candidate remains a Python replay profile until TradingView compile and broker-emulator parity are observed.",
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
        "grid_combinations": result["grid"]["combinations"],
        "pass_counts": result["pass_counts"],
        "top_training_transfers": [
            {
                "settings": row["settings"],
                "full_2025": row["full_2025"],
                "full_2025_later": row["full_2025_later"],
            }
            for row in result["top_nqh5_training_ranked_transferred"][:5]
        ],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
