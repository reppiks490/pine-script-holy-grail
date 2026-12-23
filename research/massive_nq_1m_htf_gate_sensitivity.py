"""Screen the Pine candidate's predeclared HTF gate modes on NQZ6 1m data.

This is cross-source development evidence only. It holds the 1m Supertrend
signal fixed and compares the eight gate combinations already exposed by the
Pine input. It does not select a gate or bracket from the later split.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path(
    "research/massive_nq_1m_htf_gate_sensitivity_NQZ6_2026-10-01_to_2026-12-11.json"
)
GATE_MODES = (
    (), (10,), (20,), (10, 20), (60,), (10, 60), (20, 60), (10, 20, 60),
)
BRACKET_PROFILES = (
    {
        "name": "frozen_default",
        "target_points": 20.0,
        "max_initial_risk_points": 80.0,
        "cooldown_minutes": 360,
    },
    {
        "name": "prior_training_pf_leader",
        "target_points": 13.0,
        "max_initial_risk_points": 40.0,
        "cooldown_minutes": 480,
    },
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

    # All HTF sources use the same extended-session standard 1m tape. UTC
    # aggregation is aligned to 10m, 20m, and 60m boundaries, which also fall
    # on ET minute boundaries.
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    signals, st_context = grid.build_signals(raw, ha20, standard60, 14, 3.5)

    profile_results: list[dict[str, Any]] = []
    first_week_monday = session_days[0] - timedelta(days=session_days[0].weekday())
    for profile in BRACKET_PROFILES:
        rows: list[dict[str, Any]] = []
        for gates in GATE_MODES:
            trades, order_info = stress.simulate_pine_orders(
                raw,
                signals,
                st_context,
                target_points=profile["target_points"],
                max_initial_risk_points=profile["max_initial_risk_points"],
                cooldown_minutes=profile["cooldown_minutes"],
                gates=gates,
            )
            weekly = stress.complete_week_counts(trades, session_days)
            full_weeks = [
                row for row in weekly
                if date.fromisoformat(row["monday_et"]) > first_week_monday
            ]
            rows.append({
                "gate_minutes": list(gates),
                "full": stress.metric(trades, None, None, session_days),
                "train": stress.metric(
                    trades, session_days[0], split_day, session_days
                ),
                "later_split": stress.metric(
                    trades, split_day, None, session_days
                ),
                "full_et_weeks": len(full_weeks),
                "weeks_below_three_trades": sum(
                    row["completed_trades"] < 3 for row in full_weeks
                ),
                "weekly_trade_counts": full_weeks,
                "order_diagnostics": order_info,
            })
        profile_results.append({"bracket_profile": profile, "gate_results": rows})

    result = {
        "status": "cross_source_htf_gate_screen_not_untouched_final_holdout",
        "source": source_info,
        "signal": {
            "chart": "standard 1m NQ front-month contract",
            "entry": "confirmed 1m Supertrend(14, 3.5) flip at next available open",
            "htf_context": "previous completed 10m/20m Heikin Ashi and 60m standard Supertrend",
            "gate_modes": [list(mode) for mode in GATE_MODES],
            "signal_count": len(signals),
        },
        "split": {
            "method": "first 70% of RTH sessions for train; later 30% reported once",
            "sessions": len(session_days),
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "costs": {
            "commission_per_side_usd": stress.COMMISSION,
            "slippage_ticks_per_market_fill": stress.FILL_COSTS["slippage_ticks"],
            "point_value_usd": stress.FILL_COSTS["point_value"],
        },
        "profiles": profile_results,
        "limitations": [
            "This NQZ6 window overlaps prior 5m research and the later split is already seen; results are not an untouched final holdout.",
            "The HTF gate modes are the Pine's predeclared options; no gate or bracket is selected from later-split results.",
            "10m/20m Heikin Ashi and 60m standard contexts are reconstructed from the same Massive 1m feed; TradingView merge behavior remains unverified.",
            "Python OHLC replay is not TradingView broker-emulator or live-fill parity.",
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
    compact = []
    for profile in result["profiles"]:
        for row in profile["gate_results"]:
            compact.append({
                "profile": profile["bracket_profile"]["name"],
                "gate": row["gate_minutes"],
                "full": {
                    key: row["full"][key]
                    for key in ("trades", "win_rate_pct", "profit_factor", "net_usd")
                },
                "train": {
                    key: row["train"][key]
                    for key in ("trades", "win_rate_pct", "profit_factor", "net_usd")
                },
                "later_split": {
                    key: row["later_split"][key]
                    for key in ("trades", "win_rate_pct", "profit_factor", "net_usd")
                },
                "weeks_below_three_trades": row["weeks_below_three_trades"],
            })
    print(json.dumps({
        "status": result["status"],
        "combinations": len(compact),
        "results": compact,
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
