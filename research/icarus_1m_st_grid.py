"""4,800-combination parameter screen for the regular-OHLC NQ 1m ST ride.

Screen dimensions: 5 ATR lengths x 6 factors x 2 HTF gate choices x 5 target
values x 4 initial risk caps x 4 entry cooldowns. All exits use the same
causal 1m OHLC simulator and 2026-08-31..2026-09-21 observed RTH tape.
This is a short-sample development screen; the final five sessions are not an
untouched test after comparing these configurations.
"""
from __future__ import annotations

import bisect
import csv
import json
import sys
from pathlib import Path
from typing import Any

import nq_1m_supertrend_ride_research as rr

ROOT = Path("/workspace")
ONE = ROOT / "user_nq_chart_exports/NQ1!_1_3.csv"
HTF = ROOT / "user_nq_chart_exports/NQ1!_60.csv"
OUT_CSV = ROOT / "icarus_1m_st_grid_4800.csv"
OUT_JSON = ROOT / "icarus_1m_st_grid_4800_summary.json"
LENGTHS = (5, 7, 10, 14, 20)
FACTORS = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0)
GATES = ((), (60,))
TARGETS = (13.0, 15.0, 20.0, 25.0, 30.0)
RISK_CAPS = (40.0, 60.0, 80.0, 100.0)
COOLDOWNS = (0, 240, 360, 480)


def build_signals(raw: list[rr.Bar], htf_raw: list[rr.Bar], length: int,
                  factor: float) -> tuple[dict[int, rr.Signal], dict[int, tuple[int | None, float | None]]]:
    dirs, lines = rr.supertrend(raw, length, factor)
    hdirs, _ = rr.supertrend(htf_raw, length, factor)
    ends = [b.ts + 60 * 60 for b in htf_raw]
    htf_at_open: list[int | None] = []
    for bar in raw:
        index = bisect.bisect_right(ends, bar.ts) - 1
        htf_at_open.append(hdirs[index] if index >= 0 else None)
    context = {b.ts: (dirs[i], lines[i]) for i, b in enumerate(raw)}
    signals: dict[int, rr.Signal] = {}
    for i in range(1, len(raw)):
        if dirs[i] is None or dirs[i - 1] is None or lines[i] is None or dirs[i] == dirs[i - 1]:
            continue
        signals[raw[i].ts] = rr.Signal(raw[i].ts, int(dirs[i]), float(lines[i]),
                                       ((60, htf_at_open[i]),))
    return signals, context


def stats(trades: list[rr.Trade], start: Any, end: Any, session_days: list[Any]) -> dict[str, Any]:
    selected = [t for t in trades
                if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
                and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    days = [d for d in session_days if (start is None or d >= start)
            and (end is None or d < end)]
    m = rr.metrics(selected, None, None, days)
    m["trades_per_5_sessions"] = m["trades"] / len(days) * 5 if days else 0.0
    m["sessions"] = len(days)
    m["win_rate_wilson95_lower"] = wilson_lower(m["wins"], m["trades"])
    return m


def wilson_lower(wins: int, n: int, z: float = 1.959963984540054) -> float | None:
    if n <= 0:
        return None
    p = wins / n
    z2 = z * z
    return 100.0 * (p + z2 / (2 * n) - z * ((p * (1 - p) + z2 / (4 * n)) / n) ** 0.5) / (1 + z2 / n)


def spacing(trades: list[rr.Trade]) -> dict[str, Any]:
    by_day: dict[Any, list[int]] = {}
    for t in trades:
        by_day.setdefault(rr.et_datetime(t.entry_ts).date(), []).append(t.entry_ts)
    gaps = [(b - a) / 60 for xs in by_day.values() for a, b in zip(sorted(xs), sorted(xs)[1:])]
    return {"max_entries_per_day": max(map(len, by_day.values()), default=0),
            "min_same_day_gap_minutes": min(gaps) if gaps else None}


def compact(m: dict[str, Any]) -> dict[str, Any]:
    keys = ("sessions", "trades", "wins", "win_rate_pct", "win_rate_wilson95_lower",
            "trades_per_5_sessions", "profit_factor", "net_usd",
            "expectancy_usd_per_trade", "average_win_usd", "average_loss_usd",
            "max_trade_close_drawdown_usd")
    return {k: m.get(k) for k in keys}


def main() -> None:
    raw, source = rr.load_bars(ONE)
    htf_raw, htf_source = rr.load_bars(HTF)
    _, session_days = rr.rth_calendar(raw)
    split_index = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_date = session_days[split_index]
    first_date = session_days[0]
    print(f"source={len(raw)} bars sessions={len(session_days)} split={split_index}/{len(session_days)-split_index}", flush=True)
    rows: list[dict[str, Any]] = []
    i = 0
    for length in LENGTHS:
        for factor in FACTORS:
            signals, context = build_signals(raw, htf_raw, length, factor)
            for gate in GATES:
                for target in TARGETS:
                    for risk in RISK_CAPS:
                        for cooldown in COOLDOWNS:
                            trades = rr.simulate(raw, signals, context, target, risk, gate,
                                                 slippage_ticks=2, point_value=20.0,
                                                 commission_per_side=2.5,
                                                 cooldown_minutes=cooldown)
                            all_s = stats(trades, None, None, session_days)
                            train_s = stats(trades, first_date, split_date, session_days)
                            hold_s = stats(trades, split_date, None, session_days)
                            s_all = spacing(trades)
                            checks = {
                                "all_numeric": all_s["win_rate_pct"] >= 92 and all_s["trades_per_5_sessions"] >= 3 and all_s["profit_factor"] is not None and all_s["profit_factor"] >= 9,
                                "train_numeric": train_s["win_rate_pct"] >= 92 and train_s["trades_per_5_sessions"] >= 3 and train_s["profit_factor"] is not None and train_s["profit_factor"] >= 9,
                                "holdout_numeric": hold_s["win_rate_pct"] >= 92 and hold_s["trades_per_5_sessions"] >= 3 and hold_s["profit_factor"] is not None and hold_s["profit_factor"] >= 9,
                            }
                            row = {
                                "atr_length": length, "factor": factor,
                                "gate": "60m" if gate else "none", "target_points": target,
                                "risk_cap_points": risk, "cooldown_minutes": cooldown,
                                "all": all_s, "train": train_s, "holdout": hold_s,
                                "spacing": s_all, "checks": checks,
                            }
                            rows.append(row)
                            i += 1
            if i:
                print(f"completed {i}/4800 combos", flush=True)

    def flat(row: dict[str, Any]) -> dict[str, Any]:
        out = {k: row[k] for k in ("atr_length", "factor", "gate", "target_points", "risk_cap_points", "cooldown_minutes")}
        for label in ("all", "train", "holdout"):
            for key, value in compact(row[label]).items():
                out[f"{label}_{key}"] = value
        out.update({f"spacing_{k}": v for k, v in row["spacing"].items()})
        out.update(row["checks"])
        return out

    flat_rows = [flat(r) for r in rows]
    fieldnames = list(flat_rows[0])
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader(); w.writerows(flat_rows)
    eligible = [r for r in rows if r["train"]["trades"] >= 10 and r["holdout"]["trades"] >= 5]
    top_train = sorted(eligible, key=lambda r: (r["train"]["profit_factor"] or -1,
                                                 r["train"]["win_rate_pct"], r["train"]["net_usd"]), reverse=True)[:25]
    top_hold = sorted(eligible, key=lambda r: (r["holdout"]["profit_factor"] or -1,
                                                r["holdout"]["win_rate_pct"], r["holdout"]["net_usd"]), reverse=True)[:25]
    pass_both = [r for r in rows if all(r["checks"].values())]
    summary = {
        "status": "development_screen_only_not_independent_validation",
        "combinations": len(rows),
        "dimensions": {"lengths": LENGTHS, "factors": FACTORS, "gates": ["none", "60m standard"],
                       "target_points": TARGETS, "risk_cap_points": RISK_CAPS, "cooldown_minutes": COOLDOWNS},
        "source_1m": source, "source_60m": htf_source,
        "split": {"sessions": len(session_days), "train_sessions": split_index,
                  "holdout_sessions": len(session_days)-split_index,
                  "train_last_et": session_days[split_index-1].isoformat(),
                  "holdout_first_et": split_date.isoformat(), "holdout_last_et": session_days[-1].isoformat()},
        "costs": {"commission_per_side_usd": 2.5, "slippage_ticks_per_market_fill": 2,
                  "point_value_usd": 20, "target_floor_points": 13},
        "pass_all_train_holdout_numeric_count": len(pass_both),
        "all_train_holdout_numeric_examples": pass_both[:25],
        "top_by_train_pf_with_train_n10_holdout_n5": top_train,
        "top_by_holdout_pf_with_train_n10_holdout_n5": top_hold,
        "limitations": ["Every combination was inspected against the same five-session holdout; it is now a development set, not an untouched test.",
                        "The sample is only 16 observed RTH sessions and cannot establish annual trade pace, long-run accuracy, or stable Sharpe/Sortino/Calmar.",
                        "All runs use regular 1m OHLC and conservative stop-first ambiguity; no queue priority or exact tick fill is modeled."],
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({"combinations": len(rows), "pass_both": len(pass_both),
                      "top_train": [{"cfg": [r["atr_length"],r["factor"],r["gate"],r["target_points"],r["risk_cap_points"],r["cooldown_minutes"]], "train": compact(r["train"]), "holdout": compact(r["holdout"])} for r in top_train[:5]],
                      "top_holdout": [{"cfg": [r["atr_length"],r["factor"],r["gate"],r["target_points"],r["risk_cap_points"],r["cooldown_minutes"]], "train": compact(r["train"]), "holdout": compact(r["holdout"])} for r in top_hold[:5]],
                      "csv": str(OUT_CSV), "json": str(OUT_JSON)}, indent=2), flush=True)


if __name__ == "__main__":
    main()
