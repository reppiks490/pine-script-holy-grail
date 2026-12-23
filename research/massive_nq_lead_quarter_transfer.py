"""Transfer the screened 1m lead across four dated NQ contract windows."""
from __future__ import annotations

import json
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nq_lead_quarter_transfer_2026.json")
PROFILE = {
    "length": 14,
    "factor": 3.0,
    "gates": (10, 20, 60),
    "target_points": 13.0,
    "risk_cap_points": 100.0,
    "cooldown_minutes": 480,
}
PERIODS = (
    ("NQH6_Q1_2026", Path("/workspace/nq_validation_data/nqh6_q1_2026_1m_v2.csv"),
     "NQH6", date(2026, 1, 2), date(2026, 3, 19)),
    ("NQM6_Q2_2026", Path("/workspace/nq_validation_data/nqm6_q2_2026_1m.csv"),
     "NQM6", date(2026, 4, 1), date(2026, 6, 19)),
    ("NQU6_Q3_2026", Path("/workspace/nq_validation_data/nqu6_q3_2026_full_1m.csv"),
     "NQU6", date(2026, 6, 20), date(2026, 9, 18)),
    ("NQZ6_Q4_2026", Path("/workspace/nq_validation_data/nq_front_month_1m_2026-10-01_to_2026-12-22.csv"),
     "NQZ6", date(2026, 10, 1), date(2026, 12, 11)),
)


def filter_boundary(signals: dict[int, rr.Signal]) -> tuple[dict[int, rr.Signal], int]:
    boundary: dict[int, rr.Signal] = {}
    for ts, signal in signals.items():
        day = rr.et_datetime(ts).date()
        open_ts = int(datetime.combine(day, time(9, 30), rr.ET).timestamp())
        if ts + 60 == open_ts:
            boundary[ts] = signal
    return {ts: signal for ts, signal in signals.items() if ts not in boundary}, len(boundary)


def compact(metric: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "losses", "win_rate_pct",
        "win_rate_wilson95_interval_pct", "profit_factor", "net_usd",
        "expectancy_usd_per_trade", "trades_per_5_sessions",
        "max_trade_close_drawdown_usd", "average_win_usd", "average_loss_usd",
        "exit_reasons",
    )
    return {key: metric.get(key) for key in keys}


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    periods: list[dict[str, Any]] = []
    total_trades = total_wins = total_sessions = 0
    total_gross_wins = total_gross_losses = total_net = 0.0
    total_full_weeks = total_weeks_below_three = 0

    for label, path, ticker, start, end in PERIODS:
        raw, source_info = stress.load_contract(path, ticker, start, end)
        ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
        standard60 = grid.aggregate_utc(raw, 60)
        signals, context = grid.build_signals(
            raw, ha20, standard60, PROFILE["length"], PROFILE["factor"]
        )
        signals, boundary_excluded = filter_boundary(signals)
        trades, order_info = stress.simulate_pine_orders(
            raw, signals, context,
            target_points=PROFILE["target_points"],
            max_initial_risk_points=PROFILE["risk_cap_points"],
            cooldown_minutes=PROFILE["cooldown_minutes"],
            gates=PROFILE["gates"],
        )
        _, days = rr.rth_calendar(raw)
        full = stress.metric(trades, None, None, days)
        split_index = max(1, min(len(days) - 1, int(len(days) * 0.70)))
        split_day = days[split_index]
        train = stress.metric(trades, days[0], split_day, days)
        later = stress.metric(trades, split_day, None, days)
        weeks = stress.complete_week_counts(trades, days)
        below_three = sum(week["completed_trades"] < 3 for week in weeks)
        periods.append({
            "label": label,
            "contract": ticker,
            "source": source_info,
            "boundary_signals_excluded": boundary_excluded,
            "split": {
                "train_sessions": split_index,
                "first_later_session_et": split_day.isoformat(),
            },
            "full": compact(full),
            "train": compact(train),
            "later_split": compact(later),
            "full_et_weeks": weeks,
            "full_et_weeks_below_three_trades": below_three,
            "order_diagnostics": order_info,
        })
        total_trades += full["trades"]
        total_wins += full["wins"]
        total_sessions += full["sessions"]
        total_net += full["net_usd"]
        total_gross_wins += (full["average_win_usd"] or 0.0) * full["wins"]
        total_gross_losses += abs((full["average_loss_usd"] or 0.0) * full["losses"])
        total_full_weeks += len(weeks)
        total_weeks_below_three += below_three

    result = {
        "status": "post_selection_cross_contract_transfer_not_untouched_final_holdout",
        "profile": {
            "length": PROFILE["length"],
            "factor": PROFILE["factor"],
            "gates_minutes": list(PROFILE["gates"]),
            "target_points": PROFILE["target_points"],
            "risk_cap_points": PROFILE["risk_cap_points"],
            "cooldown_minutes": PROFILE["cooldown_minutes"],
            "strict_09_30_boundary_guard": True,
        },
        "periods": periods,
        "pooled_disjoint_windows": {
            "sessions": total_sessions,
            "trades": total_trades,
            "wins": total_wins,
            "win_rate_pct": 100.0 * total_wins / total_trades if total_trades else None,
            "profit_factor": total_gross_wins / total_gross_losses if total_gross_losses else None,
            "net_usd": total_net,
            "trades_per_5_sessions": 5.0 * total_trades / total_sessions if total_sessions else None,
            "full_et_weeks": total_full_weeks,
            "weeks_below_three_trades": total_weeks_below_three,
            "continuous_drawdown_reported": False,
        },
        "limitations": [
            "The lead was selected on NQZ6 Q4; later NQZ6 data is therefore not an untouched holdout.",
            "NQH6/NQM6/NQU6 windows overlap prior broad 5m NQ-equivalent research and are transfer checks, not pristine validation.",
            "The pooled windows are disjoint and do not form a continuous equity curve; no pooled drawdown is asserted.",
            "Massive per-contract bars and the Python order model are not TradingView native fill verification.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    result = run()
    print(json.dumps({
        "status": result["status"],
        "profile": result["profile"],
        "periods": [
            {"label": p["label"], "sessions": p["full"]["sessions"],
             "trades": p["full"]["trades"], "win_rate_pct": p["full"]["win_rate_pct"],
             "profit_factor": p["full"]["profit_factor"], "net_usd": p["full"]["net_usd"],
             "weeks_below_three": p["full_et_weeks_below_three_trades"]}
            for p in result["periods"]
        ],
        "pooled_disjoint_windows": result["pooled_disjoint_windows"],
        "output": str(DEFAULT_OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
