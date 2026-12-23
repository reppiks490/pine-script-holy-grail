"""Screen fixed 5m/15m opening-range alternatives on 2025 NQ 1m RTH bars."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

import massive_nqz6_orb_stress as orb_stress
import orb_ha_replay as orb
import massive_nq_2025_lead_transfer as year
import nq_1m_supertrend_ride_research as rr


DEFAULT_SOURCE = Path("/workspace/nq_validation_data/nq_2025_front_month_rth_1m.csv")
DEFAULT_OUTPUT = Path("research/massive_nq_2025_orb_transfer.json")
RANGES = (5, 15)
STOP_MODES = ("other_side", "middle", "cap_20", "cap_40", "cap_80")


def compact(metrics: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "trades", "wins", "losses", "win_rate_pct", "profit_factor", "net_usd",
        "expectancy_usd", "max_close_to_close_drawdown_usd",
        "median_initial_stop_distance_pts", "max_initial_stop_distance_pts",
        "trades_per_5_rth_days", "exit_reasons",
    )
    return {key: metrics.get(key) for key in keys}


def pass_goal(metrics: dict[str, Any], weeks_below_three: int = 0) -> bool:
    return (
        metrics.get("win_rate_pct") is not None
        and metrics["win_rate_pct"] >= 92.0
        and metrics.get("profit_factor") is not None
        and metrics["profit_factor"] >= 2.1
        and metrics.get("trades_per_5_rth_days", 0.0) >= 3.0
        and weeks_below_three == 0
    )


def run(source: Path = DEFAULT_SOURCE, output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    raw, load_info = rr.load_bars(source)
    provenance = {
        key: value for key, value in load_info.items()
        if key not in {"archive_member", "source_member", "source"}
    }
    provenance.update({
        "provider": "Massive futures aggregates, standardized active-front-month RTH chain",
        "source_file": str(source.resolve()),
        "source_file_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "contract_inputs": [
            {
                "ticker": ticker,
                "active_start_et": active_start.isoformat(),
                "active_end_et": active_end.isoformat(),
                "source_file": str((year.DATA_DIR / filename).resolve()),
                "source_file_sha256": hashlib.sha256(
                    (year.DATA_DIR / filename).read_bytes()
                ).hexdigest(),
            }
            for ticker, filename, active_start, active_end in year.ACTIVE_CONTRACTS
        ],
    })
    days = sorted(orb.rth_bars_by_date(raw))
    if len(days) < 2:
        raise ValueError("At least two observed 2025 RTH sessions are required")
    split_index = max(1, min(len(days) - 1, int(len(days) * 0.70)))
    split_day = days[split_index]
    rows: list[dict[str, Any]] = []
    for range_minutes in RANGES:
        signals, diagnostics = orb.breakout_signals(raw, "none", range_minutes)
        for stop_mode in STOP_MODES:
            trades = orb.simulate(raw, signals, stop_mode)
            train = [trade for trade in trades if trade["day"] < split_day]
            later = [trade for trade in trades if trade["day"] >= split_day]
            full_metrics = orb.metrics(trades, len(days))
            train_metrics = orb.metrics(train, sum(day < split_day for day in days))
            later_metrics = orb.metrics(later, sum(day >= split_day for day in days))
            weeks = orb_stress.full_week_trade_counts(trades, days)
            weeks_below = sum(week["completed_trades"] < 3 for week in weeks)
            rows.append({
                "range_minutes": range_minutes,
                "stop_mode": stop_mode,
                "htf_gate": "none",
                "diagnostics": diagnostics,
                "full": compact(full_metrics),
                "train": compact(train_metrics),
                "later": compact(later_metrics),
                "full_et_weeks": weeks,
                "full_et_weeks_below_three_trades": weeks_below,
                "passes": {
                    "full": pass_goal(full_metrics, weeks_below),
                    "train": pass_goal(train_metrics),
                    "later": pass_goal(later_metrics),
                },
            })
    result = {
        "status": "2025_orb_alternative_screen_not_untouched_final_holdout",
        "source": provenance,
        "split": {
            "sessions": len(days),
            "train_sessions": split_index,
            "first_later_session_et": split_day,
        },
        "mechanism": {
            "opening_ranges_minutes": list(RANGES),
            "stop_modes": list(STOP_MODES),
            "htf_gate": "none",
            "target_points": orb.TP_POINTS,
            "costs": {
                "slippage_ticks_per_market_side": orb.SLIPPAGE_TICKS_PER_SIDE,
                "commission_per_side_usd": orb.COMMISSION_PER_SIDE,
                "point_value_usd": orb.POINT_VALUE,
            },
        },
        "rows": rows,
        "pass_counts": {
            key: sum(row["passes"][key] for row in rows)
            for key in ("full", "train", "later")
        },
        "limitations": [
            "The 2025 dates overlap prior 5m MNQ proxy research and are not an untouched final holdout.",
            "This exploratory ORB family omits the required confirmed HTF gate and is not a deployment candidate.",
            "Opposite-edge stops can be wide; 1m OHLC replay does not guarantee live fills.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run(args.source, args.output)
    print(json.dumps({
        "status": result["status"],
        "combinations": len(result["rows"]),
        "pass_counts": result["pass_counts"],
        "best_full_by_pf": max(
            result["rows"], key=lambda row: row["full"]["profit_factor"] or 0.0
        )["full"],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
