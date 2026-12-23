"""Screen maximum-hold exits on the frozen NQZ6 1m Supertrend candidate."""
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
    "research/massive_nqz6_supertrend_time_exit_2026-10-01_to_2026-12-11.json"
)
MAX_HOLDS = (None, 5, 10, 15, 20, 30, 45, 60, 90, 120)
TARGET_POINTS = 20.0
RISK_CAP_POINTS = 80.0
COOLDOWN_MINUTES = 360
GATES = (20,)


def compact(metric: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "losses", "win_rate_pct",
        "profit_factor", "net_usd", "expectancy_usd_per_trade",
        "trades_per_5_sessions", "max_trade_close_drawdown_usd",
        "win_rate_wilson95_interval_pct", "exit_reasons",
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
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    signals, st_context = grid.build_signals(raw, ha20, standard60, 14, 3.5)
    _, session_days = rr.rth_calendar(raw)
    if len(session_days) < 2:
        raise ValueError("At least two NQZ6 RTH dates are required")
    split_index = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_day = session_days[split_index]
    rows: list[dict[str, Any]] = []
    for hold_minutes in MAX_HOLDS:
        trades = rr.simulate(
            raw,
            signals,
            st_context,
            TARGET_POINTS,
            RISK_CAP_POINTS,
            GATES,
            slippage_ticks=2,
            point_value=20.0,
            commission_per_side=2.5,
            cooldown_minutes=COOLDOWN_MINUTES,
            max_hold_minutes=hold_minutes,
        )
        full = stress.metric(trades, None, None, session_days)
        train = stress.metric(trades, session_days[0], split_day, session_days)
        later = stress.metric(trades, split_day, None, session_days)
        weekly = stress.complete_week_counts(trades, session_days)
        weeks_below_three = sum(
            week["completed_trades"] < 3 for week in weekly
        )
        holds = [(trade.exit_ts - trade.entry_ts) / 60.0 for trade in trades]
        rows.append({
            "max_hold_minutes": hold_minutes,
            "full": compact(full),
            "train": compact(train),
            "later_split": compact(later),
            "median_actual_hold_minutes": sorted(holds)[len(holds) // 2] if holds else None,
            "max_actual_hold_minutes": max(holds) if holds else None,
            "full_et_weeks": weekly,
            "full_et_weeks_below_three_trades": weeks_below_three,
            "passes": {
                "full": passes(full, weeks_below_three),
                "train": passes(train),
                "later_split": passes(later),
            },
        })

    baseline = rows[0]["full"]
    if (baseline["trades"] != 58 or baseline["wins"] != 47
            or abs(baseline["profit_factor"] - 1.1506043) > 1e-5
            or abs(baseline["net_usd"] - 2430.0) > 1e-5):
        raise AssertionError(f"Frozen NQZ6 baseline parity failed: {baseline}")

    result = {
        "status": "nqz6_time_exit_screen_not_untouched_final_holdout",
        "source": source_info,
        "locked_profile": {
            "signal": "confirmed 1m Supertrend(14, 3.5) flip",
            "gate": "previous completed 20m Heikin Ashi Supertrend",
            "target_points": TARGET_POINTS,
            "risk_cap_points": RISK_CAP_POINTS,
            "cooldown_minutes": COOLDOWN_MINUTES,
            "slippage_ticks_per_market_fill": 2,
            "commission_per_side_usd": 2.5,
            "point_value_usd": 20.0,
        },
        "time_exit_definition": (
            "At the first available RTH 1m open at or after the hold duration, close at market. "
            "Stop and target gaps at that boundary are checked first; otherwise adverse slippage applies."
        ),
        "split": {
            "sessions": len(session_days),
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "full_et_week_count": len(stress.complete_week_counts([], session_days)),
        "results": rows,
        "pass_counts": {
            "full": sum(row["passes"]["full"] for row in rows),
            "train": sum(row["passes"]["train"] for row in rows),
            "later_split": sum(row["passes"]["later_split"] for row in rows),
        },
        "limitations": [
            "This NQZ6 calendar window overlaps prior 5m research and is not an untouched holdout.",
            "The 20m HA and 60m standard contexts are reconstructed from the same 1m feed.",
            "The RTH-only simulator does not reproduce every close-deadline catch-up through missing chart bars.",
            "Time-exit market fills at the next available open need TradingView confirmation.",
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
        "holds": len(result["results"]),
        "pass_counts": result["pass_counts"],
        "results": [
            {
                "max_hold_minutes": row["max_hold_minutes"],
                "full": {key: row["full"][key] for key in ("trades", "win_rate_pct", "profit_factor", "net_usd", "max_trade_close_drawdown_usd")},
                "train": {key: row["train"][key] for key in ("trades", "win_rate_pct", "profit_factor", "net_usd")},
                "later_split": {key: row["later_split"][key] for key in ("trades", "win_rate_pct", "profit_factor", "net_usd")},
            }
            for row in result["results"]
        ],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
