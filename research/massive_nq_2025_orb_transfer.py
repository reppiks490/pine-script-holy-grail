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
ALIGNED_BREAK_CUTOFFS_MINUTES = (12 * 60, 13 * 60, 14 * 60, 15 * 60)
ALIGNED_BREAK_STOPS = ("other_side", "cap_100", "cap_80", "cap_60", "cap_40", "cap_20")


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


def first_gate_aligned_breakout_signals(raw, range_minutes: int, last_signal_minute: int):
    """Continue after rejected breaks; take the first confirmed HTF-aligned break."""
    maps = orb.gate_maps(raw)
    days = orb.rth_bars_by_date(raw)
    range_end = orb.OR_START + range_minutes
    required = (10, 20)
    signals = []
    diagnostics = {"rth_days": len(days), "valid_or_days": 0,
                   "missing_or_days": [], "breaks_seen": 0,
                   "gate_rejections": 0, "missing_htf_gate": 0}
    for day, bars in sorted(days.items()):
        opening = sorted(
            [bar for bar in bars if orb.OR_START <= orb.minute(bar.ts) < range_end],
            key=lambda bar: bar.ts,
        )
        if len(opening) != range_minutes or [orb.minute(bar.ts) for bar in opening] != list(
            range(orb.OR_START, range_end)
        ):
            diagnostics["missing_or_days"].append(day)
            continue
        diagnostics["valid_or_days"] += 1
        opening_high = max(bar.h for bar in opening)
        opening_low = min(bar.l for bar in opening)
        for bar in bars:
            minute = orb.minute(bar.ts)
            if minute < range_end or minute >= last_signal_minute:
                continue
            direction = 1 if bar.c > opening_high else -1 if bar.c < opening_low else 0
            if direction == 0:
                continue
            diagnostics["breaks_seen"] += 1
            states = {
                timeframe: orb.latest(ends, directions, bar.ts)
                for timeframe, (ends, directions) in maps.items()
            }
            if any(states[timeframe] is None for timeframe in required):
                diagnostics["missing_htf_gate"] += 1
                continue
            if any(states[timeframe] != direction for timeframe in required):
                diagnostics["gate_rejections"] += 1
                continue
            entry_bar = next((candidate for candidate in bars if candidate.ts == bar.ts + 60), None)
            if entry_bar is None:
                break
            signals.append({
                "day": day,
                "signal_ts": bar.ts,
                "direction": direction,
                "or_high": opening_high,
                "or_low": opening_low,
                "range_width": opening_high - opening_low,
                "signal_close": bar.c,
                "entry_bar_ts": entry_bar.ts,
                "ha10_st": states[10],
                "ha20_st": states[20],
            })
            break
    return signals, diagnostics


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
        for gate in orb.GATE_MODES:
            signals, diagnostics = orb.breakout_signals(raw, gate, range_minutes)
            for stop_mode in STOP_MODES:
                trades = orb.simulate(raw, signals, stop_mode)
                train = [trade for trade in trades if trade["day"] < split_day]
                later = [trade for trade in trades if trade["day"] >= split_day]
                train_days = [day for day in days if day < split_day]
                later_days = [day for day in days if day >= split_day]
                full_metrics = orb.metrics(trades, len(days))
                train_metrics = orb.metrics(train, len(train_days))
                later_metrics = orb.metrics(later, len(later_days))
                weeks = orb_stress.full_week_trade_counts(trades, days)
                train_weeks = orb_stress.full_week_trade_counts(train, train_days)
                later_weeks = orb_stress.full_week_trade_counts(later, later_days)
                weeks_below = sum(week["completed_trades"] < 3 for week in weeks)
                train_below = sum(week["completed_trades"] < 3 for week in train_weeks)
                later_below = sum(week["completed_trades"] < 3 for week in later_weeks)
                rows.append({
                    "range_minutes": range_minutes,
                    "stop_mode": stop_mode,
                    "htf_gate": gate,
                    "diagnostics": diagnostics,
                    "full": compact(full_metrics),
                    "train": compact(train_metrics),
                    "later": compact(later_metrics),
                    "full_et_weeks": weeks,
                    "weeks_below_three": {
                        "full": weeks_below,
                        "train": train_below,
                        "later": later_below,
                    },
                    "passes": {
                        "full": pass_goal(full_metrics, weeks_below),
                        "train": pass_goal(train_metrics, train_below),
                        "later": pass_goal(later_metrics, later_below),
                    },
                })
    aligned_break_rows = []
    for cutoff in ALIGNED_BREAK_CUTOFFS_MINUTES:
        signals, diagnostics = first_gate_aligned_breakout_signals(raw, 15, cutoff)
        for stop_mode in ALIGNED_BREAK_STOPS:
            trades = orb.simulate(raw, signals, stop_mode)
            train = [trade for trade in trades if trade["day"] < split_day]
            later = [trade for trade in trades if trade["day"] >= split_day]
            train_days = [day for day in days if day < split_day]
            later_days = [day for day in days if day >= split_day]
            full_metrics = orb.metrics(trades, len(days))
            train_metrics = orb.metrics(train, len(train_days))
            later_metrics = orb.metrics(later, len(later_days))
            weeks = orb_stress.full_week_trade_counts(trades, days)
            train_weeks = orb_stress.full_week_trade_counts(train, train_days)
            later_weeks = orb_stress.full_week_trade_counts(later, later_days)
            weeks_below = sum(week["completed_trades"] < 3 for week in weeks)
            train_below = sum(week["completed_trades"] < 3 for week in train_weeks)
            later_below = sum(week["completed_trades"] < 3 for week in later_weeks)
            aligned_break_rows.append({
                "range_minutes": 15,
                "last_signal_minute_et": cutoff,
                "stop_mode": stop_mode,
                "htf_gate": "ha_st10_and_20",
                "gate_policy": "continue after rejected breaks; take first aligned break",
                "diagnostics": diagnostics,
                "full": compact(full_metrics),
                "train": compact(train_metrics),
                "later": compact(later_metrics),
                "weeks_below_three": {
                    "full": weeks_below,
                    "train": train_below,
                    "later": later_below,
                },
                "passes": {
                    "full": pass_goal(full_metrics, weeks_below),
                    "train": pass_goal(train_metrics, train_below),
                    "later": pass_goal(later_metrics, later_below),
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
            "htf_gates": list(orb.GATE_MODES),
            "target_points": orb.TP_POINTS,
            "costs": {
                "slippage_ticks_per_market_side": orb.SLIPPAGE_TICKS_PER_SIDE,
                "commission_per_side_usd": orb.COMMISSION_PER_SIDE,
                "point_value_usd": orb.POINT_VALUE,
            },
        },
        "rows": rows,
        "first_gate_aligned_break_policy": {
            "combinations": len(aligned_break_rows),
            "last_signal_minutes_et": list(ALIGNED_BREAK_CUTOFFS_MINUTES),
            "stop_modes": list(ALIGNED_BREAK_STOPS),
            "htf_gate": "ha_st10_and_20",
            "policy": "skip rejected breaks and keep scanning for the first gate-aligned break",
            "pass_counts": {
                key: sum(row["passes"][key] for row in aligned_break_rows)
                for key in ("full", "train", "later")
            },
            "top_full_ranked": sorted(
                aligned_break_rows,
                key=lambda row: row["full"]["profit_factor"] or 0.0,
                reverse=True,
            )[:10],
            "rows": aligned_break_rows,
        },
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
        "best_full_by_pf": {
            "settings": {
                "range_minutes": (best := max(
                    result["rows"], key=lambda row: row["full"]["profit_factor"] or 0.0
                ))["range_minutes"],
                "stop_mode": best["stop_mode"],
                "htf_gate": best["htf_gate"],
            },
            "metrics": best["full"],
        },
        "first_gate_aligned_policy": {
            "combinations": result["first_gate_aligned_break_policy"]["combinations"],
            "pass_counts": result["first_gate_aligned_break_policy"]["pass_counts"],
            "top_full_by_pf": [
                {
                    "cutoff": row["last_signal_minute_et"],
                    "stop_mode": row["stop_mode"],
                    "full": row["full"],
                    "weeks_below_three": row["weeks_below_three"]["full"],
                    "later": row["later"],
                }
                for row in result["first_gate_aligned_break_policy"]["top_full_ranked"][:3]
            ],
        },
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
