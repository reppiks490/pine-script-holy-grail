"""1m NQ Supertrend screen with the user's 10m/20m HA contexts.

Grid: 5 Supertrend lengths x 6 factors x 8 confirmed HTF gate sets x 5
target sizes x 4 risk caps x 3 entry gaps = 14,400 combinations. 10m HA bars
are built from the exact 1m standard OHLC tape; 20m HA and 60m standard
contexts use the user's native chart exports. The same length/factor pair is
applied to all requested timeframes, matching the Pine candidate's inputs.

This is a short-sample parameter screen, not an independent final validation.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import nq_1m_supertrend_ride_research as rr

ROOT = Path("/workspace")
RAW_PATH = ROOT / "user_nq_chart_exports/NQ1!_1_3.csv"
HA20_PATH = ROOT / "user_nq_chart_exports/NQ1!_9.csv"
ST60_PATH = ROOT / "user_nq_chart_exports/NQ1!_60.csv"
OUT_CSV = ROOT / "icarus_1m_st_mtf_grid_14400.csv"
OUT_JSON = ROOT / "icarus_1m_st_mtf_grid_14400_summary.json"
LENGTHS = (5, 7, 10, 14, 20)
FACTORS = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0)
GATES = ((), (10,), (20,), (10, 20), (60,), (10, 60), (20, 60), (10, 20, 60))
TARGETS = (13.0, 15.0, 20.0, 25.0, 30.0)
RISK_CAPS = (40.0, 60.0, 80.0, 100.0)
COOLDOWNS = (240, 360, 480)


def aggregate_utc(raw: list[rr.Bar], minutes: int) -> list[rr.Bar]:
    span = minutes * 60
    groups: dict[int, list[rr.Bar]] = defaultdict(list)
    for bar in raw:
        groups[(bar.ts // span) * span].append(bar)
    out = []
    for ts, group in sorted(groups.items()):
        out.append(rr.Bar(ts, group[0].o, max(b.h for b in group),
                          min(b.l for b in group), group[-1].c))
    return out


def map_context(raw: list[rr.Bar], context: list[rr.Bar], directions: list[int | None],
                minutes: int) -> list[int | None]:
    ends = [bar.ts + minutes * 60 for bar in context]
    return [directions[bisect.bisect_right(ends, bar.ts) - 1]
            if bisect.bisect_right(ends, bar.ts) > 0 else None for bar in raw]


def build_signals(raw: list[rr.Bar], ha20: list[rr.Bar], st60: list[rr.Bar],
                  length: int, factor: float) -> tuple[
                      dict[int, rr.Signal], dict[int, tuple[int | None, float | None]]]:
    d1, line1 = rr.supertrend(raw, length, factor)
    ha10 = rr.heikin_ashi_bars(aggregate_utc(raw, 10))
    d10, _ = rr.supertrend(ha10, length, factor)
    d20, _ = rr.supertrend(ha20, length, factor)
    d60, _ = rr.supertrend(st60, length, factor)
    c10 = map_context(raw, ha10, d10, 10)
    c20 = map_context(raw, ha20, d20, 20)
    c60 = map_context(raw, st60, d60, 60)
    signals: dict[int, rr.Signal] = {}
    context = {bar.ts: (d1[i], line1[i]) for i, bar in enumerate(raw)}
    for i in range(1, len(raw)):
        if d1[i] is None or d1[i - 1] is None or line1[i] is None or d1[i] == d1[i - 1]:
            continue
        states = ((10, c10[i]), (20, c20[i]), (60, c60[i]))
        signals[raw[i].ts] = rr.Signal(raw[i].ts, int(d1[i]), float(line1[i]), states)
    return signals, context


def source_info(path: Path) -> dict[str, Any]:
    bars, info = rr.load_bars(path)
    info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    info["rows"] = len(bars)
    return info


def wilson_lower(wins: int, n: int, z: float = 1.959963984540054) -> float | None:
    if n <= 0:
        return None
    p = wins / n
    z2 = z*z
    return 100 * (p + z2/(2*n) - z*((p*(1-p) + z2/(4*n))/n)**0.5)/(1+z2/n)


def metric(trades: list[rr.Trade], start: Any, end: Any, days: list[Any]) -> dict[str, Any]:
    selected = [t for t in trades
                if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
                and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    selected_days = [d for d in days if (start is None or d >= start) and (end is None or d < end)]
    result = rr.metrics(selected, None, None, selected_days)
    result["sessions"] = len(selected_days)
    result["trades_per_5_sessions"] = result["trades"] * 5.0 / len(selected_days) if selected_days else 0.0
    result["win_rate_wilson95_lower"] = wilson_lower(result["wins"], result["trades"])
    return result


def spacing(trades: list[rr.Trade]) -> dict[str, Any]:
    by_day: dict[Any, list[int]] = defaultdict(list)
    for t in trades:
        by_day[rr.et_datetime(t.entry_ts).date()].append(t.entry_ts)
    gaps = [(b-a)/60 for ts in by_day.values() for a,b in zip(sorted(ts),sorted(ts)[1:])]
    return {"max_entries_per_rth_day": max((len(v) for v in by_day.values()), default=0),
            "minimum_same_day_gap_minutes": min(gaps) if gaps else None}


def compact(m: dict[str, Any]) -> dict[str, Any]:
    keys = ("sessions", "trades", "wins", "win_rate_pct", "win_rate_wilson95_lower",
            "trades_per_5_sessions", "profit_factor", "net_usd", "expectancy_usd_per_trade",
            "average_win_usd", "average_loss_usd", "max_trade_close_drawdown_usd")
    return {k: m.get(k) for k in keys}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    raw, raw_info = rr.load_bars(RAW_PATH)
    ha20, _ = rr.load_bars(HA20_PATH)
    st60, _ = rr.load_bars(ST60_PATH)
    _, days = rr.rth_calendar(raw)
    split_i = max(1, min(len(days)-1, int(len(days)*0.70)))
    split_day = days[split_i]
    first_day = days[0]
    # Confirm the native 20m HA export agrees with an independently derived HA
    # series after the 1m file's initial 20m HA state has warmed up.
    std20 = aggregate_utc(raw, 20)
    derived20 = {b.ts: (h.o, h.h, h.l, h.c)
                 for b, h in zip(std20, rr.heikin_ashi_bars(std20))}
    last_1m_close = raw[-1].ts + 60
    terminal_incomplete = sum(1 for b in ha20 if b.ts in derived20 and b.ts + 20 * 60 > last_1m_close)
    overlaps = [(b.ts, (b.o,b.h,b.l,b.c), derived20[b.ts]) for b in ha20
                if b.ts in derived20 and b.ts + 20 * 60 <= last_1m_close]
    warm = overlaps[30:]
    parity = {"completed_overlapping_20m_bars": len(overlaps), "initial_state_bars_skipped": min(30,len(overlaps)),
              "exact_matches_after_warmup": sum(all(abs(a-b)<1e-7 for a,b in zip(native,derived)) for _,native,derived in warm),
              "compared_after_warmup": len(warm),
              "terminal_incomplete_20m_bars_excluded": terminal_incomplete,
              "interpretation": "20m HA is native exported history; after the 1m-derived HA warmup, it matches the resampled 1m reconstruction on the overlap."}
    print(f"source bars={len(raw)} sessions={len(days)} split={split_i}/{len(days)-split_i} 20mHA parity={parity['exact_matches_after_warmup']}/{parity['compared_after_warmup']}", flush=True)

    # This control must match the previously verified baseline before screening.
    control_signals, control_context = build_signals(raw, ha20, st60, 10, 3.0)
    baseline = rr.simulate(raw, control_signals, control_context, 13.0, 80.0, (60,),
                           slippage_ticks=2, point_value=20.0, commission_per_side=2.5,
                           cooldown_minutes=360)
    baseline_stats = rr.metrics(baseline, None, None, days)
    control = {k: baseline_stats[k] for k in ("trades", "wins", "win_rate_pct", "profit_factor", "net_usd", "max_trade_close_drawdown_usd")}
    expected = (18, 15, 83.33333333333333, 1.5676229508196722, 1385.0, 1890.0)
    observed = tuple(control[k] for k in ("trades", "wins", "win_rate_pct", "profit_factor", "net_usd", "max_trade_close_drawdown_usd"))
    if not (observed[0:2] == expected[0:2] and all(abs(a-b)<1e-7 for a,b in zip(observed[2:],expected[2:]))):
        raise AssertionError(f"Baseline parity failed: {control}")
    print("baseline parity verified:", json.dumps(control), flush=True)
    if args.validate_only:
        print(json.dumps({"20m_ha_parity": parity, "baseline": control}, indent=2))
        return

    rows: list[dict[str, Any]] = []
    finished = 0
    for length in LENGTHS:
        for factor in FACTORS:
            signals, context = build_signals(raw, ha20, st60, length, factor)
            for gate in GATES:
                gate_name = "+".join(f"{tf}mHA" if tf in (10,20) else "60mStd" for tf in gate) or "none"
                for target in TARGETS:
                    for risk in RISK_CAPS:
                        for cooldown in COOLDOWNS:
                            trades = rr.simulate(raw, signals, context, target, risk, gate,
                                                 slippage_ticks=2, point_value=20.0,
                                                 commission_per_side=2.5,
                                                 cooldown_minutes=cooldown)
                            a = metric(trades, None, None, days)
                            tr = metric(trades, first_day, split_day, days)
                            ho = metric(trades, split_day, None, days)
                            passes = {"all": a, "train": tr, "holdout": ho}
                            checks = {name: (m["win_rate_pct"] >= 92 and m["trades_per_5_sessions"] >= 3 and m["profit_factor"] is not None and m["profit_factor"] >= 9)
                                      for name,m in passes.items()}
                            rows.append({"atr_length":length,"factor":factor,"gate":gate_name,
                                         "gate_ids":"+".join(map(str,gate)) or "none",
                                         "target_points":target,"risk_cap_points":risk,
                                         "cooldown_minutes":cooldown,"all":a,"train":tr,"holdout":ho,
                                         "spacing":spacing(trades),"checks":checks})
                            finished += 1
            print(f"completed {finished}/14400", flush=True)

    def flat(r: dict[str,Any]) -> dict[str,Any]:
        out={k:r[k] for k in ("atr_length","factor","gate","gate_ids","target_points","risk_cap_points","cooldown_minutes")}
        for part in ("all","train","holdout"):
            out.update({f"{part}_{k}":v for k,v in compact(r[part]).items()})
        out.update({f"spacing_{k}":v for k,v in r["spacing"].items()})
        out.update({f"check_{k}":v for k,v in r["checks"].items()})
        return out
    flat_rows=[flat(r) for r in rows]
    with OUT_CSV.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(flat_rows[0]));w.writeheader();w.writerows(flat_rows)
    eligible=[r for r in rows if r["train"]["trades"]>=10 and r["holdout"]["trades"]>=5]
    top_train=sorted(eligible,key=lambda r:(r["train"]["profit_factor"] or -1,r["train"]["win_rate_pct"],r["train"]["net_usd"]),reverse=True)[:25]
    top_hold=sorted(eligible,key=lambda r:(r["holdout"]["profit_factor"] or -1,r["holdout"]["win_rate_pct"],r["holdout"]["net_usd"]),reverse=True)[:25]
    pass_all=[r for r in rows if all(r["checks"].values())]
    pass_counts={"all_sample":sum(r["checks"]["all"] for r in rows),
                 "train":sum(r["checks"]["train"] for r in rows),
                 "holdout":sum(r["checks"]["holdout"] for r in rows),
                 "all_sample_and_train":sum(r["checks"]["all"] and r["checks"]["train"] for r in rows),
                 "all_sample_and_holdout":sum(r["checks"]["all"] and r["checks"]["holdout"] for r in rows),
                 "all_train_holdout":len(pass_all)}
    top_all=sorted(eligible,key=lambda r:(r["all"]["profit_factor"] or -1,r["all"]["win_rate_pct"],r["all"]["net_usd"]),reverse=True)[:25]
    summary={
        "status":"development_screen_only_holdout_reused",
        "combinations":len(rows),
        "grid":{"lengths":LENGTHS,"factors":FACTORS,"gates":["none","10mHA","20mHA","10mHA+20mHA","60mStd","10mHA+60mStd","20mHA+60mStd","10mHA+20mHA+60mStd"],"target_points":TARGETS,"risk_cap_points":RISK_CAPS,"cooldown_minutes":COOLDOWNS},
        "sources":{"1m_standard":raw_info,"20m_heikin_ashi":source_info(HA20_PATH),"60m_standard":source_info(ST60_PATH)},
        "context_parity":parity,
        "baseline_parity":control,
        "split":{"sessions":len(days),"train_sessions":split_i,"holdout_sessions":len(days)-split_i,"train_last":days[split_i-1].isoformat(),"holdout_first":split_day.isoformat(),"holdout_last":days[-1].isoformat()},
        "costs":{"commission_per_side_usd":2.5,"slippage_ticks_per_market_fill":2,"nq_point_value_usd":20,"target_floor_points":13},
        "pass_counts":pass_counts,
        "pass_all_train_holdout_count":len(pass_all),
        "top_all_sample_pf_n10_holdout_n5":[{"config":{k:r[k] for k in ("atr_length","factor","gate","target_points","risk_cap_points","cooldown_minutes")},"all":compact(r["all"]),"train":compact(r["train"]),"holdout":compact(r["holdout"])} for r in top_all],
        "top_train_pf_n10_holdout_n5":[{"config":{k:r[k] for k in ("atr_length","factor","gate","target_points","risk_cap_points","cooldown_minutes")},"all":compact(r["all"]),"train":compact(r["train"]),"holdout":compact(r["holdout"])} for r in top_train],
        "top_holdout_pf_n10_holdout_n5":[{"config":{k:r[k] for k in ("atr_length","factor","gate","target_points","risk_cap_points","cooldown_minutes")},"all":compact(r["all"]),"train":compact(r["train"]),"holdout":compact(r["holdout"])} for r in top_hold],
        "limitations":["The 16-session 1m export is short; no result establishes 160-200 annual trades or a long-run accuracy/PF.","Every grid row was compared on the same five-session later slice; it is now development data, not an untouched final test.","10m HA is derived from the user's 1m standard export because no native 10m time-bar export exists in the accessible chart archive.","The 20m HA and 60m standard contexts use native exported history and previous-completed-bar mapping; actual Pine merge timing and fills still need TradingView validation.","No exact top/bottom tick or queue-fill claim is supported by these data."]
    }
    OUT_JSON.write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"combinations":len(rows),"pass_all":len(pass_all),"csv":str(OUT_CSV),"json":str(OUT_JSON),"top_train":summary["top_train_pf_n10_holdout_n5"][:3],"top_holdout":summary["top_holdout_pf_n10_holdout_n5"][:3]},indent=2),flush=True)


if __name__ == "__main__":
    main()
