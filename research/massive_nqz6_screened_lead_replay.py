"""Replay the selected 1m Supertrend lead with its RTH boundary-parity guard."""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_front_month_1m_stress as stress
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nqz6_screened_lead_replay_2026-10-01_to_2026-12-11.json")
LENGTH = 14
FACTOR = 3.0
GATES = (10, 20, 60)
TARGET = 13.0
RISK_CAP = 100.0
COOLDOWN_MINUTES = 480


def compact(metric: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "sessions", "trades", "wins", "losses", "win_rate_pct",
        "win_rate_wilson95_interval_pct", "profit_factor", "net_usd",
        "expectancy_usd_per_trade", "trades_per_5_sessions",
        "max_trade_close_drawdown_usd", "average_win_usd", "average_loss_usd",
        "exit_reasons",
    )
    return {key: metric.get(key) for key in keys}


def run(source: Path = stress.DEFAULT_SOURCE,
        output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    raw, source_info = stress.load_contract(
        source, "NQZ6", date(2026, 10, 1), date(2026, 12, 11)
    )
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    signals, st_context = grid.build_signals(raw, ha20, standard60, LENGTH, FACTOR)
    _, session_days = rr.rth_calendar(raw)
    if len(session_days) < 2:
        raise ValueError("At least two NQZ6 RTH dates are required")
    split_index = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_day = session_days[split_index]

    # The Pine lead uses time_close > rthOpenTs so a 09:29 signal cannot fill
    # at 09:30 on an extended chart when an RTH-only chart could not evaluate it.
    def at_first_rth_open(signal_ts: int) -> bool:
        local = rr.et_datetime(signal_ts)
        rth_open = int(datetime.combine(local.date(), time(9, 30), rr.ET).timestamp())
        return signal_ts + 60 == rth_open

    boundary_signals = {
        ts: signal for ts, signal in signals.items() if at_first_rth_open(ts)
    }
    eligible_signals = {ts: signal for ts, signal in signals.items()
                        if ts not in boundary_signals}
    trades, order_info = stress.simulate_pine_orders(
        raw,
        eligible_signals,
        st_context,
        target_points=TARGET,
        max_initial_risk_points=RISK_CAP,
        cooldown_minutes=COOLDOWN_MINUTES,
        gates=GATES,
    )
    full = stress.metric(trades, None, None, session_days)
    train = stress.metric(trades, session_days[0], split_day, session_days)
    later = stress.metric(trades, split_day, None, session_days)
    weekly = stress.complete_week_counts(trades, session_days)
    below_three = sum(week["completed_trades"] < 3 for week in weekly)
    result = {
        "status": "post_selection_screened_lead_not_untouched_final_holdout",
        "candidate": {
            "pine_file": "pine/icarus_nq_1m_supertrend_screened_lead.pine",
            "length": LENGTH,
            "factor": FACTOR,
            "gate_minutes": list(GATES),
            "target_points": TARGET,
            "risk_cap_points": RISK_CAP,
            "cooldown_minutes": COOLDOWN_MINUTES,
            "rth_open_boundary": "skip signals whose close is exactly 09:30 ET",
        },
        "source": source_info,
        "split": {
            "sessions": len(session_days),
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
        },
        "signals": {
            "all_confirmed_1m_flips": len(signals),
            "signals_at_first_rth_open_boundary": len(boundary_signals),
            "signals_after_boundary_guard": len(eligible_signals),
        },
        "full": compact(full),
        "train": compact(train),
        "later_split": compact(later),
        "full_et_weeks": weekly,
        "full_et_weeks_below_three_trades": below_three,
        "order_diagnostics": order_info,
        "limitations": [
            "This profile was selected by a 3,456-row screen on the same NQZ6 dates; later results are not untouched.",
            "The NQH7 post-roll sample is only six complete sessions and remains too small for an accuracy claim.",
            "Python RTH boundary replay is not TradingView compilation or native broker-emulator parity.",
            "The 45-trade pace annualizes slightly above the 160–200 working trade target.",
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
        "signals": result["signals"],
        "full": result["full"],
        "train": result["train"],
        "later_split": result["later_split"],
        "full_et_weeks_below_three_trades": result["full_et_weeks_below_three_trades"],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
