"""Fixed 1m EMA20 reclaim transfer screen on the NQ front-month chain."""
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


DEFAULT_OUTPUT = Path("research/massive_nq_ema_reclaim_screen.json")
EMA_LENGTH = 20
GATES = (10, 20, 60)
TARGET_POINTS = 13.0
RISK_CAP_POINTS = 100.0
COOLDOWN_MINUTES = 480


def ema_by_timestamp(bars: list[rr.Bar], length: int) -> dict[int, float]:
    """Compute causal close-based EMA values keyed by each 1m bar open."""
    if length <= 0:
        raise ValueError("EMA length must be positive")
    if any(bars[index].ts <= bars[index - 1].ts for index in range(1, len(bars))):
        raise ValueError("bars must be ordered by unique increasing timestamps")
    if not bars:
        return {}
    alpha = 2.0 / (length + 1.0)
    value = bars[0].c
    output = {bars[0].ts: value}
    for bar in bars[1:]:
        value = alpha * bar.c + (1.0 - alpha) * value
        output[bar.ts] = value
    return output


def pullback_reclaim_direction(
    previous: rr.Bar,
    current: rr.Bar,
    previous_ema: float,
    current_ema: float,
    htf_states: tuple[tuple[int, int | None], ...],
    gates: tuple[int, ...] = GATES,
) -> int | None:
    """Return a direction for a close-confirmed EMA reclaim with aligned HTFs."""
    states = dict(htf_states)
    if any(states.get(timeframe) is None for timeframe in gates):
        return None
    if all(states[timeframe] == 1 for timeframe in gates):
        if previous.c <= previous_ema and current.c > current_ema and current.c > current.o:
            return 1
    if all(states[timeframe] == -1 for timeframe in gates):
        if previous.c >= previous_ema and current.c < current_ema and current.c < current.o:
            return -1
    return None


def swing_stop_line(
    bars: list[rr.Bar], index: int, direction: int, lookback: int = 5
) -> float:
    """Return the current/prior pullback extreme used for the initial stop."""
    if direction not in (-1, 1):
        raise ValueError("direction must be +1 or -1")
    if lookback <= 0 or index < lookback - 1 or index >= len(bars):
        raise ValueError("lookback window must be positive and fully available")
    window = bars[index - lookback + 1:index + 1]
    return min(bar.l for bar in window) if direction > 0 else max(bar.h for bar in window)


def build_reclaim_contract(
    raw: list[rr.Bar],
    stop_mode: str = "ema",
    stop_lookback: int = 5,
) -> tuple[
    dict[int, rr.Signal],
    dict[int, tuple[int | None, float | None]],
    dict[str, int],
]:
    """Build 1m EMA20 crosses and confirmed HA/standard HTF context."""
    if stop_mode not in {"ema", "swing"}:
        raise ValueError("stop_mode must be 'ema' or 'swing'")
    if stop_lookback <= 0:
        raise ValueError("stop_lookback must be positive")
    ha10 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 10))
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 20))
    standard60 = grid.aggregate_utc(raw, 60)
    d10, _ = rr.supertrend(ha10, 14, 3.0)
    d20, _ = rr.supertrend(ha20, 14, 3.0)
    d60, _ = rr.supertrend(standard60, 14, 3.0)
    c10 = grid.map_context(raw, ha10, d10, 10)
    c20 = grid.map_context(raw, ha20, d20, 20)
    c60 = grid.map_context(raw, standard60, d60, 60)
    emas = ema_by_timestamp(raw, EMA_LENGTH)
    signals: dict[int, rr.Signal] = {}
    context: dict[int, tuple[int | None, float | None]] = {}
    ready = 0
    for index in range(1, len(raw)):
        previous = raw[index - 1]
        current = raw[index]
        current_ema = emas[current.ts]
        previous_ema = emas[previous.ts]
        htf = ((10, c10[index]), (20, c20[index]), (60, c60[index]))
        direction = (
            1 if current.c > current_ema
            else -1 if current.c < current_ema else None
        )
        context[current.ts] = (direction, current_ema)
        if all(value is not None for _, value in htf):
            ready += 1
        if not rr.is_rth(previous.ts) or not rr.is_rth(current.ts):
            continue
        signal_direction = pullback_reclaim_direction(
            previous, current, previous_ema, current_ema, htf
        )
        if signal_direction is not None:
            stop_line = (
                current_ema if stop_mode == "ema"
                else swing_stop_line(raw, index, signal_direction, stop_lookback)
            )
            signals[current.ts] = rr.Signal(
                current.ts, signal_direction, stop_line, htf
            )
    return signals, context, {
        "bars": len(raw),
        "ready_confirmed_htf_bars": ready,
        "ema20_reclaim_signals": len(signals),
    }


def prepare_sources(
    stop_mode: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    development: list[dict[str, Any]] = []
    for ticker, filename, active_start, active_end in lead2025.ACTIVE_CONTRACTS:
        contract = time_screen.prepare_contract(
            ticker, ticker, lead2025.DATA_DIR / filename,
            active_start, active_end, date(2025, 1, 1), date(2025, 12, 31),
        )
        signals, context, _ = build_reclaim_contract(contract["raw"], stop_mode)
        allowed_days = set(contract["days"])
        contract["signals"] = {
            ts: signal for ts, signal in signals.items()
            if rr.et_datetime(ts).date() in allowed_days
        }
        contract["context"] = context
        development.append(contract)

    transfer: list[dict[str, Any]] = []
    for label, source, ticker, active_start, active_end in lead2026.PERIODS:
        contract = time_screen.prepare_contract(
            label, ticker, source, active_start, active_end,
            active_start, active_end, filter_local_dates=False,
        )
        contract["signals"], contract["context"], _ = build_reclaim_contract(
            contract["raw"], stop_mode
        )
        transfer.append(contract)
    return development, transfer


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    full_start = time_screen.RTH_START_MINUTE
    full_end = time_screen.RTH_END_MINUTE
    variants: dict[str, dict[str, Any]] = {}
    for stop_mode in ("ema", "swing"):
        development, transfer = prepare_sources(stop_mode)
        variants[stop_mode] = {
            "development_2025": time_screen.summarize_window(
                development, full_start, full_end
            ),
            "cross_contract_2026": time_screen.summarize_window(
                transfer, full_start, full_end
            ),
        }
    result = {
        "status": "fixed_ema20_reclaim_transfer_screen_not_untouched_validation",
        "profile": {
            "ema_length": EMA_LENGTH,
            "signal": "confirmed 1m close crosses EMA20, candle body agrees with direction, and 10m/20m HA plus 60m standard Supertrends agree",
            "stop_reference": {
                "ema": "EMA20 at signal close, then trailing EMA20 while trend-side conditions hold",
                "swing": "lowest low / highest high of current and previous 4 signal-timeframe bars, then trailing EMA20 while trend-side conditions hold",
            },
            "target_points": TARGET_POINTS,
            "risk_cap_points": RISK_CAP_POINTS,
            "cooldown_minutes": COOLDOWN_MINUTES,
            "strict_rth_entries": True,
        },
        "costs": {
            "point_value_usd_per_point": time_screen.stress.FILL_COSTS["point_value"],
            "adverse_slippage_ticks_per_market_side": time_screen.stress.FILL_COSTS["slippage_ticks"],
            "commission_usd_per_contract_side": time_screen.stress.COMMISSION,
        },
        "variants": variants,
        "limitations": [
            "This fixed rule was selected as a mechanism check after an analogous EMA reclaim lost on a 5m MNQ proxy; that proxy is separate from this 1m NQ result.",
            "The 2025 chain and 2026 contract periods were already inspected; none is an untouched holdout.",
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
        "variants": {
            name: {
                "2025_full": details["development_2025"]["pooled_disjoint_windows"]["full"],
                "2025_passes": details["development_2025"]["passes"],
                "2026_pooled": details["cross_contract_2026"]["pooled_disjoint_windows"]["full"],
                "2026_passes": details["cross_contract_2026"]["passes"],
            }
            for name, details in result["variants"].items()
        },
        "output": str(DEFAULT_OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
