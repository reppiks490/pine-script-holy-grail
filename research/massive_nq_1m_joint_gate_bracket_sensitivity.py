"""Screen predeclared HTF gates and bracket settings on NQZ6 1m data.

The entry signal is fixed to Supertrend(14, 3.5). The grid covers every Pine
HTF gate option plus target/risk/cooldown choices. Only the first 70% session
split ranks candidates; later-split results are reported for transfer analysis.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path(
    "research/massive_nq_1m_joint_gate_bracket_sensitivity_NQZ6_2026-10-01_to_2026-12-11.json"
)
TARGETS = (13.0, 15.0, 20.0, 25.0, 30.0)
RISK_CAPS = (40.0, 60.0, 80.0, 100.0)
COOLDOWNS = (240, 360, 480)
GATES = grid.GATES
MIN_TRAIN_TRADES = 10
MIN_WIN_RATE = 92.0
MIN_PROFIT_FACTOR = 2.1
MIN_TRADES_PER_FIVE_SESSIONS = 3.0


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
        and metric["win_rate_pct"] >= MIN_WIN_RATE
        and metric["profit_factor"] is not None
        and metric["profit_factor"] >= MIN_PROFIT_FACTOR
        and metric["trades_per_5_sessions"] >= MIN_TRADES_PER_FIVE_SESSIONS
        and (weeks_below_three is None or weeks_below_three == 0)
    )


def run(source: Path = stress.DEFAULT_SOURCE,
        output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    raw, source_info = stress.load_contract(
        source, "NQZ6", date(2026, 10, 1), date(2026, 12, 11)
    )
    _, session_days = rr.rth_calendar(raw)
    if len(session_days) < 2:
        raise ValueError("At least two RTH sessions are required for a split")
    split_index = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_day = session_days[split_index]

    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    signals, st_context = grid.build_signals(raw, ha20, standard60, 14, 3.5)

    rows: list[dict[str, Any]] = []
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
                    full_metric = stress.metric(trades, None, None, session_days)
                    train_metric = stress.metric(
                        trades, session_days[0], split_day, session_days
                    )
                    later_metric = stress.metric(
                        trades, split_day, None, session_days
                    )
                    weekly = stress.complete_week_counts(trades, session_days)
                    full_weeks = weekly
                    weeks_below_three = sum(
                        week["completed_trades"] < 3 for week in full_weeks
                    )
                    rows.append({
                        "gate_minutes": list(gates),
                        "target_points": target,
                        "max_initial_risk_points": risk_cap,
                        "cooldown_minutes": cooldown,
                        "full": compact(full_metric),
                        "train": compact(train_metric),
                        "later_split": compact(later_metric),
                        "full_et_weeks": len(full_weeks),
                        "full_et_weeks_below_three_trades": weeks_below_three,
                        "passes": {
                            "full": passes(full_metric, weeks_below_three),
                            "train": passes(train_metric),
                            "later_split": passes(later_metric),
                        },
                        "order_diagnostics": order_info,
                    })

    eligible = [row for row in rows if row["train"]["trades"] >= MIN_TRAIN_TRADES]
    ranked = sorted(
        eligible,
        key=lambda row: (
            row["train"]["profit_factor"],
            row["train"]["win_rate_pct"],
            row["train"]["net_usd"],
        ),
        reverse=True,
    )
    result = {
        "status": "joint_gate_bracket_screen_not_untouched_final_holdout",
        "source": source_info,
        "grid": {
            "combinations": len(rows),
            "signal": "confirmed 1m Supertrend(14, 3.5) flip",
            "gates_minutes": [list(gate) for gate in GATES],
            "targets_points": list(TARGETS),
            "risk_caps_points": list(RISK_CAPS),
            "cooldowns_minutes": list(COOLDOWNS),
            "ranking": "training profit factor, then training win rate, then training net P&L; later split is not used",
            "minimum_training_trades_for_ranking": MIN_TRAIN_TRADES,
            "pass_thresholds": {
                "win_rate_pct": MIN_WIN_RATE,
                "profit_factor": MIN_PROFIT_FACTOR,
                "trades_per_five_sessions": MIN_TRADES_PER_FIVE_SESSIONS,
                "no_full_et_week_below_three_trades": True,
            },
        },
        "split": {
            "sessions": len(session_days),
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "full_et_weeks_excluding_initial_partial_week": len(
            stress.complete_week_counts([], session_days)
        ),
        "pass_counts": {
            "full": sum(row["passes"]["full"] for row in rows),
            "train": sum(row["passes"]["train"] for row in rows),
            "later_split": sum(row["passes"]["later_split"] for row in rows),
        },
        "top_training_ranked": ranked[:20],
        "all_rows": rows,
        "limitations": [
            "This calendar window overlaps earlier 5m research and is not an untouched final holdout.",
            "Only training metrics rank the grid; later-split metrics are shown for transfer analysis.",
            "HTF bars are reconstructed from the same 1m feed; TradingView merge behavior remains unverified.",
            "Python OHLC model does not establish TradingView broker-emulator or live-fill parity.",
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
        "top_training_ranked": [
            {
                "gate_minutes": row["gate_minutes"],
                "target_points": row["target_points"],
                "max_initial_risk_points": row["max_initial_risk_points"],
                "cooldown_minutes": row["cooldown_minutes"],
                "train": row["train"],
                "later_split": row["later_split"],
                "full": row["full"],
            }
            for row in result["top_training_ranked"][:10]
        ],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
