"""Fixed RTH Donchian breakout transfer screen on standard 1m NQ."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_2025_lead_transfer as lead2025
import massive_nq_lead_quarter_transfer as lead2026
import massive_nq_time_of_day_screen as time_screen
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nq_donchian_breakout_screen.json")
CHANNEL_LOOKBACK = 20
STOP_LOOKBACK = 10
GATES = (10, 20, 60)
TARGET_POINTS = 13.0
COOLDOWN_MINUTES = 480
RISK_CAPS = (10.0, 15.0, 20.0, 25.0, 30.0, 40.0, 60.0, 80.0, 100.0)


def donchian_levels(
    prior_bars: list[rr.Bar], lookback: int
) -> tuple[float, float] | None:
    """Return (highest high, lowest low) from completed prior bars only."""
    if lookback <= 0:
        raise ValueError("lookback must be positive")
    if len(prior_bars) < lookback:
        return None
    window = prior_bars[-lookback:]
    return max(bar.h for bar in window), min(bar.l for bar in window)


def breakout_direction(
    current: rr.Bar,
    channel_high: float,
    channel_low: float,
    htf_states: tuple[tuple[int, int | None], ...],
    gates: tuple[int, ...] = GATES,
) -> int | None:
    """Return a direction on a close beyond the prior RTH channel and aligned HTFs."""
    states = dict(htf_states)
    if any(states.get(timeframe) is None for timeframe in gates):
        return None
    if all(states[timeframe] == 1 for timeframe in gates):
        if current.c > channel_high and current.c > current.o:
            return 1
    if all(states[timeframe] == -1 for timeframe in gates):
        if current.c < channel_low and current.c < current.o:
            return -1
    return None


def build_donchian_contract(
    raw: list[rr.Bar],
) -> tuple[
    dict[int, rr.Signal],
    dict[int, tuple[int | None, float | None]],
    dict[str, int],
]:
    """Build RTH-only 20-bar breakouts and 10-bar structure stops."""
    ha10 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 10))
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    d10, _ = rr.supertrend(ha10, 14, 3.0)
    d20, _ = rr.supertrend(ha20, 14, 3.0)
    d60, _ = rr.supertrend(standard60, 14, 3.0)
    c10 = grid.map_context(raw, ha10, d10, 10)
    c20 = grid.map_context(raw, ha20, d20, 20)
    c60 = grid.map_context(raw, standard60, d60, 60)
    state_by_ts = {
        bar.ts: ((10, c10[index]), (20, c20[index]), (60, c60[index]))
        for index, bar in enumerate(raw)
    }

    signals: dict[int, rr.Signal] = {}
    context: dict[int, tuple[int | None, float | None]] = {
        bar.ts: (None, None) for bar in raw
    }
    session_bars: list[rr.Bar] = []
    current_day: date | None = None
    ready = signal_count = 0
    for bar in raw:
        local_day = rr.et_datetime(bar.ts).date()
        if not rr.is_rth(bar.ts):
            continue
        if local_day != current_day:
            current_day = local_day
            session_bars = []
        states = state_by_ts[bar.ts]
        if all(direction is not None for _, direction in states):
            ready += 1
        channel = donchian_levels(session_bars, CHANNEL_LOOKBACK)
        stop_range = donchian_levels(session_bars, STOP_LOOKBACK)
        if stop_range is not None and all(direction is not None for _, direction in states):
            aligned_direction = dict(states)[10]
            if all(direction == aligned_direction for _, direction in states):
                trailing_line = stop_range[1] if aligned_direction == 1 else stop_range[0]
                context[bar.ts] = (aligned_direction, trailing_line)
        if channel is not None and stop_range is not None:
            direction = breakout_direction(bar, channel[0], channel[1], states)
            if direction is not None:
                stop_line = stop_range[1] if direction == 1 else stop_range[0]
                signals[bar.ts] = rr.Signal(bar.ts, direction, stop_line, states)
                signal_count += 1
        session_bars.append(bar)
    return signals, context, {
        "bars": len(raw),
        "ready_confirmed_htf_rth_bars": ready,
        "breakout_signals": signal_count,
    }


def prepare_sources() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    development = []
    for ticker, filename, active_start, active_end in lead2025.ACTIVE_CONTRACTS:
        contract = time_screen.prepare_contract(
            ticker, ticker, lead2025.DATA_DIR / filename,
            active_start, active_end, date(2025, 1, 1), date(2025, 12, 31),
        )
        signals, context, _ = build_donchian_contract(contract["raw"])
        allowed_days = set(contract["days"])
        contract["signals"] = {
            ts: signal for ts, signal in signals.items()
            if rr.et_datetime(ts).date() in allowed_days
        }
        contract["context"] = context
        development.append(contract)

    transfer = []
    for label, source, ticker, active_start, active_end in lead2026.PERIODS:
        contract = time_screen.prepare_contract(
            label, ticker, source, active_start, active_end,
            active_start, active_end, filter_local_dates=False,
        )
        contract["signals"], contract["context"], _ = build_donchian_contract(
            contract["raw"]
        )
        transfer.append(contract)
    return development, transfer


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    development, transfer = prepare_sources()
    candidates = []
    for risk_cap in RISK_CAPS:
        candidates.append({
            "risk_cap_points": risk_cap,
            "development_2025": time_screen.summarize_window(
                development, time_screen.RTH_START_MINUTE, time_screen.RTH_END_MINUTE,
                risk_cap_points=risk_cap,
            ),
            "cross_contract_2026": time_screen.summarize_window(
                transfer, time_screen.RTH_START_MINUTE, time_screen.RTH_END_MINUTE,
                risk_cap_points=risk_cap,
            ),
        })
    ranked = sorted(
        candidates,
        key=lambda row: (
            row["development_2025"]["passes"]["train"],
            row["development_2025"]["chronological_70_30"]["train"]["profit_factor"] or 0.0,
            row["development_2025"]["chronological_70_30"]["train"]["win_rate_pct"] or 0.0,
            row["development_2025"]["chronological_70_30"]["train"]["net_usd"] or 0.0,
        ),
        reverse=True,
    )
    result = {
        "status": "fixed_rth_donchian_risk_cap_screen_not_untouched_validation",
        "profile": {
            "entry": "RTH close beyond the prior 20 completed RTH 1m bars' high/low, with candle body and confirmed 10m/20m/60m Supertrend directions aligned",
            "initial_stop": "prior 10 completed RTH 1m bars' opposite-side extreme, capped at the tested risk limit",
            "trailing_stop": "prior 10-bar opposite-side RTH extreme while HTF directions remain aligned",
            "target_points": TARGET_POINTS,
            "risk_caps_points": list(RISK_CAPS),
            "cooldown_minutes": COOLDOWN_MINUTES,
        },
        "costs": {
            "point_value_usd_per_point": time_screen.stress.FILL_COSTS["point_value"],
            "adverse_slippage_ticks_per_market_side": time_screen.stress.FILL_COSTS["slippage_ticks"],
            "commission_usd_per_contract_side": time_screen.stress.COMMISSION,
        },
        "risk_cap_count": len(candidates),
        "full_joint_passes_2025": sum(row["development_2025"]["passes"]["full"] for row in candidates),
        "train_joint_passes_2025": sum(row["development_2025"]["passes"]["train"] for row in candidates),
        "later_joint_passes_2025": sum(row["development_2025"]["passes"]["later"] for row in candidates),
        "pooled_full_joint_passes_2026": sum(row["cross_contract_2026"]["passes"]["full"] for row in candidates),
        "training_ranked_risk_caps_points": [row["risk_cap_points"] for row in ranked],
        "candidates": candidates,
        "limitations": [
            "RTH bars alone define breakout levels; HTF indicators still use their confirmed extended-session source bars.",
            "The 2025 chain and all 2026 windows were already inspected; this is not an untouched holdout.",
            "Python OHLC order replay does not establish TradingView compilation or broker-emulator parity.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    result = run()
    print(json.dumps({
        "status": result["status"],
        "risk_cap_count": result["risk_cap_count"],
        "full_joint_passes_2025": result["full_joint_passes_2025"],
        "train_joint_passes_2025": result["train_joint_passes_2025"],
        "later_joint_passes_2025": result["later_joint_passes_2025"],
        "pooled_full_joint_passes_2026": result["pooled_full_joint_passes_2026"],
        "training_ranked_risk_caps_points": result["training_ranked_risk_caps_points"],
        "candidates": [
            {
                "risk_cap_points": row["risk_cap_points"],
                "2025_full": row["development_2025"]["pooled_disjoint_windows"]["full"],
                "2026_pooled": row["cross_contract_2026"]["pooled_disjoint_windows"]["full"],
            }
            for row in result["candidates"]
        ],
        "output": str(DEFAULT_OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
