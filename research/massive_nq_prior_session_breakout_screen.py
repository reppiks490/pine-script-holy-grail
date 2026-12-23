"""Fixed close breakout of prior RTH session extremes on standard 1m NQ."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import icarus_1m_st_mtf_grid as grid
import massive_nq_2025_lead_transfer as lead2025
import massive_nq_donchian_breakout_screen as donchian
import massive_nq_lead_quarter_transfer as lead2026
import massive_nq_prior_session_reclaim_screen as prior_reclaim
import massive_nq_time_of_day_screen as time_screen
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nq_prior_session_breakout_screen.json")
TRAIL_LOOKBACK = 10
GATES = (10, 20, 60)
TARGET_POINTS = 13.0
RISK_CAP_POINTS = 100.0
COOLDOWN_MINUTES = 480


def breakout_direction(
    current: rr.Bar,
    prior_high: float,
    prior_low: float,
    htf_states: tuple[tuple[int, int | None], ...],
    gates: tuple[int, ...] = GATES,
) -> int | None:
    """Return direction when a confirmed close breaks the prior RTH extreme."""
    states = dict(htf_states)
    if any(states.get(timeframe) is None for timeframe in gates):
        return None
    if all(states[timeframe] == 1 for timeframe in gates):
        if current.c > prior_high and current.c > current.o:
            return 1
    if all(states[timeframe] == -1 for timeframe in gates):
        if current.c < prior_low and current.c < current.o:
            return -1
    return None


def build_breakout_contract(
    raw: list[rr.Bar],
) -> tuple[
    dict[int, rr.Signal],
    dict[int, tuple[int | None, float | None]],
    dict[str, int],
]:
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

    rth_by_day: dict[date, list[rr.Bar]] = {}
    for bar in raw:
        if rr.is_rth(bar.ts):
            rth_by_day.setdefault(rr.et_datetime(bar.ts).date(), []).append(bar)
    prior_levels = prior_reclaim.previous_session_levels(rth_by_day)
    signals: dict[int, rr.Signal] = {}
    context: dict[int, tuple[int | None, float | None]] = {bar.ts: (None, None) for bar in raw}
    ready = signal_count = 0
    for day, session_bars in rth_by_day.items():
        prior = prior_levels.get(day)
        for index, bar in enumerate(session_bars):
            states = state_by_ts[bar.ts]
            if all(direction is not None for _, direction in states):
                ready += 1
            trail = donchian.donchian_levels(session_bars[:index], TRAIL_LOOKBACK)
            if trail is not None and all(direction is not None for _, direction in states):
                aligned = dict(states)[10]
                if all(direction == aligned for _, direction in states):
                    context[bar.ts] = (aligned, trail[1] if aligned == 1 else trail[0])
            if prior is None or trail is None:
                continue
            direction = breakout_direction(bar, prior[0], prior[1], states)
            if direction is not None:
                stop_line = trail[1] if direction == 1 else trail[0]
                signals[bar.ts] = rr.Signal(bar.ts, direction, stop_line, states)
                signal_count += 1
    return signals, context, {
        "bars": len(raw),
        "ready_confirmed_htf_rth_bars": ready,
        "prior_session_breakout_signals": signal_count,
    }


def prepare_sources() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    development = []
    for ticker, filename, active_start, active_end in lead2025.ACTIVE_CONTRACTS:
        contract = time_screen.prepare_contract(
            ticker, ticker, lead2025.DATA_DIR / filename,
            active_start, active_end, date(2025, 1, 1), date(2025, 12, 31),
        )
        signals, context, _ = build_breakout_contract(contract["raw"])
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
        contract["signals"], contract["context"], _ = build_breakout_contract(
            contract["raw"]
        )
        transfer.append(contract)
    return development, transfer


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    development, transfer = prepare_sources()
    dev_result = time_screen.summarize_window(
        development, time_screen.RTH_START_MINUTE, time_screen.RTH_END_MINUTE,
        risk_cap_points=RISK_CAP_POINTS,
    )
    transfer_result = time_screen.summarize_window(
        transfer, time_screen.RTH_START_MINUTE, time_screen.RTH_END_MINUTE,
        risk_cap_points=RISK_CAP_POINTS,
    )
    result = {
        "status": "fixed_prior_session_breakout_transfer_not_untouched_validation",
        "profile": {
            "entry": "confirmed RTH close beyond the immediately preceding observed RTH session high/low with agreeing candle body and aligned HTFs",
            "initial_stop": "prior10 RTH opposite-side structure, capped at 100 points",
            "trailing_stop": "prior10 RTH opposite-side structure while HTFs remain aligned",
            "target_points": TARGET_POINTS,
            "risk_cap_points": RISK_CAP_POINTS,
            "cooldown_minutes": COOLDOWN_MINUTES,
        },
        "costs": {
            "point_value_usd_per_point": time_screen.stress.FILL_COSTS["point_value"],
            "adverse_slippage_ticks_per_market_side": time_screen.stress.FILL_COSTS["slippage_ticks"],
            "commission_usd_per_contract_side": time_screen.stress.COMMISSION,
        },
        "development_2025": dev_result,
        "cross_contract_2026": transfer_result,
        "limitations": [
            "Prior-session levels use only the immediately preceding observed RTH session.",
            "The 2025 chain and all 2026 windows were already inspected; this is not an untouched holdout.",
            "Python OHLC replay does not establish TradingView compilation or broker-emulator parity.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    result = run()
    print(json.dumps({
        "status": result["status"],
        "2025_full": result["development_2025"]["pooled_disjoint_windows"]["full"],
        "2025_passes": result["development_2025"]["passes"],
        "2026_pooled": result["cross_contract_2026"]["pooled_disjoint_windows"]["full"],
        "2026_passes": result["cross_contract_2026"]["passes"],
        "output": str(DEFAULT_OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
