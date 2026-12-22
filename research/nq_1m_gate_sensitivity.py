"""Cross-source check of confirmed HTF Supertrend gates on regular NQ 1m OHLC.

Base Supertrend and brackets are fixed. The listed gates are reported as a
small sensitivity family; the Yahoo sample is not used to select a winner.
"""
from __future__ import annotations

import bisect
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import nq_1m_supertrend_ride_research as rr

ROOT = Path("/workspace")
USER_1M = ROOT / "user_nq_chart_exports/NQ1!_1_3.csv"
USER_20M_HA = ROOT / "user_nq_chart_exports/NQ1!_9.csv"
USER_60M_STANDARD = ROOT / "user_nq_chart_exports/NQ1!_60.csv"
YAHOO_1M = ROOT / "nq_yahoo_NQF_1m_2026-12-14_to_latest.csv"
OUTPUT = ROOT / "nq_1m_20mha_60m_gate_sensitivity_2026-12-22.json"

ATR_LENGTH = 14
FACTOR = 3.5
TARGET_POINTS = (13.0, 20.0)
RISK_CAPS = (60.0, 80.0)
COOLDOWN = 360
GATES = {
    "20mHA": (20,),
    "20mHA+60mStandard": (20, 60),
    "10mHA+20mHA": (10, 20),
    "10mHA+20mHA+60mStandard": (10, 20, 60),
}


def aggregate_utc(raw: list[rr.Bar], minutes: int) -> list[rr.Bar]:
    span = minutes * 60
    groups: dict[int, list[rr.Bar]] = defaultdict(list)
    for bar in raw:
        groups[(bar.ts // span) * span].append(bar)
    return [rr.Bar(ts, group[0].o, max(b.h for b in group),
                   min(b.l for b in group), group[-1].c)
            for ts, group in sorted(groups.items())]


def source_meta(path: Path) -> dict[str, Any]:
    bars, info = rr.load_bars(path)
    return {**info, "path": str(path), "rows": len(bars),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def map_dir(raw: list[rr.Bar], htf: list[rr.Bar], minutes: int,
            ha: bool) -> list[int | None]:
    bars = rr.heikin_ashi_bars(htf) if ha else htf
    dirs, _ = rr.supertrend(bars, ATR_LENGTH, FACTOR)
    ends = [b.ts + minutes * 60 for b in bars]
    mapped = []
    for b in raw:
        idx = bisect.bisect_right(ends, b.ts) - 1
        mapped.append(dirs[idx] if idx >= 0 else None)
    return mapped


def build(raw: list[rr.Bar], native20ha: list[rr.Bar] | None,
          native60: list[rr.Bar] | None) -> tuple[dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], dict[str, int]]:
    d1, line1 = rr.supertrend(raw, ATR_LENGTH, FACTOR)
    tf10 = rr.heikin_ashi_bars(aggregate_utc(raw, 10))
    tf20ha = native20ha if native20ha is not None else rr.heikin_ashi_bars(aggregate_utc(raw, 20))
    tf60 = native60 if native60 is not None else aggregate_utc(raw, 60)
    d10 = map_dir(raw, tf10, 10, ha=False)
    d20 = map_dir(raw, tf20ha, 20, ha=False)
    d60 = map_dir(raw, tf60, 60, ha=False)
    states = {10: d10, 20: d20, 60: d60}
    signals: dict[int, rr.Signal] = {}
    context = {bar.ts: (d1[i], line1[i]) for i, bar in enumerate(raw)}
    for i in range(1, len(raw)):
        if d1[i] is None or d1[i - 1] is None or line1[i] is None or d1[i] == d1[i - 1]:
            continue
        signals[raw[i].ts] = rr.Signal(raw[i].ts, int(d1[i]), float(line1[i]),
                                        tuple((tf, states[tf][i]) for tf in (10, 20, 60)))
    diag = {"1m_ready": sum(x is not None for x in d1),
            "10m_ha_ready_at_1m_open": sum(x is not None for x in d10),
            "20m_ha_ready_at_1m_open": sum(x is not None for x in d20),
            "60m_standard_ready_at_1m_open": sum(x is not None for x in d60),
            "1m_flips": len(signals)}
    return signals, context, diag


def wilson(wins: int, n: int) -> list[float] | None:
    if n == 0:
        return None
    z = 1.959963984540054
    p = wins / n
    z2 = z * z
    den = 1 + z2 / n
    center = (p + z2 / (2 * n)) / den
    half = z * ((p * (1 - p) + z2 / (4 * n)) / n) ** 0.5 / den
    return [round(100 * (center - half), 2), round(100 * (center + half), 2)]


def metric(trades: list[rr.Trade], days: list[date], start: date | None,
           end: date | None) -> dict[str, Any]:
    chosen = [t for t in trades
              if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
              and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    active_days = [d for d in days
                   if (start is None or d >= start) and (end is None or d < end)]
    out = rr.metrics(chosen, None, None, active_days)
    out["trade_count"] = out["trades"]
    out["wilson_95_pct"] = wilson(out["wins"], out["trade_count"])
    out["trades_per_5_sessions"] = out["trade_count"] * 5 / len(active_days) if active_days else None
    out["trades_by_entry_day_et"] = dict(sorted(Counter(
        rr.et_datetime(t.entry_ts).date().isoformat() for t in chosen).items()))
    out["trade_rows"] = [
        {"side": "long" if t.direction > 0 else "short",
         "entry_et": rr.et_datetime(t.entry_ts).isoformat(),
         "exit_et": rr.et_datetime(t.exit_ts).isoformat(),
         "entry_price": t.entry_price, "exit_price": t.exit_price,
         "exit_reason": t.exit_reason, "net_usd": t.pnl, "win": t.pnl > 0}
        for t in chosen
    ]
    return out


def run_source(name: str, path1: Path, path20: Path | None,
               path60: Path | None, split: bool) -> dict[str, Any]:
    raw, _ = rr.load_bars(path1)
    native20 = rr.load_bars(path20)[0] if path20 else None
    native60 = rr.load_bars(path60)[0] if path60 else None
    signals, context, diag = build(raw, native20, native60)
    _, days = rr.rth_calendar(raw)
    split_i = max(1, min(len(days)-1, int(len(days)*0.70))) if split and len(days) > 1 else None
    split_day = days[split_i] if split_i is not None else None
    rows = []
    for gate_name, gate in GATES.items():
        for tp in TARGET_POINTS:
            for risk in RISK_CAPS:
                trades = rr.simulate(raw, signals, context, tp, risk, gate,
                                     slippage_ticks=2, point_value=20,
                                     commission_per_side=2.5,
                                     cooldown_minutes=COOLDOWN)
                row: dict[str, Any] = {"gate": gate_name, "target_points": tp,
                                       "risk_cap_points": risk,
                                       "cooldown_minutes": COOLDOWN,
                                       "all": metric(trades, days, None, None)}
                if split_i is not None and split_day is not None:
                    row["train"] = metric(trades, days, days[0], split_day)
                    row["holdout"] = metric(trades, days, split_day, None)
                rows.append(row)
    meta = {"1m": source_meta(path1),
            "20m_ha": source_meta(path20) if path20 else {"derived_from": "1m standard OHLC"},
            "60m_standard": source_meta(path60) if path60 else {"derived_from": "1m standard OHLC"}}
    return {"name": name, "sources": meta,
            "rth_sessions_et": [d.isoformat() for d in days],
            "session_count": len(days), "diagnostics": diag,
            "development_split": ({"train_sessions": split_i,
                                   "holdout_sessions": len(days)-split_i,
                                   "holdout_first_et": split_day.isoformat(),
                                   "warning": "User September tape was reused in parameter screening."}
                                  if split_i is not None and split_day else None),
            "results": rows}


def main() -> None:
    result = {
        "status": "fixed_entry_parameter_cross_source_gate_sensitivity",
        "fixed_settings": {"1m_supertrend_atr": ATR_LENGTH, "factor": FACTOR,
                           "cooldown_minutes": COOLDOWN,
                           "costs": {"contracts": 1, "point_value_usd": 20,
                                     "commission_usd_per_side": 2.5,
                                     "market_slippage_ticks_per_side": 2}},
        "gate_sets": {k: v for k, v in GATES.items()},
        "targets_pts": TARGET_POINTS, "risk_caps_pts": RISK_CAPS,
        "selection_policy": "All rows are reported. No setting is selected from the recent Yahoo sample.",
        "sources": [run_source("user_NQ1_continuous_1m", USER_1M, USER_20M_HA,
                               USER_60M_STANDARD, split=True),
                    run_source("Yahoo_NQF_recent_1m", YAHOO_1M, None, None, split=False)],
        "limits": [
            "The user tape is 16 RTH sessions and the 11/5 split was reused in previous screening.",
            "Yahoo is a separate six-session recent source; its continuous contract construction is unverified.",
            "Yahoo 10m/20m/60m bars are reconstructed from its short 1m window, so higher timeframe warmup is limited.",
            "Gate values are mapped only from completed bars; execution uses 1m OHLC with stop-first same-bar ambiguity.",
            "No row proves annual trade count, 92% long-run accuracy, PF 9, or top/bottom tick fills."
        ]
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for source in result["sources"]:
        print("\n" + source["name"])
        for r in source["results"]:
            m = r["all"]
            print(f"{r['gate']:<26} TP{r['target_points']:g} cap{r['risk_cap_points']:g} "
                  f"{m['trade_count']:>3}t {m['win_rate_pct']:>5.1f}% "
                  f"PF={m['profit_factor']} net=${m['net_usd']:.0f} DD=${m['max_trade_close_drawdown_usd']:.0f}")
    print(f"\nOutput: {OUTPUT}")


if __name__ == "__main__":
    main()
