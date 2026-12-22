#!/usr/bin/env python3
"""Count settings that satisfy joint chronological performance constraints.

This reads the already-screened 14,400-row NQ 1m grid. It does not fit a
strategy, tune parameters, or claim an independent holdout: the later split
was already examined during prior development.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GRID = ROOT / "research/icarus_1m_st_mtf_grid_14400.csv.gz"
DEFAULT_SUMMARY = ROOT / "research/icarus_1m_st_mtf_grid_14400_summary.json"
DEFAULT_OUTPUT = ROOT / "research/chronological_constraint_audit_2026-12-22.json"
PREFIXES = ("train", "holdout")
CONFIG_FIELDS = ("atr_length", "factor", "gate", "target_points",
                 "risk_cap_points", "cooldown_minutes")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def as_float(row: dict[str, str], key: str) -> float | None:
    raw = row[key]
    if raw in ("", "None", "null"):
        return None
    value = float(raw)
    return value if math.isfinite(value) else None


def read_grid(path: Path) -> list[dict[str, str]]:
    with gzip.open(path, "rt", newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 14_400:
        raise ValueError(f"expected 14,400 grid rows, found {len(rows)}")
    required = {"atr_length", "factor", "gate", "target_points",
                "risk_cap_points", "cooldown_minutes"}
    required.update(f"{prefix}_{field}" for prefix in PREFIXES
                    for field in ("trades", "wins", "win_rate_pct",
                                  "win_rate_wilson95_lower", "trades_per_5_sessions",
                                  "profit_factor", "net_usd",
                                  "max_trade_close_drawdown_usd"))
    missing = required.difference(rows[0])
    if missing:
        raise ValueError(f"grid is missing columns: {sorted(missing)}")
    return rows


def config(row: dict[str, str]) -> dict[str, Any]:
    return {
        "atr_length": int(row["atr_length"]),
        "factor": float(row["factor"]),
        "gate": row["gate"],
        "target_points": float(row["target_points"]),
        "risk_cap_points": float(row["risk_cap_points"]),
        "cooldown_minutes": int(row["cooldown_minutes"]),
    }


def details(row: dict[str, str], prefix: str) -> dict[str, Any]:
    return {
        "trades": int(row[f"{prefix}_trades"]),
        "wins": int(row[f"{prefix}_wins"]),
        "win_rate_pct": as_float(row, f"{prefix}_win_rate_pct"),
        "wilson_95_lower_pct": as_float(row, f"{prefix}_win_rate_wilson95_lower"),
        "trades_per_5_sessions": as_float(row, f"{prefix}_trades_per_5_sessions"),
        "profit_factor": as_float(row, f"{prefix}_profit_factor"),
        "net_usd": as_float(row, f"{prefix}_net_usd"),
        "max_trade_close_drawdown_usd": as_float(
            row, f"{prefix}_max_trade_close_drawdown_usd"),
    }


def passes(row: dict[str, str], accuracy_floor: float,
           pf_floor: float, pace_floor: float) -> bool:
    for prefix in PREFIXES:
        rate = as_float(row, f"{prefix}_win_rate_pct")
        pf = as_float(row, f"{prefix}_profit_factor")
        pace = as_float(row, f"{prefix}_trades_per_5_sessions")
        if rate is None or pf is None or pace is None:
            return False
        if rate < accuracy_floor or pf < pf_floor or pace < pace_floor:
            return False
    return True


def candidate(row: dict[str, str]) -> dict[str, Any]:
    return {
        "config": config(row),
        "train": details(row, "train"),
        "holdout": details(row, "holdout"),
        "all_sessions": {
            "trades": int(row["all_trades"]),
            "wins": int(row["all_wins"]),
            "win_rate_pct": as_float(row, "all_win_rate_pct"),
            "profit_factor": as_float(row, "all_profit_factor"),
            "net_usd": as_float(row, "all_net_usd"),
            "max_trade_close_drawdown_usd": as_float(
                row, "all_max_trade_close_drawdown_usd"),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", type=Path, default=DEFAULT_GRID)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    grid = args.grid.resolve()
    summary_path = args.summary.resolve()
    rows = read_grid(grid)
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    pace_floor = 3.0
    pf_floor = 2.1
    floors = (80.0, 85.0, 90.0, 92.0, 95.0)

    pace_rows = [row for row in rows
                 if all((as_float(row, f"{p}_trades_per_5_sessions") or 0) >= pace_floor
                        for p in PREFIXES)]
    profitable_pace_rows = [row for row in pace_rows
                            if all((as_float(row, f"{p}_profit_factor") or 0) > 1.0
                                   for p in PREFIXES)]
    counts = {
        "all_rows": len(rows),
        "pace_at_least_3_per_5_sessions_both_splits": len(pace_rows),
        "pace_and_profit_factor_over_1_both_splits": len(profitable_pace_rows),
        "joint_accuracy_pf_pace": {
            f"accuracy_at_least_{int(floor)}_pct_pf_at_least_2_1_pace_at_least_3": sum(
                passes(row, floor, pf_floor, pace_floor) for row in rows)
            for floor in floors
        },
    }

    stricter = [row for row in rows if passes(row, 85.0, pf_floor, pace_floor)]
    stricter.sort(key=lambda row: (
        min(as_float(row, "train_win_rate_pct") or 0,
            as_float(row, "holdout_win_rate_pct") or 0),
        min(as_float(row, "train_profit_factor") or 0,
            as_float(row, "holdout_profit_factor") or 0),
        -(as_float(row, "all_max_trade_close_drawdown_usd") or 0),
    ), reverse=True)

    result = {
        "status": "recount_of_previously_screened_development_grid",
        "interpretation": (
            "Counts describe settings already selected from a short 16-session NQ sample. "
            "The 5-session later split was previously examined during development and is "
            "not an untouched final test. A normalized five-session pace does not prove "
            "at least three trades in every calendar week."
        ),
        "criteria": {
            "chronological_splits": summary["split"],
            "pace_floor": "at least 3 trades per 5 observed RTH sessions in both splits",
            "profit_factor_floor": pf_floor,
            "accuracy_floors_pct": list(floors),
            "split_metrics_required_individually": True,
        },
        "input": {
            "grid_path": str(args.grid),
            "grid_sha256": sha256(grid),
            "summary_path": str(args.summary),
            "summary_sha256": sha256(summary_path),
            "rows": len(rows),
        },
        "counts": counts,
        "all_candidates_at_least_85_pct_pf_2_1_and_pace_3": [
            candidate(row) for row in stricter
        ],
        "conclusion": (
            "No row in this 14,400-setting grid satisfies at least 90% wins, PF 2.1, "
            "and the three-per-five-session pace in both chronological splits."
            if counts["joint_accuracy_pf_pace"][
                "accuracy_at_least_90_pct_pf_at_least_2_1_pace_at_least_3"] == 0
            else "At least one row clears the stated joint screen; it still requires untouched validation."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "counts": counts,
                      "candidate_count_at_85_pct": len(stricter)}, indent=2))


if __name__ == "__main__":
    main()
