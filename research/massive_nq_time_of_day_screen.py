"""Fixed time-of-day ablation of the screened NQ 1m lead.

All windows use the entry bar's ET open, one minute after the signal bar.
The original signal and bracket are replayed from each contract's bars after
filtering signals, so skipped entries change later cooldown eligibility.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_2025_lead_transfer as lead2025
import massive_nq_front_month_1m_stress as stress
import massive_nq_lead_quarter_transfer as lead2026
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nq_time_of_day_screen.json")
ENTRY_BAR_SECONDS = 60
RTH_START_MINUTE = 9 * 60 + 30
RTH_END_MINUTE = 16 * 60
MIN_OBSERVED_RTH_SESSIONS_PER_FULL_WEEK = 3
PROFILE = lead2025.PROFILE

TIME_WINDOWS = (
    tuple(
        (
            f"bin_{start // 60:02d}{start % 60:02d}_{(start + 30) // 60:02d}{(start + 30) % 60:02d}",
            start,
            start + 30,
        )
        for start in range(RTH_START_MINUTE, RTH_END_MINUTE, 30)
    )
    + (
        ("full_rth", RTH_START_MINUTE, RTH_END_MINUTE),
        ("open_to_11", RTH_START_MINUTE, 11 * 60),
        ("open_to_noon", RTH_START_MINUTE, 12 * 60),
        ("open_to_13", RTH_START_MINUTE, 13 * 60),
        ("open_to_14", RTH_START_MINUTE, 14 * 60),
        ("post_open_to_close", 10 * 60, RTH_END_MINUTE),
        ("10_to_14", 10 * 60, 14 * 60),
        ("midday_12_to_14", 12 * 60, 14 * 60),
        ("afternoon_14_to_close", 14 * 60, RTH_END_MINUTE),
    )
)


def filter_by_entry_window(
    signals: dict[int, rr.Signal], start_minute: int, end_minute: int
) -> dict[int, rr.Signal]:
    """Keep signals whose next 1m bar opens in [start_minute, end_minute) ET."""
    if not 0 <= start_minute < end_minute <= 24 * 60:
        raise ValueError("time window must satisfy 0 <= start < end <= 1440")
    filtered: dict[int, rr.Signal] = {}
    for signal_ts, signal in signals.items():
        entry_dt = rr.et_datetime(signal_ts + ENTRY_BAR_SECONDS)
        entry_minute = entry_dt.hour * 60 + entry_dt.minute
        if start_minute <= entry_minute < end_minute:
            filtered[signal_ts] = signal
    return filtered


def passes_goal(metric: dict[str, Any], weeks_below_three: int) -> bool:
    return (
        metric.get("win_rate_pct") is not None
        and metric["win_rate_pct"] >= 92.0
        and metric.get("profit_factor") is not None
        and metric["profit_factor"] >= 2.1
        and (metric.get("trades_per_5_sessions") or 0.0) >= 3.0
        and weeks_below_three == 0
    )


def complete_rth_weeks(weeks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop partial coverage weeks while keeping holiday-shortened weeks."""
    return [
        week for week in weeks
        if week["observed_rth_sessions"] >= MIN_OBSERVED_RTH_SESSIONS_PER_FULL_WEEK
    ]


def count_joint_passes_by_period(
    windows: list[dict[str, Any]], period_labels: tuple[str, ...]
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for label in period_labels:
        count = 0
        for row in windows:
            for period in row["cross_contract_2026"]["periods"]:
                metric = period["full"]
                if (
                    period["label"] == label
                    and period["full_et_weeks_below_three_trades"] == 0
                    and metric["win_rate_pct"] is not None
                    and metric["win_rate_pct"] >= 92.0
                    and metric["profit_factor"] is not None
                    and metric["profit_factor"] >= 2.1
                    and metric["trades_per_5_sessions"] >= 3.0
                ):
                    count += 1
        counts[label] = count
    return counts


def select_rth_days(
    raw_days: list[date],
    active_start: date,
    active_end: date,
    filter_local_dates: bool,
) -> list[date]:
    """Clip year-long chains; retain the loader's dates for pre-filtered contracts."""
    if not filter_local_dates:
        return list(raw_days)
    return [day for day in raw_days if active_start <= day <= active_end]


def prepare_contract(
    label: str,
    ticker: str,
    source: Path,
    active_start: date,
    active_end: date,
    load_start: date,
    load_end: date,
    filter_local_dates: bool = True,
) -> dict[str, Any]:
    raw, provenance = stress.load_contract(source, ticker, load_start, load_end)
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    signals, context = grid.build_signals(
        raw, ha20, standard60, PROFILE["length"], PROFILE["factor"]
    )
    signals, boundary_excluded = lead2026.filter_boundary(signals)
    if filter_local_dates:
        signals = {
            ts: signal for ts, signal in signals.items()
            if active_start <= rr.et_datetime(ts).date() <= active_end
        }
    _, raw_days = rr.rth_calendar(raw)
    active_days = select_rth_days(
        raw_days, active_start, active_end, filter_local_dates
    )
    return {
        "label": label,
        "contract": ticker,
        "raw": raw,
        "signals": signals,
        "context": context,
        "days": active_days,
        "source": provenance,
        "boundary_signals_excluded": boundary_excluded,
    }


def summarize_window(
    prepared: list[dict[str, Any]], start_minute: int, end_minute: int,
    *, risk_cap_points: float | None = None,
) -> dict[str, Any]:
    effective_risk_cap = (
        PROFILE["risk_cap_points"] if risk_cap_points is None else risk_cap_points
    )
    if effective_risk_cap <= 0:
        raise ValueError("risk_cap_points must be positive")
    period_results: list[dict[str, Any]] = []
    all_days: list[date] = []
    all_trades: list[rr.Trade] = []

    for contract in prepared:
        signals = filter_by_entry_window(
            contract["signals"], start_minute, end_minute
        )
        trades, order_info = stress.simulate_pine_orders(
            contract["raw"], signals, contract["context"],
            target_points=PROFILE["target_points"],
            max_initial_risk_points=effective_risk_cap,
            cooldown_minutes=PROFILE["cooldown_minutes"],
            gates=PROFILE["gates_minutes"],
        )
        days = contract["days"]
        full = stress.metric(trades, None, None, days)
        weeks = complete_rth_weeks(stress.complete_week_counts(trades, days))
        below_three = sum(week["completed_trades"] < 3 for week in weeks)
        period_results.append({
            "label": contract["label"],
            "contract": contract["contract"],
            "source": contract["source"],
            "boundary_signals_excluded": contract["boundary_signals_excluded"],
            "signals_after_time_filter": len(signals),
            "full": lead2025.compact(full),
            "full_et_weeks": weeks,
            "full_et_weeks_below_three_trades": below_three,
            "order_diagnostics": order_info,
        })
        all_days.extend(days)
        all_trades.extend(trades)

    all_days = sorted(set(all_days))
    all_trades.sort(key=lambda trade: trade.entry_ts)
    full = stress.metric(all_trades, None, None, all_days)
    split_index = max(1, min(len(all_days) - 1, int(len(all_days) * 0.70)))
    split_day = all_days[split_index]
    train_days = all_days[:split_index]
    later_days = all_days[split_index:]
    train_trades = [
        trade for trade in all_trades if rr.et_datetime(trade.entry_ts).date() < split_day
    ]
    later_trades = [
        trade for trade in all_trades if rr.et_datetime(trade.entry_ts).date() >= split_day
    ]
    train = stress.metric(train_trades, None, None, train_days)
    later = stress.metric(later_trades, None, None, later_days)
    weeks = complete_rth_weeks(stress.complete_week_counts(all_trades, all_days))
    train_weeks = complete_rth_weeks(stress.complete_week_counts(train_trades, train_days))
    later_weeks = complete_rth_weeks(stress.complete_week_counts(later_trades, later_days))
    below = {
        "full": sum(week["completed_trades"] < 3 for week in weeks),
        "train": sum(week["completed_trades"] < 3 for week in train_weeks),
        "later": sum(week["completed_trades"] < 3 for week in later_weeks),
    }
    return {
        "weekly_coverage_rule": {
            "minimum_observed_rth_sessions": MIN_OBSERVED_RTH_SESSIONS_PER_FULL_WEEK,
            "reason": "Exclude weeks partly outside disjoint data windows while retaining observed holiday-shortened weeks with at least three RTH sessions.",
        },
        "execution_profile": {
            "target_points": PROFILE["target_points"],
            "risk_cap_points": effective_risk_cap,
            "cooldown_minutes": PROFILE["cooldown_minutes"],
            "gates_minutes": list(PROFILE["gates_minutes"]),
        },
        "periods": period_results,
        "pooled_disjoint_windows": {
            "sessions": len(all_days),
            "full": lead2025.compact(full),
            "full_et_weeks": weeks,
            "weeks_below_three_trades": below["full"],
            "continuous_drawdown_reported": False,
        },
        "chronological_70_30": {
            "train_sessions": split_index,
            "first_later_session_et": split_day.isoformat(),
            "train": lead2025.compact(train),
            "train_full_et_weeks": train_weeks,
            "train_weeks_below_three_trades": below["train"],
            "later": lead2025.compact(later),
            "later_full_et_weeks": later_weeks,
            "later_weeks_below_three_trades": below["later"],
        },
        "passes": {
            "full": passes_goal(full, below["full"]),
            "train": passes_goal(train, below["train"]),
            "later": passes_goal(later, below["later"]),
        },
    }


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    load_start = date(2025, 1, 1)
    load_end = date(2025, 12, 31)
    train_2025 = [
        prepare_contract(
            ticker, ticker, lead2025.DATA_DIR / filename,
            active_start, active_end, load_start, load_end,
        )
        for ticker, filename, active_start, active_end in lead2025.ACTIVE_CONTRACTS
    ]
    transfer_2026 = [
        prepare_contract(label, ticker, source, active_start, active_end,
                         active_start, active_end, filter_local_dates=False)
        for label, source, ticker, active_start, active_end in lead2026.PERIODS
    ]

    windows: list[dict[str, Any]] = []
    for label, start_minute, end_minute in TIME_WINDOWS:
        dev = summarize_window(train_2025, start_minute, end_minute)
        transfer = summarize_window(transfer_2026, start_minute, end_minute)
        windows.append({
            "window": {
                "label": label,
                "start_et_minute_inclusive": start_minute,
                "end_et_minute_exclusive": end_minute,
            },
            "development_2025": dev,
            "cross_contract_2026": transfer,
        })

    ranked = sorted(
        windows,
        key=lambda row: (
            row["development_2025"]["passes"]["train"],
            row["development_2025"]["chronological_70_30"]["train"]["profit_factor"] or 0.0,
            row["development_2025"]["chronological_70_30"]["train"]["win_rate_pct"] or 0.0,
            row["development_2025"]["chronological_70_30"]["train"]["net_usd"] or 0.0,
        ),
        reverse=True,
    )
    result = {
        "status": "fixed_time_of_day_ablation_not_untouched_validation",
        "profile": {
            "length": PROFILE["length"],
            "factor": PROFILE["factor"],
            "gates_minutes": list(PROFILE["gates_minutes"]),
            "target_points": PROFILE["target_points"],
            "risk_cap_points": PROFILE["risk_cap_points"],
            "cooldown_minutes": PROFILE["cooldown_minutes"],
            "strict_09_30_boundary_guard": True,
        },
        "costs": {
            "point_value_usd_per_point": stress.FILL_COSTS["point_value"],
            "adverse_slippage_ticks_per_market_side": stress.FILL_COSTS["slippage_ticks"],
            "commission_usd_per_contract_side": stress.COMMISSION,
        },
        "filter_definition": (
            "Filter by the next 1-minute entry bar's ET open, after the confirmed signal bar; "
            "the end minute is exclusive. Each retained signal map is fully replayed."
        ),
        "predeclared_windows": [
            {"label": label, "start_et_minute_inclusive": start, "end_et_minute_exclusive": end}
            for label, start, end in TIME_WINDOWS
        ],
        "training_ranked_windows": [row["window"]["label"] for row in ranked[:5]],
        "window_count": len(windows),
        "full_joint_passes_2025": sum(row["development_2025"]["passes"]["full"] for row in windows),
        "train_joint_passes_2025": sum(row["development_2025"]["passes"]["train"] for row in windows),
        "later_joint_passes_2025": sum(row["development_2025"]["passes"]["later"] for row in windows),
        "full_joint_passes_2026_by_period": count_joint_passes_by_period(
            windows, tuple(label for label, _, _, _, _ in lead2026.PERIODS)
        ),
        "windows": windows,
        "limitations": [
            "The screened lead and 2025/2026 contract windows were already inspected; none is an untouched holdout.",
            "A time-of-day gate changes future signal eligibility and cooldown; every window was fully replayed rather than filtered from a saved trade list.",
            "Pooled 2026 windows are disjoint; no continuous pooled drawdown is asserted.",
            "Python order simulation does not establish TradingView compilation or broker-emulator parity.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    result = run()
    print(json.dumps({
        "status": result["status"],
        "window_count": result["window_count"],
        "full_joint_passes_2025": result["full_joint_passes_2025"],
        "train_joint_passes_2025": result["train_joint_passes_2025"],
        "later_joint_passes_2025": result["later_joint_passes_2025"],
        "full_joint_passes_2026_by_period": result["full_joint_passes_2026_by_period"],
        "training_ranked_windows": result["training_ranked_windows"],
        "output": str(DEFAULT_OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
