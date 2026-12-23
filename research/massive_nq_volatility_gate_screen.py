"""Screen causal ATR-state gates on the frozen NQ 1m Supertrend lead."""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any

import massive_nq_lead_quarter_transfer as lead2026
import massive_nq_time_of_day_screen as time_screen
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nq_volatility_gate_screen.json")
ATR_LENGTH = 14
BASELINE_LENGTH = 60
THRESHOLDS = (0.8, 1.0, 1.2, 1.4)
GATES = (("all", None),) + tuple(
    (mode, threshold)
    for threshold in THRESHOLDS
    for mode in ("low", "high")
)


def atr_ratio_by_timestamp(
    bars: list[rr.Bar], atr_length: int = ATR_LENGTH,
    baseline_length: int = BASELINE_LENGTH,
) -> dict[int, float]:
    """Compare confirmed Wilder ATR to the mean of the prior ATR observations."""
    if atr_length <= 0 or baseline_length <= 0:
        raise ValueError("ATR and baseline lengths must be positive")
    if any(bars[index].ts <= bars[index - 1].ts for index in range(1, len(bars))):
        raise ValueError("bars must be ordered by unique increasing timestamps")

    true_ranges: list[float] = []
    previous_close: float | None = None
    for bar in bars:
        if previous_close is None:
            true_range = bar.h - bar.l
        else:
            true_range = max(
                bar.h - bar.l,
                abs(bar.h - previous_close),
                abs(bar.l - previous_close),
            )
        true_ranges.append(true_range)
        previous_close = bar.c

    atr_values = rr.rma(true_ranges, atr_length)
    ratios: dict[int, float] = {}
    for index in range(baseline_length, len(bars)):
        current = atr_values[index]
        prior = atr_values[index - baseline_length:index]
        if current is None or len(prior) != baseline_length or any(value is None for value in prior):
            continue
        baseline = sum(float(value) for value in prior) / baseline_length
        if baseline > 0.0:
            ratios[bars[index].ts] = float(current) / baseline
    return ratios


def filter_signals_by_volatility(
    signals: dict[int, rr.Signal], ratios: dict[int, float],
    mode: str, threshold: float,
) -> dict[int, rr.Signal]:
    """Keep signal bars whose confirmed ATR ratio is high or low enough."""
    if mode not in {"high", "low"}:
        raise ValueError("mode must be 'high' or 'low'")
    if not math.isfinite(threshold) or threshold <= 0.0:
        raise ValueError("threshold must be a positive finite number")
    if mode == "high":
        return {
            ts: signal for ts, signal in signals.items()
            if ratios.get(ts) is not None and ratios[ts] >= threshold
        }
    return {
        ts: signal for ts, signal in signals.items()
        if ratios.get(ts) is not None and ratios[ts] <= threshold
    }


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    year = time_screen.lead2025
    load_start, load_end = date(2025, 1, 1), date(2025, 12, 31)
    development = [
        time_screen.prepare_contract(
            ticker, ticker, year.DATA_DIR / filename,
            active_start, active_end, load_start, load_end,
        )
        for ticker, filename, active_start, active_end in year.ACTIVE_CONTRACTS
    ]
    transfer = [
        time_screen.prepare_contract(
            label, ticker, source, active_start, active_end,
            active_start, active_end, filter_local_dates=False,
        )
        for label, source, ticker, active_start, active_end in lead2026.PERIODS
    ]
    for contract in development + transfer:
        contract["volatility_ratio"] = atr_ratio_by_timestamp(contract["raw"])

    rows: list[dict[str, Any]] = []
    for mode, threshold in GATES:
        if mode == "all":
            dev_filtered = development
            transfer_filtered = transfer
            label = "all_signals"
        else:
            dev_filtered = [
                {**contract, "signals": filter_signals_by_volatility(
                    contract["signals"], contract["volatility_ratio"], mode, threshold
                )}
                for contract in development
            ]
            transfer_filtered = [
                {**contract, "signals": filter_signals_by_volatility(
                    contract["signals"], contract["volatility_ratio"], mode, threshold
                )}
                for contract in transfer
            ]
            label = f"{mode}_ratio_{threshold:.2f}"
        rows.append({
            "gate": {"label": label, "mode": mode, "threshold": threshold},
            "development_2025": time_screen.summarize_window(
                dev_filtered, time_screen.RTH_START_MINUTE, time_screen.RTH_END_MINUTE
            ),
            "cross_contract_2026": time_screen.summarize_window(
                transfer_filtered, time_screen.RTH_START_MINUTE, time_screen.RTH_END_MINUTE
            ),
        })

    ranked = sorted(
        rows,
        key=lambda row: (
            row["development_2025"]["passes"]["train"],
            row["development_2025"]["chronological_70_30"]["train"]["profit_factor"] or 0.0,
            row["development_2025"]["chronological_70_30"]["train"]["win_rate_pct"] or 0.0,
            row["development_2025"]["chronological_70_30"]["train"]["net_usd"] or 0.0,
        ),
        reverse=True,
    )
    period_labels = tuple(label for label, _, _, _, _ in lead2026.PERIODS)
    result = {
        "status": "causal_atr_state_gate_screen_not_untouched_validation",
        "profile": {
            "length": time_screen.PROFILE["length"],
            "factor": time_screen.PROFILE["factor"],
            "gates_minutes": list(time_screen.PROFILE["gates_minutes"]),
            "target_points": time_screen.PROFILE["target_points"],
            "risk_cap_points": time_screen.PROFILE["risk_cap_points"],
            "cooldown_minutes": time_screen.PROFILE["cooldown_minutes"],
            "strict_09_30_boundary_guard": True,
        },
        "volatility_definition": {
            "indicator": "Wilder ATR(14) on standard 1m OHLC",
            "ratio": "ATR(14) at the signal bar close divided by the arithmetic mean of the prior 60 completed ATR(14) observations",
            "available_at": "confirmed signal-bar close, before next-bar entry",
            "thresholds": list(THRESHOLDS),
            "modes": ["low: ratio <= threshold", "high: ratio >= threshold"],
        },
        "costs": {
            "point_value_usd_per_point": time_screen.stress.FILL_COSTS["point_value"],
            "adverse_slippage_ticks_per_market_side": time_screen.stress.FILL_COSTS["slippage_ticks"],
            "commission_usd_per_contract_side": time_screen.stress.COMMISSION,
        },
        "window_count": len(rows),
        "full_joint_passes_2025": sum(row["development_2025"]["passes"]["full"] for row in rows),
        "train_joint_passes_2025": sum(row["development_2025"]["passes"]["train"] for row in rows),
        "later_joint_passes_2025": sum(row["development_2025"]["passes"]["later"] for row in rows),
        "pooled_full_joint_passes_2026": sum(
            row["cross_contract_2026"]["passes"]["full"] for row in rows
        ),
        "full_joint_passes_2026_by_period": time_screen.count_joint_passes_by_period(
            rows, period_labels
        ),
        "training_ranked_gates": [row["gate"]["label"] for row in ranked[:5]],
        "gates": rows,
        "limitations": [
            "The 2025 chain and all 2026 periods were already inspected; none is an untouched holdout.",
            "Each threshold is a predeclared research gate, not a Pine change or a deployable selection.",
            "Pooled 2026 periods are disjoint and do not form a continuous equity curve.",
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
        "pooled_full_joint_passes_2026": result["pooled_full_joint_passes_2026"],
        "full_joint_passes_2026_by_period": result["full_joint_passes_2026_by_period"],
        "training_ranked_gates": result["training_ranked_gates"],
        "output": str(DEFAULT_OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
