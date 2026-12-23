"""Screen a simple prior-close-to-open gap fade on the 2025 NQ RTH chain."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import massive_nq_2025_lead_transfer as year
import nq_1m_supertrend_ride_research as rr
import massive_nq_front_month_1m_stress as stress


DEFAULT_SOURCE = Path("/workspace/nq_validation_data/nq_2025_front_month_rth_1m.csv")
DEFAULT_OUTPUT = Path("research/massive_nq_2025_gap_fade_screen.json")
GAP_THRESHOLDS = (5.0, 10.0, 20.0, 30.0, 50.0)
RISK_CAPS = (10.0, 15.0, 20.0, 30.0, 40.0, 60.0, 80.0, 100.0)
TARGET_POINTS = 13.0
ROLL_MORNINGS = {
    date(2025, 3, 21), date(2025, 6, 20),
    date(2025, 9, 19), date(2025, 12, 19),
}


def compact(metrics: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "losses", "win_rate_pct",
        "win_rate_wilson95_interval_pct", "profit_factor", "net_usd",
        "expectancy_usd_per_trade", "trades_per_5_sessions",
        "max_trade_close_drawdown_usd",
    )
    return {key: metrics.get(key) for key in keys}


def run(source: Path = DEFAULT_SOURCE, output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    raw, load_info = rr.load_bars(source)
    day_bars: dict[date, list[rr.Bar]] = defaultdict(list)
    for bar in raw:
        if rr.is_rth(bar.ts):
            day_bars[rr.et_datetime(bar.ts).date()].append(bar)
    session_days = sorted(day_bars)
    if len(session_days) < 2:
        raise ValueError("At least two RTH sessions are required")
    for bars in day_bars.values():
        bars.sort(key=lambda bar: bar.ts)
    split_index = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_day = session_days[split_index]

    gap_rows = []
    previous_close: float | None = None
    for day in session_days:
        opening = day_bars[day][0]
        if previous_close is not None and day not in ROLL_MORNINGS:
            gap = opening.o - previous_close
            gap_rows.append((day, opening, gap))
        previous_close = day_bars[day][-1].c

    results: list[dict[str, Any]] = []
    for minimum_gap in GAP_THRESHOLDS:
        signals: dict[int, rr.Signal] = {}
        eligible_days = set()
        for day, opening, gap in gap_rows:
            if abs(gap) < minimum_gap:
                continue
            direction = -1 if gap > 0 else 1
            # Pin the stop exactly to the fixed risk cap; the gap signal itself
            # does not use the Supertrend line or an HTF gate.
            line = -1e9 if direction > 0 else 1e9
            signals[opening.ts] = rr.Signal(opening.ts, direction, line, ())
            eligible_days.add(day)
        for risk in RISK_CAPS:
            trades = rr.simulate(
                raw, signals, {}, TARGET_POINTS, risk, (),
                slippage_ticks=2,
                point_value=20.0,
                commission_per_side=2.5,
                cooldown_minutes=480,
            )
            full = stress.metric(trades, None, None, session_days)
            train = stress.metric(trades, session_days[0], split_day, session_days)
            later = stress.metric(trades, split_day, None, session_days)
            weeks = stress.complete_week_counts(trades, session_days)
            below = sum(week["completed_trades"] < 3 for week in weeks)
            train_trades = [
                trade for trade in trades if rr.et_datetime(trade.entry_ts).date() < split_day
            ]
            later_trades = [
                trade for trade in trades if rr.et_datetime(trade.entry_ts).date() >= split_day
            ]
            train_days = [day for day in session_days if day < split_day]
            later_days = [day for day in session_days if day >= split_day]
            train_below = sum(
                week["completed_trades"] < 3
                for week in stress.complete_week_counts(train_trades, train_days)
            )
            later_below = sum(
                week["completed_trades"] < 3
                for week in stress.complete_week_counts(later_trades, later_days)
            )
            results.append({
                "minimum_absolute_gap_points": minimum_gap,
                "risk_cap_points": risk,
                "eligible_gap_days": len(eligible_days),
                "full": compact(full),
                "train": compact(train),
                "later": compact(later),
                "full_et_weeks": weeks,
                "weeks_below_three": {
                    "full": below,
                    "train": train_below,
                    "later": later_below,
                },
                "passes": {
                    "full": year.passes_goal(full, below),
                    "train": year.passes_goal(train, train_below),
                    "later": year.passes_goal(later, later_below),
                },
            })
    best = sorted(
        results,
        key=lambda row: (
            row["full"]["profit_factor"] or 0.0,
            row["full"]["win_rate_pct"] or 0.0,
            row["full"]["net_usd"] or 0.0,
        ),
        reverse=True,
    )[:5]
    source_info = {
        key: value for key, value in load_info.items()
        if key not in {"archive_member", "source_member", "source"}
    }
    source_info.update({
        "provider": "Massive futures aggregates, standardized active-front-month RTH chain",
        "source_file": str(source.resolve()),
        "source_file_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "roll_mornings_skipped": [day.isoformat() for day in sorted(ROLL_MORNINGS)],
    })
    result = {
        "status": "2025_gap_fade_exploratory_screen_not_untouched",
        "source": source_info,
        "mechanism": {
            "signal": "fade previous RTH close to current RTH 09:30 open gap; enter at next 1m open",
            "target_points": TARGET_POINTS,
            "minimum_gap_thresholds_points": list(GAP_THRESHOLDS),
            "risk_caps_points": list(RISK_CAPS),
            "htf_gate": "none",
            "commission_per_contract_side_usd": 2.5,
            "adverse_slippage_ticks_per_market_side": 2,
            "point_value_usd_per_nq_point": 20.0,
        },
        "split": {
            "sessions": len(session_days),
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "pass_counts": {
            key: sum(row["passes"][key] for row in results)
            for key in ("full", "train", "later")
        },
        "top_full_ranked": best,
        "rows": results,
        "limitations": [
            "This is a 40-case exploratory screen, not a preregistered candidate or untouched test.",
            "The gap rule has no required confirmed HTF direction gate and is not a deployment candidate.",
            "2025 overlaps prior 5m MNQ proxy research and uses active-front-month contract chaining.",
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
        "top_full_profiles": [
            {"gap_points": row["minimum_absolute_gap_points"],
             "risk_cap_points": row["risk_cap_points"],
             "full": row["full"], "later": row["later"]}
            for row in result["top_full_ranked"]
        ],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
