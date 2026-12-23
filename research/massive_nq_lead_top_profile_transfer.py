"""Transfer NQH6 training-ranked and NQZ6 lead profiles across 2026 contracts."""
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
DEFAULT_NQM6 = Path("/workspace/nq_validation_data/nqm6_q2_2026_1m.csv")
DEFAULT_NQU6 = Path("/workspace/nq_validation_data/nqu6_q3_2026_full_1m.csv")
DEFAULT_NQZ6 = stress.DEFAULT_SOURCE
DEFAULT_GRID = Path("research/massive_nqh6_transfer_screen_2026q1_to_nqz6_2026q4.json")
DEFAULT_OUTPUT = Path("research/massive_nq_lead_top_profile_transfer_2026.json")
PERIODS = (
    ("NQH6_Q1_2026", "NQH6", date(2026, 1, 2), date(2026, 3, 19)),
    ("NQM6_Q2_2026", "NQM6", date(2026, 4, 1), date(2026, 6, 19)),
    ("NQU6_Q3_2026", "NQU6", date(2026, 6, 20), date(2026, 9, 18)),
    ("NQZ6_Q4_2026", "NQZ6", date(2026, 10, 1), date(2026, 12, 11)),
)
MIN_WIN_RATE = 92.0
MIN_PF = 2.1
MIN_TRADES_PER_FIVE = 3.0


def profile_key(profile: dict[str, Any]) -> tuple[Any, ...]:
    return (
        profile["length"], profile["factor"], tuple(profile["gate_minutes"]),
        profile["target_points"], profile["risk_cap_points"],
        profile["cooldown_minutes"],
    )


def filter_boundary(signals: dict[int, rr.Signal]) -> tuple[dict[int, rr.Signal], int]:
    filtered = {}
    excluded = 0
    for ts, signal in signals.items():
        day = rr.et_datetime(ts).date()
        open_ts = int(datetime.combine(day, time(9, 30), rr.ET).timestamp())
        if ts + 60 == open_ts:
            excluded += 1
        else:
            filtered[ts] = signal
    return filtered, excluded


def compact(metric: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "losses", "win_rate_pct",
        "win_rate_wilson95_interval_pct", "profit_factor", "net_usd",
        "expectancy_usd_per_trade", "trades_per_5_sessions",
        "max_trade_close_drawdown_usd", "average_win_usd", "average_loss_usd",
    )
    return {key: metric.get(key) for key in keys}


def passes(metric: dict[str, Any], weeks_below_three: int) -> bool:
    return (
        metric["win_rate_pct"] is not None
        and metric["win_rate_pct"] >= MIN_WIN_RATE
        and metric["profit_factor"] is not None
        and metric["profit_factor"] >= MIN_PF
        and metric["trades_per_5_sessions"] >= MIN_TRADES_PER_FIVE
        and weeks_below_three == 0
    )


def evaluate_period(source: Path, ticker: str, start: date, end: date,
                    profile: dict[str, Any]) -> dict[str, Any]:
    raw, info = stress.load_contract(source, ticker, start, end)
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    signals, context = grid.build_signals(
        raw, ha20, standard60, profile["length"], profile["factor"]
    )
    signals, excluded = filter_boundary(signals)
    trades, order_info = stress.simulate_pine_orders(
        raw, signals, context,
        target_points=profile["target_points"],
        max_initial_risk_points=profile["risk_cap_points"],
        cooldown_minutes=profile["cooldown_minutes"],
        gates=tuple(profile["gate_minutes"]),
    )
    _, days = rr.rth_calendar(raw)
    if len(days) < 2:
        raise ValueError(f"At least two RTH sessions are required for {ticker}")
    split_index = max(1, min(len(days) - 1, int(len(days) * 0.70)))
    split_day = days[split_index]
    weekly = stress.complete_week_counts(trades, days)
    below_three = sum(week["completed_trades"] < 3 for week in weekly)
    full = stress.metric(trades, None, None, days)
    train = stress.metric(trades, days[0], split_day, days)
    later = stress.metric(trades, split_day, None, days)
    return {
        "source": info,
        "sessions": len(days),
        "boundary_signals_excluded": excluded,
        "split": {
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "full": compact(full),
        "train": compact(train),
        "later_split": compact(later),
        "full_et_weeks": weekly,
        "full_et_weeks_below_three_trades": below_three,
        "passes": {
            "full": passes(full, below_three),
            "train": passes(train, sum(
                week["completed_trades"] < 3
                for week in stress.complete_week_counts(trades, days[:split_index])
            )),
            "later_split": passes(later, sum(
                week["completed_trades"] < 3
                for week in stress.complete_week_counts(trades, days[split_index:])
            )),
        },
        "order_diagnostics": order_info,
    }


def pooled_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    trades = sum(row["full"]["trades"] for row in results)
    wins = sum(row["full"]["wins"] for row in results)
    net = sum(row["full"]["net_usd"] for row in results)
    gross_wins = sum(
        (row["full"].get("average_win_usd") or 0.0) * row["full"]["wins"]
        for row in results
    )
    gross_losses = sum(
        abs((row["full"].get("average_loss_usd") or 0.0) * row["full"]["losses"])
        for row in results
    )
    return {
        "sessions": sum(row["sessions"] for row in results),
        "trades": trades,
        "wins": wins,
        "win_rate_pct": 100.0 * wins / trades if trades else None,
        "profit_factor": gross_wins / gross_losses if gross_losses else None,
        "net_usd": net,
        "trades_per_5_sessions": 5.0 * trades / sum(row["sessions"] for row in results),
        "full_et_weeks": sum(len(row["full_et_weeks"]) for row in results),
        "weeks_below_three_trades": sum(
            row["full_et_weeks_below_three_trades"] for row in results
        ),
        "continuous_drawdown_reported": False,
    }


def run(grid_path: Path = DEFAULT_GRID,
        nqh6_source: Path = DEFAULT_NQH6,
        nqm6_source: Path = DEFAULT_NQM6,
        nqu6_source: Path = DEFAULT_NQU6,
        nqz6_source: Path = DEFAULT_NQZ6,
        output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    q1 = json.loads(grid_path.read_text(encoding="utf-8"))
    candidates: list[tuple[str, dict[str, Any]]] = []
    seen: set[tuple[Any, ...]] = set()
    for row in q1["top_nqh6_training_ranked"][:20]:
        profile = {
            "length": row["length"], "factor": row["factor"],
            "gate_minutes": row["gate_minutes"],
            "target_points": row["target_points"],
            "risk_cap_points": row["risk_cap_points"],
            "cooldown_minutes": row["cooldown_minutes"],
        }
        key = profile_key(profile)
        if key not in seen:
            candidates.append(("nqh6_training_rank", profile))
            seen.add(key)
    for row in q1["nqh6_pass_rows"]:
        if not row["passes"]["full"]:
            continue
        profile = {
            "length": row["length"], "factor": row["factor"],
            "gate_minutes": row["gate_minutes"],
            "target_points": row["target_points"],
            "risk_cap_points": row["risk_cap_points"],
            "cooldown_minutes": row["cooldown_minutes"],
        }
        key = profile_key(profile)
        if key not in seen:
            candidates.append(("nqh6_full_pass", profile))
            seen.add(key)
    lead = {
        "length": 14, "factor": 3.0, "gate_minutes": [10, 20, 60],
        "target_points": 13.0, "risk_cap_points": 100.0,
        "cooldown_minutes": 480,
    }
    if profile_key(lead) not in seen:
        candidates.append(("nqz6_screened_lead", lead))

    paths = {"NQH6_Q1_2026": (nqh6_source, "NQH6", date(2026, 1, 2), date(2026, 3, 19)),
             "NQM6_Q2_2026": (nqm6_source, "NQM6", date(2026, 4, 1), date(2026, 6, 19)),
             "NQU6_Q3_2026": (nqu6_source, "NQU6", date(2026, 6, 20), date(2026, 9, 18)),
             "NQZ6_Q4_2026": (nqz6_source, "NQZ6", date(2026, 10, 1), date(2026, 12, 11))}
    candidate_results = []
    for origin, profile in candidates:
        period_results = {}
        for label, (path, ticker, start, end) in paths.items():
            period_results[label] = evaluate_period(path, ticker, start, end, profile)
        candidate_results.append({
            "origin": origin,
            "profile": profile,
            "period_results": period_results,
            "pooled_disjoint_windows": pooled_metrics(list(period_results.values())),
            "periods_passing_full": sum(
                result["passes"]["full"] for result in period_results.values()
            ),
        })
    result = {
        "status": "top_q1_candidates_cross_contract_screen_not_untouched_holdout",
        "selection_source": {
            "grid_file": str(grid_path),
            "method": "top 20 NQH6 Q1 training-ranked profiles plus all NQH6 full-pass rows and the NQZ6 screened lead",
        },
        "candidate_count": len(candidate_results),
        "candidates": candidate_results,
        "limitations": [
            "All four periods have been inspected in this study; these are cross-contract transfers, not an untouched final holdout.",
            "NQH6/NQM6/NQU6 periods overlap prior broad 5m NQ-equivalent studies.",
            "The pooled disjoint-window trade totals do not form a continuous equity curve; no pooled drawdown is asserted.",
            "Python order simulations and local PineTS do not establish TradingView native compilation or live broker fills.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, default=DEFAULT_GRID)
    parser.add_argument("--nqh6-source", type=Path, default=DEFAULT_NQH6)
    parser.add_argument("--nqm6-source", type=Path, default=DEFAULT_NQM6)
    parser.add_argument("--nqu6-source", type=Path, default=DEFAULT_NQU6)
    parser.add_argument("--nqz6-source", type=Path, default=DEFAULT_NQZ6)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run(args.grid, args.nqh6_source, args.nqm6_source,
                 args.nqu6_source, args.nqz6_source, args.output)
    print(json.dumps({
        "status": result["status"],
        "candidate_count": result["candidate_count"],
        "candidates": [
            {"origin": c["origin"], "profile": c["profile"],
             "pooled": c["pooled_disjoint_windows"],
             "periods_passing_full": c["periods_passing_full"]}
            for c in result["candidates"]
        ],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
