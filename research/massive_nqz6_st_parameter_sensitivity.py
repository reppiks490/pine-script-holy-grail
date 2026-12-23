"""Screen a coarse 1m Supertrend/HTF/bracket grid on NQZ6 1m data."""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nqz6_st_parameter_sensitivity_2026-10-01_to_2026-12-11.json")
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


def passes(metric: dict[str, Any], weeks_below_three: int | None = None) -> bool:
    return (
        metric["win_rate_pct"] is not None
        and metric["win_rate_pct"] >= 92.0
        and metric["profit_factor"] is not None
        and metric["profit_factor"] >= 2.1
        and metric["trades_per_5_sessions"] >= 3.0
        and (weeks_below_three is None or weeks_below_three == 0)
    )


def run(source: Path = stress.DEFAULT_SOURCE,
        output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    raw, source_info = stress.load_contract(
        source, "NQZ6", date(2026, 10, 1), date(2026, 12, 11)
    )
    _, session_days = rr.rth_calendar(raw)
    if len(session_days) < 2:
        raise ValueError("At least two NQZ6 RTH dates are required")
    split_index = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_day = session_days[split_index]
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    rows: list[dict[str, Any]] = []

    for length in LENGTHS:
        for factor in FACTORS:
            signals, st_context = grid.build_signals(raw, ha20, standard60, length, factor)
            for gates in GATES:
                for target in TARGETS:
                    for risk_cap in RISK_CAPS:
                        for cooldown in COOLDOWNS:
                            trades, order_info = stress.simulate_pine_orders(
                                raw,
                                signals,
                                st_context,
                                target_points=target,
                                max_initial_risk_points=risk_cap,
                                cooldown_minutes=cooldown,
                                gates=gates,
                            )
                            full = stress.metric(trades, None, None, session_days)
                            train = stress.metric(
                                trades, session_days[0], split_day, session_days
                            )
                            later = stress.metric(
                                trades, split_day, None, session_days
                            )
                            weekly = stress.complete_week_counts(trades, session_days)
                            below_three = sum(
                                week["completed_trades"] < 3 for week in weekly
                            )
                            rows.append({
                                "length": length,
                                "factor": factor,
                                "gate_minutes": list(gates),
                                "target_points": target,
                                "risk_cap_points": risk_cap,
                                "cooldown_minutes": cooldown,
                                "full": compact(full),
                                "train": compact(train),
                                "later_split": compact(later),
                                "full_et_weeks": weekly,
                                "full_et_weeks_below_three_trades": below_three,
                                "passes": {
                                    "full": passes(full, below_three),
                                    "train": passes(train),
                                    "later_split": passes(later),
                                },
                                "order_diagnostics": order_info,
                            })

    eligible = [row for row in rows if row["train"]["trades"] >= MIN_TRAIN_TRADES]
    ranked = sorted(
        eligible,
        key=lambda row: (
            row["train"]["profit_factor"] or 0,
            row["train"]["win_rate_pct"] or 0,
            row["train"]["net_usd"] or 0,
        ),
        reverse=True,
    )
    result = {
        "status": "coarse_st_parameter_screen_not_untouched_final_holdout",
        "source": source_info,
        "grid": {
            "combinations": len(rows),
            "lengths": list(LENGTHS),
            "factors": list(FACTORS),
            "gates_minutes": [list(gate) for gate in GATES],
            "targets_points": list(TARGETS),
            "risk_caps_points": list(RISK_CAPS),
            "cooldowns_minutes": list(COOLDOWNS),
            "signal": "confirmed 1m Supertrend flip; HTF values are previous completed bars",
            "ranking": "training PF, then training win rate, then training net; later split is not used",
            "min_train_trades_for_ranking": MIN_TRAIN_TRADES,
            "thresholds": {
                "win_rate_pct": 92.0,
                "profit_factor": 2.1,
                "trades_per_five_sessions": 3.0,
                "no_full_et_week_below_three": True,
            },
        },
        "split": {
            "sessions": len(session_days),
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "pass_counts": {
            "full": sum(row["passes"]["full"] for row in rows),
            "train": sum(row["passes"]["train"] for row in rows),
            "later_split": sum(row["passes"]["later_split"] for row in rows),
        },
        "top_training_ranked": ranked[:20],
        "all_rows": rows,
        "limitations": [
            "The NQZ6 window overlaps prior NQ research and is not an untouched final holdout.",
            "This coarse grid is a screening study; repeated search on the same 52-session sample creates selection risk.",
            "The later split is reported for transfer only and is not used to rank settings.",
            "HTF values are reconstructed from the same 1m feed; TradingView merge and fill parity remain unverified.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=stress.DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run(args.source, args.output)
    print(json.dumps({
        "status": result["status"],
        "combinations": result["grid"]["combinations"],
        "pass_counts": result["pass_counts"],
        "top_training_ranked": result["top_training_ranked"][:10],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
