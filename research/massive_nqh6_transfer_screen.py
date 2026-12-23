"""Train-rank a coarse NQH6 Q1 screen and transfer its top rows to NQZ6."""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import nq_1m_supertrend_ride_research as rr


DEFAULT_NQH6 = Path("/workspace/nq_validation_data/nqh6_q1_2026_1m_v2.csv")
DEFAULT_NQZ6 = stress.DEFAULT_SOURCE
DEFAULT_OUTPUT = Path("research/massive_nqh6_transfer_screen_2026q1_to_nqz6_2026q4.json")
LENGTHS = (7, 10, 14, 20)
FACTORS = (2.0, 2.5, 3.0, 3.5)
TARGETS = (13.0, 20.0, 30.0)
RISK_CAPS = (40.0, 80.0, 100.0)
COOLDOWNS = (240, 360, 480)
GATES = grid.GATES
MIN_TRAIN_TRADES = 10


def compact(metric: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "win_rate_pct", "profit_factor",
        "net_usd", "trades_per_5_sessions", "max_trade_close_drawdown_usd",
        "win_rate_wilson95_interval_pct",
    )
    return {key: metric.get(key) for key in keys}


def filter_rth_open_boundary(signals: dict[int, rr.Signal]) -> tuple[dict[int, rr.Signal], int]:
    opens: dict[date, int] = {}
    kept: dict[int, rr.Signal] = {}
    excluded = 0
    for ts, signal in signals.items():
        day = rr.et_datetime(ts).date()
        open_ts = opens.setdefault(
            day, int(datetime.combine(day, time(9, 30), rr.ET).timestamp())
        )
        if ts + 60 == open_ts:
            excluded += 1
        else:
            kept[ts] = signal
    return kept, excluded


def prepare(raw: list[rr.Bar], length: int, factor: float
            ) -> tuple[dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], int]:
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    signals, context = grid.build_signals(raw, ha20, standard60, length, factor)
    filtered, excluded = filter_rth_open_boundary(signals)
    return filtered, context, excluded


def run(nqh6_source: Path = DEFAULT_NQH6,
        nqz6_source: Path = DEFAULT_NQZ6,
        output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    q1, q1_info = stress.load_contract(
        nqh6_source, "NQH6", date(2026, 1, 2), date(2026, 3, 19)
    )
    q4, q4_info = stress.load_contract(
        nqz6_source, "NQZ6", date(2026, 10, 1), date(2026, 12, 11)
    )
    _, q1_days = rr.rth_calendar(q1)
    _, q4_days = rr.rth_calendar(q4)
    if len(q1_days) < 2 or len(q4_days) < 2:
        raise ValueError("Both contract windows need at least two RTH sessions")
    q1_split_index = max(1, min(len(q1_days) - 1, int(len(q1_days) * 0.70)))
    q4_split_index = max(1, min(len(q4_days) - 1, int(len(q4_days) * 0.70)))
    q1_split = q1_days[q1_split_index]
    q4_split = q4_days[q4_split_index]

    rows: list[dict[str, Any]] = []
    prepared: dict[tuple[int, float], tuple[
        dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], int
    ]] = {}
    for length in LENGTHS:
        for factor in FACTORS:
            signals, context, excluded = prepare(q1, length, factor)
            prepared[(length, factor)] = signals, context, excluded
            for gates in GATES:
                for target in TARGETS:
                    for risk in RISK_CAPS:
                        for cooldown in COOLDOWNS:
                            trades, _ = stress.simulate_pine_orders(
                                q1, signals, context,
                                target_points=target,
                                max_initial_risk_points=risk,
                                cooldown_minutes=cooldown,
                                gates=gates,
                            )
                            full = stress.metric(trades, None, None, q1_days)
                            train = stress.metric(
                                trades, q1_days[0], q1_split, q1_days
                            )
                            later = stress.metric(
                                trades, q1_split, None, q1_days
                            )
                            weekly = stress.complete_week_counts(trades, q1_days)
                            below_three = sum(
                                week["completed_trades"] < 3 for week in weekly
                            )
                            rows.append({
                                "length": length,
                                "factor": factor,
                                "gate_minutes": list(gates),
                                "target_points": target,
                                "risk_cap_points": risk,
                                "cooldown_minutes": cooldown,
                                "boundary_signals_excluded": excluded,
                                "full": compact(full),
                                "train": compact(train),
                                "later_split": compact(later),
                                "full_et_weeks_below_three_trades": below_three,
                                "passes": {
                                    "full": stress_passes(full, below_three),
                                    "train": stress_passes(train),
                                    "later_split": stress_passes(later),
                                },
                            })

    ranked = sorted(
        [row for row in rows if row["train"]["trades"] >= MIN_TRAIN_TRADES],
        key=lambda row: (
            row["train"]["profit_factor"] or 0,
            row["train"]["win_rate_pct"] or 0,
            row["train"]["net_usd"] or 0,
        ),
        reverse=True,
    )
    nqh6_pass_rows = [row for row in rows if any(row["passes"].values())]
    nqh6_full_pass_rows = [row for row in rows if row["passes"]["full"]]
    transfer_candidates: list[tuple[str, dict[str, Any]]] = []
    seen_settings: set[tuple[Any, ...]] = set()
    for origin, candidate_rows in (
        ("nqh6_training_rank", ranked[:20]),
        ("nqh6_full_pass", nqh6_full_pass_rows),
    ):
        for row in candidate_rows:
            key = (
                row["length"], row["factor"], tuple(row["gate_minutes"]),
                row["target_points"], row["risk_cap_points"], row["cooldown_minutes"],
            )
            if key not in seen_settings:
                transfer_candidates.append((origin, row))
                seen_settings.add(key)

    transfer_rows: list[dict[str, Any]] = []
    q4_ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(q4, 20))
    q4_standard60 = grid.aggregate_utc(q4, 60)
    q4_prepared: dict[tuple[int, float], tuple[
        dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], int
    ]] = {}
    for origin, row in transfer_candidates:
        key = (row["length"], row["factor"])
        if key not in q4_prepared:
            q4_signals, q4_context = grid.build_signals(
                q4, q4_ha20, q4_standard60, row["length"], row["factor"]
            )
            q4_filtered, q4_excluded = filter_rth_open_boundary(q4_signals)
            q4_prepared[key] = (q4_filtered, q4_context, q4_excluded)
        signals, context, excluded = q4_prepared[key]
        trades, _ = stress.simulate_pine_orders(
            q4, signals, context,
            target_points=row["target_points"],
            max_initial_risk_points=row["risk_cap_points"],
            cooldown_minutes=row["cooldown_minutes"],
            gates=tuple(row["gate_minutes"]),
        )
        full = stress.metric(trades, None, None, q4_days)
        train = stress.metric(trades, q4_days[0], q4_split, q4_days)
        later = stress.metric(trades, q4_split, None, q4_days)
        transfer_rows.append({
            "candidate_origin": origin,
            "settings": {
                "length": row["length"], "factor": row["factor"],
                "gate_minutes": row["gate_minutes"],
                "target_points": row["target_points"],
                "risk_cap_points": row["risk_cap_points"],
                "cooldown_minutes": row["cooldown_minutes"],
            },
            "nqh6_training": row["train"],
            "nqh6_later_split": row["later_split"],
            "nqz6_full": compact(full),
            "nqz6_train": compact(train),
            "nqz6_later_split": compact(later),
            "nqz6_boundary_signals_excluded": excluded,
        })

    lead_settings = {
        "length": 14, "factor": 3.0, "gate_minutes": [10, 20, 60],
        "target_points": 13.0, "risk_cap_points": 100.0,
        "cooldown_minutes": 480,
    }
    lead_row = next(
        row for row in rows
        if row["length"] == 14 and row["factor"] == 3.0
        and row["gate_minutes"] == [10, 20, 60]
        and row["target_points"] == 13.0 and row["risk_cap_points"] == 100.0
        and row["cooldown_minutes"] == 480
    )
    result = {
        "status": "nqh6_train_ranked_transfer_screen_not_untouched_final_holdout",
        "sources": {"nqh6_q1": q1_info, "nqz6_q4": q4_info},
        "grid": {
            "combinations": len(rows),
            "lengths": list(LENGTHS), "factors": list(FACTORS),
            "gates_minutes": [list(gate) for gate in GATES],
            "targets_points": list(TARGETS), "risk_caps_points": list(RISK_CAPS),
            "cooldowns_minutes": list(COOLDOWNS),
            "strict_rth_open_boundary_guard": True,
            "ranking": "NQH6 training PF, then win rate, then net; later and NQZ6 do not rank",
            "min_train_trades": MIN_TRAIN_TRADES,
        },
        "nqh6_split": {
            "sessions": len(q1_days), "train_sessions": q1_split_index,
            "first_later_session_et": q1_split.isoformat(),
        },
        "nqz6_transfer_period": {
            "sessions": len(q4_days), "first_session_et": q4_days[0].isoformat(),
            "last_session_et": q4_days[-1].isoformat(),
        },
        "nqh6_pass_counts": {
            "full": sum(row["passes"]["full"] for row in rows),
            "train": sum(row["passes"]["train"] for row in rows),
            "later_split": sum(row["passes"]["later_split"] for row in rows),
        },
        "nqh6_pass_rows": [
            {
                "length": row["length"], "factor": row["factor"],
                "gate_minutes": row["gate_minutes"],
                "target_points": row["target_points"],
                "risk_cap_points": row["risk_cap_points"],
                "cooldown_minutes": row["cooldown_minutes"],
                "full": row["full"], "train": row["train"],
                "later_split": row["later_split"], "passes": row["passes"],
            }
            for row in nqh6_pass_rows
        ],
        "nqh6_selected_lead_profile": lead_row,
        "top_nqh6_training_ranked": ranked[:20],
        "nqh6_top_training_and_full_pass_rows_transferred_to_nqz6": transfer_rows,
        "limitations": [
            "NQH6 Q1 2026 is a contract/feed transfer sample, but its dates overlap prior broad 5m NQ-equivalent research; it is not a pristine final holdout.",
            "NQZ6 Q4 2026 was previously searched and is included only as a transfer check.",
            "The 3456-case NQH6 grid is a repeated search and may overfit the Q1 window.",
            "The local Python screen does not establish TradingView or live broker-emulator parity.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def stress_passes(metric: dict[str, Any], weeks_below_three: int | None = None) -> bool:
    return (
        metric["win_rate_pct"] is not None and metric["win_rate_pct"] >= 92.0
        and metric["profit_factor"] is not None and metric["profit_factor"] >= 2.1
        and metric["trades_per_5_sessions"] >= 3.0
        and (weeks_below_three is None or weeks_below_three == 0)
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nqh6-source", type=Path, default=DEFAULT_NQH6)
    parser.add_argument("--nqz6-source", type=Path, default=DEFAULT_NQZ6)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run(args.nqh6_source, args.nqz6_source, args.output)
    print(json.dumps({
        "status": result["status"],
        "combinations": result["grid"]["combinations"],
        "nqh6_pass_counts": result["nqh6_pass_counts"],
        "selected_lead_nqh6_full": result["nqh6_selected_lead_profile"]["full"],
        "top_training_ranked": result["top_nqh6_training_ranked"][:5],
        "top_training_and_full_pass_transfer_to_nqz6": result["nqh6_top_training_and_full_pass_rows_transferred_to_nqz6"][:5],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
