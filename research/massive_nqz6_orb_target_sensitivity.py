"""Screen target sizes for a fixed 15m ORB family on NQZ6 1m data."""
from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import massive_nq_front_month_1m_stress as stress
import orb_ha_replay as orb
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nqz6_orb_target_sensitivity_2026-10-01_to_2026-12-11.json")
TARGETS = (13.0, 15.0, 20.0, 25.0, 30.0, 40.0, 50.0)
STOP_MODES = ("other_side", "middle", "cap_40", "cap_80")
MIN_WIN_RATE = 92.0
MIN_PF = 2.1
MIN_TRADES_PER_FIVE_DAYS = 3.0


def full_weeks(trades: list[dict[str, Any]], days: list[str]) -> list[dict[str, Any]]:
    if not days:
        return []
    first = date.fromisoformat(days[0])
    last = date.fromisoformat(days[-1])
    first_monday = first - timedelta(days=first.weekday())
    if first.weekday() != 0:
        first_monday += timedelta(days=7)
    last_monday = last - timedelta(days=last.weekday())
    if last.weekday() < 4:
        last_monday -= timedelta(days=7)
    counts: dict[tuple[int, int], int] = {}
    for trade in trades:
        iso = date.fromisoformat(trade["day"]).isocalendar()
        counts[(iso.year, iso.week)] = counts.get((iso.year, iso.week), 0) + 1
    output = []
    monday = first_monday
    while monday <= last_monday:
        iso = monday.isocalendar()
        output.append({
            "iso_week": f"{iso.year}-W{iso.week:02d}",
            "monday_et": monday.isoformat(),
            "completed_trades": counts.get((iso.year, iso.week), 0),
        })
        monday += timedelta(days=7)
    return output


def compact(metric: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "trades", "wins", "losses", "win_rate_pct", "profit_factor",
        "net_usd", "expectancy_usd", "max_close_to_close_drawdown_usd",
        "median_initial_stop_distance_pts", "max_initial_stop_distance_pts",
        "target_to_median_initial_risk", "trades_per_5_rth_days",
    )
    return {key: metric.get(key) for key in keys}


def passes(metric: dict[str, Any], weeks_below_three: int | None = None) -> bool:
    return (
        metric["win_rate_pct"] is not None
        and metric["win_rate_pct"] >= MIN_WIN_RATE
        and metric["profit_factor"] is not None
        and metric["profit_factor"] >= MIN_PF
        and metric["trades_per_5_rth_days"] >= MIN_TRADES_PER_FIVE_DAYS
        and (weeks_below_three is None or weeks_below_three == 0)
    )


def run(source: Path = stress.DEFAULT_SOURCE,
        output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    raw, source_info = stress.load_contract(
        source, "NQZ6", date(2026, 10, 1), date(2026, 12, 11)
    )
    days = sorted(orb.rth_bars_by_date(raw))
    if len(days) < 2:
        raise ValueError("At least two NQZ6 RTH dates are required")
    split_index = max(1, min(len(days) - 1, int(len(days) * 0.70)))
    first_later_day = days[split_index]
    rows: list[dict[str, Any]] = []
    for gate in orb.GATE_MODES:
        signal_rows, diagnostics = orb.breakout_signals(raw, gate, 15)
        for stop_mode in STOP_MODES:
            for target in TARGETS:
                old_target = orb.TP_POINTS
                try:
                    orb.TP_POINTS = target
                    trades = orb.simulate(raw, signal_rows, stop_mode)
                    train = [trade for trade in trades if trade["day"] < first_later_day]
                    later = [trade for trade in trades if trade["day"] >= first_later_day]
                    full_metric = orb.metrics(trades, len(days))
                    train_metric = orb.metrics(
                        train, sum(day < first_later_day for day in days)
                    )
                    later_metric = orb.metrics(
                        later, sum(day >= first_later_day for day in days)
                    )
                    weekly = full_weeks(trades, days)
                    weeks_below_three = sum(
                        week["completed_trades"] < 3 for week in weekly
                    )
                    rows.append({
                        "range_minutes": 15,
                        "stop_mode": stop_mode,
                        "gate": gate,
                        "target_points": target,
                        "diagnostics": diagnostics,
                        "full": compact(full_metric),
                        "train": compact(train_metric),
                        "later_split": compact(later_metric),
                        "full_et_weeks": weekly,
                        "full_et_weeks_below_three_trades": weeks_below_three,
                        "passes": {
                            "full": passes(full_metric, weeks_below_three),
                            "train": passes(train_metric),
                            "later_split": passes(later_metric),
                        },
                    })
                finally:
                    orb.TP_POINTS = old_target

    ranked = sorted(
        [row for row in rows if row["train"]["trades"] >= 10],
        key=lambda row: (
            row["train"]["profit_factor"] or 0,
            row["train"]["win_rate_pct"] or 0,
            row["train"]["net_usd"] or 0,
        ),
        reverse=True,
    )
    result = {
        "status": "nqz6_orb_target_screen_not_untouched_final_holdout",
        "source": source_info,
        "range_minutes": 15,
        "stop_modes": list(STOP_MODES),
        "gate_modes": list(orb.GATE_MODES),
        "target_points": list(TARGETS),
        "combinations": len(rows),
        "split": {
            "sessions": len(days),
            "train_sessions": split_index,
            "first_later_session_et": first_later_day,
        },
        "ranking": "training PF, then training win rate, then training net; later split is not used",
        "pass_counts": {
            "full": sum(row["passes"]["full"] for row in rows),
            "train": sum(row["passes"]["train"] for row in rows),
            "later_split": sum(row["passes"]["later_split"] for row in rows),
        },
        "top_training_ranked": ranked[:20],
        "all_rows": rows,
        "limitations": [
            "NQZ6 dates overlap earlier 5m research and are not an untouched final holdout.",
            "The ORB simulator exits on the last observed RTH bar and does not model every delayed close across data gaps.",
            "The 13-50 point target sweep is screening; the HTF and stop variations were already examined in prior ORB work.",
            "Python OHLC replay is not TradingView compilation, broker-emulator parity, or live-fill evidence.",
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
        "combinations": result["combinations"],
        "pass_counts": result["pass_counts"],
        "top_training_ranked": result["top_training_ranked"][:5],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
