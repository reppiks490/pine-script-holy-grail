"""Fixed ST14 / 20m-HA lead with smaller bracket caps across both 1m tapes.

The settings are reported as a small predeclared sensitivity set; no settings
are selected from the short Yahoo sample as a winner.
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
YAHOO_1M = ROOT / "nq_yahoo_NQF_1m_2026-12-14_to_latest.csv"
OUTPUT = ROOT / "nq_1m_20mha_cap_sensitivity_2026-12-22.json"
ATR_LENGTH = 14
FACTOR = 3.5
COOLDOWN_MINUTES = 360
TARGETS = (13.0, 20.0)
RISK_CAPS = (20.0, 30.0, 40.0, 60.0, 80.0)


def aggregate_utc(raw: list[rr.Bar], minutes: int) -> list[rr.Bar]:
    span = minutes * 60
    groups: dict[int, list[rr.Bar]] = defaultdict(list)
    for bar in raw:
        groups[(bar.ts // span) * span].append(bar)
    return [rr.Bar(ts, group[0].o, max(b.h for b in group),
                   min(b.l for b in group), group[-1].c)
            for ts, group in sorted(groups.items())]


def build_signals(raw: list[rr.Bar], ha20: list[rr.Bar]) -> tuple[
        dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], dict[str, int]]:
    d1, line1 = rr.supertrend(raw, ATR_LENGTH, FACTOR)
    d20, _ = rr.supertrend(ha20, ATR_LENGTH, FACTOR)
    ends = [bar.ts + 20 * 60 for bar in ha20]
    htf = []
    for bar in raw:
        j = bisect.bisect_right(ends, bar.ts) - 1
        htf.append(d20[j] if j >= 0 else None)
    signals: dict[int, rr.Signal] = {}
    context = {bar.ts: (d1[i], line1[i]) for i, bar in enumerate(raw)}
    for i in range(1, len(raw)):
        if d1[i] is None or d1[i - 1] is None or line1[i] is None or d1[i] == d1[i - 1]:
            continue
        signals[raw[i].ts] = rr.Signal(raw[i].ts, int(d1[i]), float(line1[i]),
                                        ((20, htf[i]),))
    return signals, context, {"1m_ready": sum(d is not None for d in d1),
                              "20m_ha_ready_at_1m_open": sum(d is not None for d in htf),
                              "1m_flips": len(signals)}


def wilson_95(wins: int, n: int) -> list[float] | None:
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
    selected = [t for t in trades
                if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
                and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    scoped_days = [d for d in days
                   if (start is None or d >= start) and (end is None or d < end)]
    out = rr.metrics(selected, None, None, scoped_days)
    out["trades_per_5_sessions"] = len(selected) * 5 / len(scoped_days) if scoped_days else None
    out["wilson_95_pct"] = wilson_95(out["wins"], out["trades"])
    day_counts = Counter(rr.et_datetime(t.entry_ts).date().isoformat() for t in selected)
    out["trades_by_entry_day_et"] = dict(sorted(day_counts.items()))
    out["trade_count"] = out["trades"]
    out["trade_rows"] = [
        {"side": "long" if t.direction > 0 else "short",
         "entry_et": rr.et_datetime(t.entry_ts).isoformat(),
         "exit_et": rr.et_datetime(t.exit_ts).isoformat(),
         "entry_price": t.entry_price, "exit_price": t.exit_price,
         "exit_reason": t.exit_reason, "net_usd": t.pnl, "win": t.pnl > 0}
        for t in selected
    ]
    return out


def source_meta(path: Path) -> dict[str, Any]:
    bars, info = rr.load_bars(path)
    return {**info, "path": str(path), "rows": len(bars),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def study_source(name: str, one_path: Path, htf_path: Path | None,
                 split: bool = False) -> dict[str, Any]:
    raw, raw_info = rr.load_bars(one_path)
    if htf_path is None:
        ha20 = rr.heikin_ashi_bars(aggregate_utc(raw, 20))
        htf_source = {"method": "20m OHLC aggregated from this 1m tape, then converted to HA",
                      "sha256": None}
    else:
        ha20, htf_source = rr.load_bars(htf_path)
        htf_source = {**htf_source, "path": str(htf_path), "rows": len(ha20),
                      "sha256": hashlib.sha256(htf_path.read_bytes()).hexdigest()}
    signals, context, diagnostics = build_signals(raw, ha20)
    _, days = rr.rth_calendar(raw)
    split_index = max(1, min(len(days) - 1, int(len(days) * 0.70))) if split and len(days) > 1 else None
    split_day = days[split_index] if split_index is not None and split_index < len(days) else None
    rows = []
    for tp in TARGETS:
        for risk in RISK_CAPS:
            trades = rr.simulate(raw, signals, context, tp, risk, (20,),
                                 slippage_ticks=2, point_value=20,
                                 commission_per_side=2.5,
                                 cooldown_minutes=COOLDOWN_MINUTES)
            row: dict[str, Any] = {"target_points": tp, "risk_cap_points": risk,
                                   "cooldown_minutes": COOLDOWN_MINUTES,
                                   "all": metric(trades, days, None, None)}
            if split_index is not None and split_day is not None:
                row["train"] = metric(trades, days, days[0], split_day)
                row["holdout"] = metric(trades, days, split_day, None)
            rows.append(row)
    return {"name": name, "source": {"1m": source_meta(one_path), "20m_ha": htf_source},
            "rth_sessions_et": [d.isoformat() for d in days],
            "session_count": len(days),
            "development_split": ({"train_sessions": split_index,
                                   "holdout_sessions": len(days) - split_index,
                                   "holdout_first_et": split_day.isoformat(),
                                   "warning": "This split was reused in previous parameter screening."}
                                  if split_index is not None and split_day is not None else None),
            "diagnostics": diagnostics, "results": rows}


def main() -> None:
    result = {
        "status": "fixed_profile_risk_sensitivity; not an untouched optimization result",
        "profile": {"base_supertrend_atr": ATR_LENGTH, "factor": FACTOR,
                    "confirmed_gate": "20m Heikin Ashi Supertrend direction",
                    "entry": "regular 1m confirmed flip, next available RTH open",
                    "cooldown_minutes": COOLDOWN_MINUTES,
                    "costs": {"contracts": 1, "point_value_usd": 20,
                              "commission_usd_per_side": 2.5,
                              "market_slippage_ticks_per_side": 2}},
        "settings_grid": {"targets_pts": TARGETS, "risk_caps_pts": RISK_CAPS,
                          "total_combinations_per_source": len(TARGETS) * len(RISK_CAPS),
                          "selection": "All rows are retained; no parameter is selected as a universal best."},
        "sources": [study_source("user_NQ1_continuous_1m", USER_1M, USER_20M_HA, split=True),
                    study_source("Yahoo_NQF_recent_1m", YAHOO_1M, None)],
        "interpretation": [
            "The 14/3.5/20mHA entry profile is frozen from the prior 14,400-row screen; only target and initial-risk caps vary here.",
            "The user's 16-session 1m tape and its 5-session holdout were already used during development; they are not a final validation set.",
            "The six-session Yahoo tape is a separate short source sample, not a continuous extension of NQ1!.",
            "One 1m bar can touch both target and stop; replay resolves that case stop-first and cannot infer exact tick ordering.",
            "Metrics are for one NQ contract with stated costs; they are not live fills, account returns, or a guarantee."
        ]
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for source in result["sources"]:
        print("\n" + source["name"])
        for r in source["results"]:
            m = r["all"]
            print(f"TP{r['target_points']:g} risk{r['risk_cap_points']:g}: "
                  f"{m['trade_count']} trades {m['win_rate_pct']:.1f}% "
                  f"PF {m['profit_factor']} net ${m['net_usd']:.0f} DD ${m['max_trade_close_drawdown_usd']:.0f}")
            if "train" in r:
                tr, ho = r["train"], r["holdout"]
                print(f"  train {tr['trade_count']} trades {tr['win_rate_pct']:.1f}% PF {tr['profit_factor']}; "
                      f"holdout {ho['trade_count']} trades {ho['win_rate_pct']:.1f}% PF {ho['profit_factor']}")
    print(f"\nOutput: {OUTPUT}")


if __name__ == "__main__":
    main()
