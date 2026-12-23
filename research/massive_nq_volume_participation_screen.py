"""Causal relative-volume gates on the frozen NQ 1m Supertrend lead."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from datetime import date
from pathlib import Path
from typing import Any

import massive_nq_2025_lead_transfer as lead2025
import massive_nq_2025_vwap_reclaim_screen as vwap
import massive_nq_lead_quarter_transfer as lead2026
import massive_nq_time_of_day_screen as time_screen
import nq_1m_supertrend_ride_research as rr


DEFAULT_OUTPUT = Path("research/massive_nq_volume_participation_screen.json")
REFERENCE_LENGTH = 20
THRESHOLDS = (0.75, 1.0, 1.25, 1.5, 2.0)
GATES = (("all", None),) + tuple(
    (mode, threshold)
    for threshold in THRESHOLDS
    for mode in ("low", "high")
)


def has_volume_column(path: Path) -> bool:
    with path.open(newline="", encoding="utf-8") as handle:
        fields = next(csv.reader(handle), [])
    return "volume" in fields


def resolve_volume_source(source: Path, sidecar: Path | None = None) -> Path | None:
    """Prefer native OHLCV; otherwise use a timestamp-aligned volume sidecar."""
    if source.exists() and has_volume_column(source):
        return source
    if sidecar is not None and sidecar.exists() and has_volume_column(sidecar):
        return sidecar
    return None


def volume_ratio_by_timestamp(
    bars: list[rr.Bar], volumes: dict[int, float],
    reference_length: int = REFERENCE_LENGTH,
) -> dict[int, float]:
    """Compare confirmed signal-bar volume to mean volume of prior 1m bars."""
    if reference_length <= 0:
        raise ValueError("reference_length must be positive")
    if any(bars[index].ts <= bars[index - 1].ts for index in range(1, len(bars))):
        raise ValueError("bars must be ordered by unique increasing timestamps")
    ratios: dict[int, float] = {}
    for index in range(reference_length, len(bars)):
        current = volumes.get(bars[index].ts)
        prior = [volumes.get(bars[pos].ts) for pos in range(index - reference_length, index)]
        if current is None or current < 0 or any(value is None or value < 0 for value in prior):
            continue
        baseline = sum(float(value) for value in prior if value is not None) / reference_length
        if baseline > 0.0:
            ratios[bars[index].ts] = current / baseline
    return ratios


def filter_signals_by_volume_ratio(
    signals: dict[int, rr.Signal], ratios: dict[int, float],
    mode: str, threshold: float,
) -> dict[int, rr.Signal]:
    """Keep confirmed signals with high or low relative volume."""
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


def prepare_contract(
    label: str,
    ticker: str,
    source: Path,
    active_start,
    active_end,
    load_start,
    load_end,
    *,
    filter_local_dates: bool,
    volume_source: Path | None = None,
) -> dict[str, Any]:
    selected_volume_source = resolve_volume_source(source, volume_source)
    if selected_volume_source is None:
        raise ValueError(f"volume column is missing from source and sidecar for {source}")
    contract = time_screen.prepare_contract(
        label, ticker, source, active_start, active_end,
        load_start, load_end, filter_local_dates=filter_local_dates,
    )
    volumes = vwap.load_volumes(selected_volume_source, ticker)
    ratios = volume_ratio_by_timestamp(contract["raw"], volumes)
    contract["volume_ratios"] = ratios
    contract["volume_ratio_observations"] = len(ratios)
    contract["source"]["volume_source_file"] = str(selected_volume_source.resolve())
    contract["source"]["volume_source_sha256"] = hashlib.sha256(
        selected_volume_source.read_bytes()
    ).hexdigest()
    contract["source"]["volume_ratio_observations"] = len(ratios)
    return contract


def prepare_sources() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, str]]]:
    development = [
        prepare_contract(
            ticker, ticker, lead2025.DATA_DIR / filename,
            active_start, active_end, date(2025, 1, 1), date(2025, 12, 31),
            filter_local_dates=True,
        )
        for ticker, filename, active_start, active_end in lead2025.ACTIVE_CONTRACTS
    ]
    transfer: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    sidecars = {
        "NQH6": Path("/workspace/nq_validation_data/nqh6_q1_2026_volume_1m.csv"),
        "NQM6": Path("/workspace/nq_validation_data/nqm6_q2_2026_volume_1m.csv"),
    }
    for label, source, ticker, active_start, active_end in lead2026.PERIODS:
        volume_source = resolve_volume_source(source, sidecars.get(ticker))
        if volume_source is None:
            skipped.append({"label": label, "contract": ticker, "source": str(source)})
            continue
        transfer.append(prepare_contract(
            label, ticker, source, active_start, active_end,
            active_start, active_end, filter_local_dates=False,
            volume_source=volume_source,
        ))
    return development, transfer, skipped


def summarize_gates(
    development: list[dict[str, Any]], transfer: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for mode, threshold in GATES:
        if mode == "all":
            dev_filtered, transfer_filtered = development, transfer
            label = "all_signals"
        else:
            dev_filtered = [
                {**contract, "signals": filter_signals_by_volume_ratio(
                    contract["signals"], contract["volume_ratios"], mode, threshold
                )}
                for contract in development
            ]
            transfer_filtered = [
                {**contract, "signals": filter_signals_by_volume_ratio(
                    contract["signals"], contract["volume_ratios"], mode, threshold
                )}
                for contract in transfer
            ]
            label = f"{mode}_ratio_{threshold:.2f}"
        rows.append({
            "gate": {"label": label, "mode": mode, "threshold": threshold},
            "development_2025": time_screen.summarize_window(
                dev_filtered, time_screen.RTH_START_MINUTE, time_screen.RTH_END_MINUTE
            ),
            "available_volume_contracts_2026": time_screen.summarize_window(
                transfer_filtered, time_screen.RTH_START_MINUTE, time_screen.RTH_END_MINUTE
            ),
        })
    return rows


def run(output: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    development, transfer, skipped = prepare_sources()
    rows = summarize_gates(development, transfer)
    result = {
        "status": "causal_volume_participation_gate_screen_not_untouched_validation",
        "profile": {
            "length": time_screen.PROFILE["length"],
            "factor": time_screen.PROFILE["factor"],
            "gates_minutes": list(time_screen.PROFILE["gates_minutes"]),
            "target_points": time_screen.PROFILE["target_points"],
            "risk_cap_points": time_screen.PROFILE["risk_cap_points"],
            "cooldown_minutes": time_screen.PROFILE["cooldown_minutes"],
            "strict_09_30_boundary_guard": True,
        },
        "volume_definition": {
            "ratio": "signal-bar 1m volume divided by mean volume of the prior 20 observed 1m bars",
            "available_at": "confirmed signal-bar close, before next-bar entry",
            "reference_length": REFERENCE_LENGTH,
            "thresholds": list(THRESHOLDS),
            "modes": ["low: ratio <= threshold", "high: ratio >= threshold"],
            "reset": "continuous across the contract's observed extended-session bars, including overnight",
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
        "pooled_full_joint_passes_2026_available_volume_only": sum(
            row["available_volume_contracts_2026"]["passes"]["full"] for row in rows
        ),
        "skipped_2026_periods_without_volume": skipped,
        "gates": rows,
        "limitations": [
            "NQH6 Q1 and NQM6 Q2 volume came from separate Massive 1m aggregate sidecars, verified against all active OHLC timestamps; NQU6 Q3 and NQZ6 Q4 use their existing OHLCV files.",
            "The 2025 chain and available 2026 windows were already inspected; this is not an untouched holdout.",
            "Volume is aggregated trade volume, not full order book or queue information.",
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
        "pooled_full_joint_passes_2026_available_volume_only": result[
            "pooled_full_joint_passes_2026_available_volume_only"
        ],
        "skipped_2026_periods_without_volume": result["skipped_2026_periods_without_volume"],
        "output": str(DEFAULT_OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
