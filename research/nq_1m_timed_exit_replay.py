"""F4DE-inspired timed-exit ablation on the locked NQ 1m candidate.

This tests only the public high-level claim that time-based stops may help.
It is not a replication of F4DE's unpublished timing/price-level method.
The exact locked candidate signals and bracket rules are reused; a maximum
holding time closes at the first 1m open at or after the limit.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import icarus_1m_st_mtf_grid as grid
import nq_1m_supertrend_ride_research as rr


LENGTH = 14
FACTOR = 3.5
GATES = (20,)
TARGET = 20.0
RISK_CAP = 80.0
COOLDOWN_MINUTES = 360
MAX_HOLD_MINUTES = (5, 10, 15, 20, 30, 45, 60, 90, 120)
OUT = Path(__file__).resolve().parent
JSON_PATH = OUT / "nq_1m_timed_exit_replay.json"
CSV_PATH = OUT / "nq_1m_timed_exit_trade_ledger.csv"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    raw, raw_info = rr.load_bars(grid.RAW_PATH)
    ha20, ha20_info = rr.load_bars(grid.HA20_PATH)
    st60, st60_info = rr.load_bars(grid.ST60_PATH)
    signals, st_context = grid.build_signals(raw, ha20, st60, LENGTH, FACTOR)
    _, days = rr.rth_calendar(raw)
    split_index = max(1, min(len(days) - 1, math.floor(0.70 * len(days))))
    split_day = days[split_index]
    train_start, later_start, final_day = days[0], split_day, days[-1]

    variants: list[tuple[str, int | None]] = [("bracket_only", None)]
    variants.extend((f"max_hold_{n}m", n) for n in MAX_HOLD_MINUTES)
    all_trades: dict[str, list[rr.Trade]] = {}
    rows = []
    for name, max_hold in variants:
        trades = rr.simulate(
            raw, signals, st_context, TARGET, RISK_CAP, GATES,
            slippage_ticks=2, point_value=20.0, commission_per_side=2.5,
            cooldown_minutes=COOLDOWN_MINUTES,
            max_hold_minutes=max_hold,
        )
        all_trades[name] = trades
        full = grid.metric(trades, None, None, days)
        train = grid.metric(trades, train_start, later_start, days)
        later = grid.metric(trades, later_start, None, days)
        holds = [(t.exit_ts - t.entry_ts) / 60 for t in trades]
        rows.append({
            "variant": name,
            "max_hold_minutes": max_hold,
            "full": grid.compact(full),
            "train": grid.compact(train),
            "later": grid.compact(later),
            "full_exit_reasons": full.get("exit_reasons", {}),
            "train_exit_reasons": train.get("exit_reasons", {}),
            "later_exit_reasons": later.get("exit_reasons", {}),
            "median_actual_hold_minutes": sorted(holds)[len(holds) // 2] if holds else None,
            "max_actual_hold_minutes": max(holds) if holds else None,
        })

    baseline = rows[0]["full"]
    if baseline["trades"] != 16 or baseline["wins"] != 15:
        raise AssertionError(f"locked baseline parity failed: {baseline}")
    if abs((baseline["profit_factor"] or 0.0) - 16.929) > 0.002:
        raise AssertionError(f"locked baseline PF parity failed: {baseline}")

    source_map = {
        "nq_1m": {**raw_info, "sha256": sha256(grid.RAW_PATH)},
        "native_20m_ha": {**ha20_info, "sha256": sha256(grid.HA20_PATH)},
        "native_60m_standard": {**st60_info, "sha256": sha256(grid.ST60_PATH)},
    }
    result = {
        "status": "development_ablation_only_not_a_fde_strategy_replication",
        "source": source_map,
        "split": {
            "method": "chronological 70/30 split over observed ET RTH dates",
            "train_first": train_start.isoformat(),
            "later_first": later_start.isoformat(),
            "last": final_day.isoformat(),
            "rth_sessions": len(days),
        },
        "locked_profile": {
            "1m_supertrend_atr_length": LENGTH,
            "1m_supertrend_factor": FACTOR,
            "confirmed_20m_ha_gate": True,
            "target_points": TARGET,
            "initial_risk_cap_points": RISK_CAP,
            "entry_cooldown_minutes": COOLDOWN_MINUTES,
            "slippage_ticks_per_market_side": 2,
            "commission_usd_per_side": 2.5,
            "point_value_usd_per_point": 20.0,
        },
        "time_exit_definition": (
            "At the first available 1m open whose timestamp is at least the configured hold duration after entry, "
            "close at market with 2 ticks adverse slippage. On that boundary open, a stop gap fills from the worse "
            "open and a target gap fills only at its limit; subsequent intrabar extremes are ignored. A timed exit "
            "suppresses a same-open reversal."
        ),
        "source_interpretation": (
            "F4DE's public site says time-based stops are superior to price-based stops but gives no duration or "
            "exact rule. This is a simple time-limit proxy only, not a faithful method port."
        ),
        "results": rows,
        "trades": {
            name: [
                {
                    "direction": "long" if t.direction > 0 else "short",
                    "entry_ts_utc": t.entry_ts,
                    "entry_price": t.entry_price,
                    "exit_ts_utc": t.exit_ts,
                    "exit_price": t.exit_price,
                    "net_usd": t.pnl,
                    "exit_reason": t.exit_reason,
                    "hold_minutes": (t.exit_ts - t.entry_ts) / 60,
                }
                for t in trades
            ]
            for name, trades in all_trades.items()
        },
    }
    JSON_PATH.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")

    fields = ("variant", "direction", "entry_ts_utc", "entry_price", "exit_ts_utc",
              "exit_price", "net_usd", "exit_reason", "hold_minutes")
    with CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for name, trades in all_trades.items():
            for t in trades:
                writer.writerow({
                    "variant": name,
                    "direction": "long" if t.direction > 0 else "short",
                    "entry_ts_utc": t.entry_ts,
                    "entry_price": f"{t.entry_price:.2f}",
                    "exit_ts_utc": t.exit_ts,
                    "exit_price": f"{t.exit_price:.2f}",
                    "net_usd": f"{t.pnl:.2f}",
                    "exit_reason": t.exit_reason,
                    "hold_minutes": f"{(t.exit_ts - t.entry_ts) / 60:.2f}",
                })

    print(json.dumps({"json": str(JSON_PATH), "csv": str(CSV_PATH), "results": rows}, indent=2))


if __name__ == "__main__":
    main()
