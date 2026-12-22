"""Predeclared bracket/spacing sensitivity on the Massive NQZ6 1m stress tape.

This screens target/risk/cooldown variants while keeping the 1m Supertrend
and prior-completed 20m Heikin Ashi gate fixed. Ranking uses training metrics
only. Holdout metrics are reported for transfer analysis; the period overlaps
earlier 5m research and is not an untouched final test.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import nq_1m_supertrend_ride_research as rr
from massive_nq_front_month_1m_stress import (
    CONTRACT,
    DEFAULT_SOURCE,
    EARLY_CLOSES_ET,
    build_frozen_signals,
    complete_week_counts,
    load_contract,
    simulate_pine_orders,
    wilson_interval,
)


START_SESSION = date(2026, 10, 1)
END_SESSION = date(2026, 12, 11)
TARGETS = (13.0, 15.0, 20.0, 25.0, 30.0)
RISK_CAPS = (40.0, 60.0, 80.0, 100.0)
COOLDOWNS = (240, 360, 480)
OUTPUT = Path("research/massive_nq_1m_bracket_sensitivity_2026-10-01_to_2026-12-11.json")


def cutoff_signals(signals: dict[int, rr.Signal]) -> dict[int, rr.Signal]:
    out = {}
    for ts, signal in signals.items():
        local = rr.et_datetime(ts + 60)
        close_time = EARLY_CLOSES_ET.get(local.date(), rr.time(16, 0))
        deadline = int(rr.datetime.combine(local.date(), close_time, tzinfo=rr.ET).timestamp())
        if ts + 60 < deadline - 60:
            out[ts] = signal
    return out


def metric(trades: list[rr.Trade], start: date | None, end: date | None,
           session_days: list[date]) -> dict[str, Any]:
    result = rr.metrics(trades, start, end, session_days)
    lower, upper = wilson_interval(result["wins"], result["trades"])
    result["win_rate_wilson95_interval_pct"] = [lower, upper]
    return result


def passes(result: dict[str, Any], pf_floor: float) -> bool:
    return (
        result["win_rate_pct"] >= 92.0
        and result["trades_per_5_sessions"] >= 3.0
        and result["profit_factor"] is not None
        and result["profit_factor"] >= pf_floor
    )


def run(source: Path = DEFAULT_SOURCE) -> dict[str, Any]:
    raw, source_info = load_contract(source, CONTRACT, START_SESSION, END_SESSION)
    _, session_days = rr.rth_calendar(raw)
    split_index = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_day = session_days[split_index]
    signals, st_context, signal_info = build_frozen_signals(raw)
    signals = cutoff_signals(signals)
    rows = []
    current_profile_trades: list[rr.Trade] | None = None
    for target in TARGETS:
        for cap in RISK_CAPS:
            for cooldown in COOLDOWNS:
                trades, _ = simulate_pine_orders(
                    raw, signals, st_context,
                    target_points=target,
                    max_initial_risk_points=cap,
                    cooldown_minutes=cooldown,
                    gates=(20,),
                )
                if target == 20.0 and cap == 80.0 and cooldown == 360:
                    current_profile_trades = trades
                all_stats = metric(trades, None, None, session_days)
                train = metric(trades, session_days[0], split_day, session_days)
                holdout = metric(trades, split_day, None, session_days)
                rows.append({
                    "target_points": target,
                    "risk_cap_points": cap,
                    "cooldown_minutes": cooldown,
                    "all": all_stats,
                    "train": train,
                    "holdout": holdout,
                    "checks": {
                        "all_pf_2_1": passes(all_stats, 2.1),
                        "train_pf_2_1": passes(train, 2.1),
                        "holdout_pf_2_1": passes(holdout, 2.1),
                        "all_pf_9": passes(all_stats, 9.0),
                        "train_pf_9": passes(train, 9.0),
                        "holdout_pf_9": passes(holdout, 9.0),
                    },
                })
    eligible = [row for row in rows if row["train"]["trades"] >= 10]
    top_train = sorted(
        eligible,
        key=lambda row: (
            row["train"]["profit_factor"] or -1,
            row["train"]["win_rate_pct"],
            row["train"]["net_usd"],
        ),
        reverse=True,
    )[:10]
    return {
        "status": "predeclared_bracket_spacing_sensitivity_cross_source_stress_only",
        "source": source_info,
        "signal_setup": {
            "supertrend_length": 14,
            "supertrend_factor": 3.5,
            "htf_gate": "previous completed 20m Heikin Ashi Supertrend",
            "costs": {"commission_per_side_usd": 2.5, "slippage_ticks": 2, "point_value_usd": 20.0},
        },
        "signal_diagnostics": signal_info,
        "grid": {"targets": TARGETS, "risk_caps": RISK_CAPS, "cooldowns_minutes": COOLDOWNS},
        "combinations": len(rows),
        "rth_sessions": len(session_days),
        "split": {
            "train_sessions": split_index,
            "train_last_date_et": session_days[split_index - 1].isoformat(),
            "holdout_sessions": len(session_days) - split_index,
            "holdout_first_date_et": split_day.isoformat(),
            "holdout_last_date_et": session_days[-1].isoformat(),
        },
        "pass_counts": {
            key: sum(row["checks"][key] for row in rows)
            for key in (
                "all_pf_2_1", "train_pf_2_1", "holdout_pf_2_1",
                "all_pf_9", "train_pf_9", "holdout_pf_9",
            )
        },
        "top_train_pf_min_10_train": top_train,
        "current_profile_full_week_counts": complete_week_counts(
            current_profile_trades or [], session_days),
        "limitations": [
            "The same calendar window overlapped prior 5m research; this is cross-source stress evidence, not an untouched final holdout.",
            "Eligibility requires at least 10 training trades. Ranking uses training PF, win rate, then net P&L. Later trade counts and results are reported only for transfer analysis.",
            "This Python simulator does not compile Pine or reproduce TradingView's broker emulator.",
            "The 10% Pine margin assumption is illustrative and is not a broker buying-power model.",
        ],
    }


def main() -> None:
    result = run()
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "combinations": result["combinations"],
        "pass_counts": result["pass_counts"],
        "top_train": [
            {
                "target_points": row["target_points"],
                "risk_cap_points": row["risk_cap_points"],
                "cooldown_minutes": row["cooldown_minutes"],
                "train": row["train"],
                "holdout": row["holdout"],
            }
            for row in result["top_train_pf_min_10_train"][:3]
        ],
        "output": str(OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
