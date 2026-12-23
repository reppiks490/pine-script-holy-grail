"""Evaluate the predeclared 5m/15m ORB alternatives on NQZ6 1m bars.

This reuses the fixed ORB/HA replay in orb_ha_replay.py, but filters the
combined Massive export to NQZ6 before replay so the NQH7 roll cannot mix into
the time series. The NQZ6 window is development/stress data, not a holdout.
"""
from __future__ import annotations

import argparse
import csv
import json
import tempfile
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import massive_nq_front_month_1m_stress as stress
import orb_ha_replay as orb
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nqz6_orb_stress_2026-10-01_to_2026-12-11.json")
START = date(2026, 10, 1)
END = date(2026, 12, 11)


def metric_compact(metric: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "trades", "wins", "losses", "win_rate_pct", "profit_factor",
        "net_usd", "expectancy_usd", "max_close_to_close_drawdown_usd",
        "median_initial_stop_distance_pts", "max_initial_stop_distance_pts",
        "trades_per_5_rth_days", "exit_reasons",
    )
    return {key: metric.get(key) for key in keys}


def pass_numeric(metric: dict[str, Any]) -> bool:
    return (
        metric["win_rate_pct"] is not None
        and metric["win_rate_pct"] >= 92.0
        and metric["profit_factor"] is not None
        and metric["profit_factor"] >= 2.1
        and metric["trades_per_5_rth_days"] >= 3.0
    )


def full_week_trade_counts(trades: list[dict[str, Any]], days: list[str]) -> list[dict[str, Any]]:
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
        d = date.fromisoformat(trade["day"])
        iso = d.isocalendar()
        key = (iso.year, iso.week)
        counts[key] = counts.get(key, 0) + 1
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


def run(source: Path = stress.DEFAULT_SOURCE,
        output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    bars, source_info = stress.load_contract(source, "NQZ6", START, END)
    days = sorted(orb.rth_bars_by_date(bars))
    if len(days) < 2:
        raise ValueError("At least two NQZ6 RTH dates are required")
    split_index = max(1, min(len(days) - 1, int(len(days) * 0.70)))
    first_later_day = days[split_index]

    # The shared ORB runner accepts a standard OHLC CSV. Store the filtered
    # contract copy in a temporary directory beside the private source file.
    with tempfile.TemporaryDirectory(prefix="nqz6-orb-", dir=source.parent) as temp_dir:
        filtered = Path(temp_dir) / "nqz6_1m.csv"
        with filtered.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(("time", "open", "high", "low", "close"))
            writer.writerows((bar.ts, bar.o, bar.h, bar.l, bar.c) for bar in bars)
        replay = orb.run_one("massive_nqz6_stress", filtered)

    rows: list[dict[str, Any]] = []
    for range_name, stops in replay["market_replay"].items():
        for stop_mode, gates in stops.items():
            for gate, cell in gates.items():
                trades = cell["trades"]
                train = [trade for trade in trades if trade["day"] < first_later_day]
                later = [trade for trade in trades if trade["day"] >= first_later_day]
                full_weeks = full_week_trade_counts(trades, days)
                weeks_below_three = sum(
                    week["completed_trades"] < 3 for week in full_weeks
                )
                full_metric = orb.metrics(trades, len(days))
                train_metric = orb.metrics(train, sum(d < first_later_day for d in days))
                later_metric = orb.metrics(later, sum(d >= first_later_day for d in days))
                rows.append({
                    "range": range_name,
                    "stop_mode": stop_mode,
                    "gate": gate,
                    "full": metric_compact(full_metric),
                    "train": metric_compact(train_metric),
                    "later_split": metric_compact(later_metric),
                    "full_et_weeks": full_weeks,
                    "full_et_weeks_below_three_trades": weeks_below_three,
                    "passes": {
                        "full": pass_numeric(full_metric) and weeks_below_three == 0,
                        "train": pass_numeric(train_metric),
                        "later_split": pass_numeric(later_metric),
                    },
                })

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
        "status": "nqz6_orb_screen_not_untouched_final_holdout",
        "source": source_info,
        "mechanism": {
            "range_minutes": [5, 15],
            "stop_modes": ["other_side", "middle", "cap_20", "cap_40", "cap_80"],
            "gates": list(orb.GATE_MODES),
            "target_points": orb.TP_POINTS,
            "last_signal_minute_et": orb.LAST_SIGNAL_MINUTE,
            "costs": {
                "slippage_ticks_per_market_side": orb.SLIPPAGE_TICKS_PER_SIDE,
                "commission_per_side_usd": orb.COMMISSION_PER_SIDE,
                "point_value_usd": orb.POINT_VALUE,
            },
        },
        "split": {
            "sessions": len(days),
            "train_sessions": split_index,
            "first_later_session_et": first_later_day,
        },
        "grid_combinations": len(rows),
        "pass_counts": {
            "full": sum(row["passes"]["full"] for row in rows),
            "train": sum(row["passes"]["train"] for row in rows),
            "later_split": sum(row["passes"]["later_split"] for row in rows),
        },
        "top_training_ranked": ranked[:10],
        "all_rows": rows,
        "limitations": [
            "The NQZ6 period overlaps earlier NQ 5m research and is not an untouched holdout.",
            "The ORB runner exits at the last observed RTH bar; it does not verify delayed-close behavior across every data gap.",
            "The target is 13 points and opposite-edge stops can exceed 200 points; high hit rate does not imply adequate PF or risk quality.",
            "Python OHLC replay does not establish TradingView compile, emulator, queue, or live-fill parity.",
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
        "combinations": result["grid_combinations"],
        "pass_counts": result["pass_counts"],
        "top_training_ranked": result["top_training_ranked"][:5],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
