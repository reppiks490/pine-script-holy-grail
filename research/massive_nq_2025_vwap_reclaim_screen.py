"""Screen causal RTH VWAP-reclaim entries on the 2025 NQ front-month chain."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import massive_nq_2025_lead_transfer as year
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nq_2025_vwap_reclaim_screen.json")
EXCURSIONS_POINTS = (10.0, 20.0, 30.0)
GATES = ((), (20,), (10, 20, 60))
RISK_CAPS = (20.0, 40.0, 60.0, 100.0)
TARGET_POINTS = 13.0
COOLDOWN_MINUTES = 480
STOP_REFERENCE_DISTANCE = 10_000.0


def rth_vwap_by_timestamp(
    bars: list[rr.Bar], volumes: dict[int, float]
) -> dict[int, float | None]:
    """Compute standard OHLC typical-price VWAP, resetting at each ET date."""
    output: dict[int, float | None] = {}
    running_day: date | None = None
    cumulative_pv = cumulative_volume = 0.0
    for bar in sorted(bars, key=lambda item: item.ts):
        day = rr.et_datetime(bar.ts).date()
        if day != running_day:
            running_day = day
            cumulative_pv = cumulative_volume = 0.0
        volume = max(volumes.get(bar.ts, 0.0), 0.0)
        typical = (bar.h + bar.l + bar.c) / 3.0
        cumulative_pv += typical * volume
        cumulative_volume += volume
        output[bar.ts] = cumulative_pv / cumulative_volume if cumulative_volume else None
    return output


def load_volumes(path: Path, ticker: str) -> dict[int, float]:
    volumes: dict[int, float] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row.get("ticker") != ticker:
                continue
            volumes[int(row["time"])] = float(row.get("volume") or 0.0)
    return volumes


def compact(metrics: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "losses", "win_rate_pct",
        "win_rate_wilson95_interval_pct", "profit_factor", "net_usd",
        "expectancy_usd_per_trade", "trades_per_5_sessions",
        "max_trade_close_drawdown_usd",
    )
    return {key: metrics.get(key) for key in keys}


def prepare_contract(ticker: str, filename: str, start: date, end: date):
    path = year.DATA_DIR / filename
    raw, provenance = stress.load_contract(path, ticker, date(2025, 1, 1), date(2025, 12, 31))
    volumes = load_volumes(path, ticker)
    ha10 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 10))
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    d10, _ = rr.supertrend(ha10, 14, 3.0)
    d20, _ = rr.supertrend(ha20, 14, 3.0)
    d60, _ = rr.supertrend(standard60, 14, 3.0)
    contexts = (
        grid.map_context(raw, ha10, d10, 10),
        grid.map_context(raw, ha20, d20, 20),
        grid.map_context(raw, standard60, d60, 60),
    )
    rth_by_day: dict[date, list[rr.Bar]] = defaultdict(list)
    for bar in raw:
        day = rr.et_datetime(bar.ts).date()
        if start <= day <= end and rr.is_rth(bar.ts):
            rth_by_day[day].append(bar)
    for bars in rth_by_day.values():
        bars.sort(key=lambda bar: bar.ts)
    rth_bars = [bar for day in sorted(rth_by_day) for bar in rth_by_day[day]]
    vwap = rth_vwap_by_timestamp(rth_bars, volumes)
    return {
        "ticker": ticker,
        "raw": raw,
        "rth_by_day": rth_by_day,
        "vwap": vwap,
        "contexts": contexts,
        "provenance": provenance,
        "active_start": start,
        "active_end": end,
        "days": sorted(rth_by_day),
    }


def build_signals(contract: dict[str, Any], excursion: float) -> tuple[
    dict[int, rr.Signal], dict[int, tuple[int | None, float | None]]
]:
    c10, c20, c60 = contract["contexts"]
    index = {bar.ts: i for i, bar in enumerate(contract["raw"])}
    signals: dict[int, rr.Signal] = {}
    for bars in contract["rth_by_day"].values():
        valued = [bar for bar in bars if contract["vwap"].get(bar.ts) is not None]
        deviations = [bar.c - contract["vwap"][bar.ts] for bar in valued]
        for i in range(20, len(valued)):
            previous, current = deviations[i - 1], deviations[i]
            history = deviations[i - 20:i]
            side = (
                1 if previous < 0 and current >= 0 and min(history) <= -excursion
                else -1 if previous > 0 and current <= 0 and max(history) >= excursion
                else 0
            )
            if side == 0:
                continue
            bar = valued[i]
            bar_index = index[bar.ts]
            htf = ((10, c10[bar_index]), (20, c20[bar_index]), (60, c60[bar_index]))
            stop_reference = bar.c - side * STOP_REFERENCE_DISTANCE
            signals[bar.ts] = rr.Signal(bar.ts, side, stop_reference, htf)
    signals, _ = year.lead.filter_boundary(signals)
    context = {bar.ts: (None, None) for bar in contract["raw"]}
    return signals, context


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    contracts = [
        prepare_contract(ticker, filename, start, end)
        for ticker, filename, start, end in year.ACTIVE_CONTRACTS
    ]
    days = sorted({day for contract in contracts for day in contract["days"]})
    split_index = max(1, min(len(days) - 1, int(len(days) * 0.70)))
    split_day = days[split_index]
    rows = []
    for excursion in EXCURSIONS_POINTS:
        prepared = [
            (contract, *build_signals(contract, excursion))
            for contract in contracts
        ]
        for gates in GATES:
            for risk in RISK_CAPS:
                trades: list[rr.Trade] = []
                for contract, signals, context in prepared:
                    window_trades, _ = stress.simulate_pine_orders(
                        contract["raw"], signals, context,
                        target_points=TARGET_POINTS,
                        max_initial_risk_points=risk,
                        cooldown_minutes=COOLDOWN_MINUTES,
                        gates=gates,
                    )
                    trades.extend(window_trades)
                trades.sort(key=lambda trade: trade.entry_ts)
                full = stress.metric(trades, None, None, days)
                train = stress.metric(trades, days[0], split_day, days)
                later = stress.metric(trades, split_day, None, days)
                full_weeks = stress.complete_week_counts(trades, days)
                train_trades = [
                    trade for trade in trades if rr.et_datetime(trade.entry_ts).date() < split_day
                ]
                later_trades = [
                    trade for trade in trades if rr.et_datetime(trade.entry_ts).date() >= split_day
                ]
                train_days = [day for day in days if day < split_day]
                later_days = [day for day in days if day >= split_day]
                train_weeks = stress.complete_week_counts(train_trades, train_days)
                later_weeks = stress.complete_week_counts(later_trades, later_days)
                below_full = sum(week["completed_trades"] < 3 for week in full_weeks)
                below_train = sum(week["completed_trades"] < 3 for week in train_weeks)
                below_later = sum(week["completed_trades"] < 3 for week in later_weeks)
                rows.append({
                    "minimum_vwap_excursion_points": excursion,
                    "gate_minutes": list(gates),
                    "risk_cap_points": risk,
                    "target_points": TARGET_POINTS,
                    "full": compact(full),
                    "train": compact(train),
                    "later": compact(later),
                    "weeks_below_three": {
                        "full": below_full,
                        "train": below_train,
                        "later": below_later,
                    },
                    "passes": {
                        "full": year.passes_goal(full, below_full),
                        "train": year.passes_goal(train, below_train),
                        "later": year.passes_goal(later, below_later),
                    },
                })
    result = {
        "status": "2025_vwap_reclaim_exploratory_screen_not_untouched_final_holdout",
        "mechanism": {
            "signal": "after a 10/20/30-point excursion from current RTH VWAP, enter on confirmed 1m cross back through VWAP",
            "vwap": "typical-price volume-weighted; reset each RTH ET session",
            "gates_minutes": [list(gates) for gates in GATES],
            "target_points": TARGET_POINTS,
            "risk_caps_points": list(RISK_CAPS),
            "cooldown_minutes": COOLDOWN_MINUTES,
        },
        "split": {
            "sessions": len(days),
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "sources": {contract["ticker"]: contract["provenance"] for contract in contracts},
        "grid_combinations": len(rows),
        "pass_counts": {
            key: sum(row["passes"][key] for row in rows)
            for key in ("full", "train", "later")
        },
        "top_full_ranked": sorted(
            rows,
            key=lambda row: (
                row["full"]["profit_factor"] or 0.0,
                row["full"]["win_rate_pct"] or 0.0,
                row["full"]["net_usd"] or 0.0,
            ),
            reverse=True,
        )[:10],
        "rows": rows,
        "limitations": [
            "This 36-case screen uses a post-selection 2025 transfer period and overlaps prior 5m MNQ proxy research.",
            "The VWAP reclaim is an exploratory 1m rule; no Pine implementation or TradingView parity was established.",
            "Fixed-risk replay omits order-book depth, queue priority, and live fill uncertainty.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run(args.output)
    print(json.dumps({
        "status": result["status"],
        "grid_combinations": result["grid_combinations"],
        "pass_counts": result["pass_counts"],
        "top_full_profiles": [
            {
                "excursion_points": row["minimum_vwap_excursion_points"],
                "gate_minutes": row["gate_minutes"],
                "risk_cap_points": row["risk_cap_points"],
                "full": row["full"],
                "later": row["later"],
            }
            for row in result["top_full_ranked"][:5]
        ],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
