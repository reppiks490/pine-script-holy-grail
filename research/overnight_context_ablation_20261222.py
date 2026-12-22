"""Small pre-specified overnight-context ablation for the 1m NQ screen lead.

Base: 1m Supertrend(ATR 14, factor 3.5), confirmed 20m Heikin-Ashi ST gate,
TP 20 points, risk cap 80 points, 360-minute spacing. Trades use regular 1m
OHLC, one NQ contract, $2.50/side, and two ticks adverse market-side slippage.
This script uses the local archived NQ exports and does not modify them.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import icarus_1m_st_mtf_grid as grid
import nq_1m_supertrend_ride_research as rr

ROOT = Path("/workspace")
RAW_PATH = ROOT / "user_nq_chart_exports/NQ1!_1_3.csv"
HA20_PATH = ROOT / "user_nq_chart_exports/NQ1!_9.csv"
ST60_PATH = ROOT / "user_nq_chart_exports/NQ1!_60.csv"
OUT_JSON = ROOT / "overnight_context_ablation_20261222.json"
OUT_MD = ROOT / "overnight_context_ablation_20261222.md"
ET = ZoneInfo("America/New_York")
TARGET = 20.0
RISK = 80.0
COOLDOWN = 360
SLIPPAGE_TICKS = 2
POINT_VALUE = 20.0
COMMISSION_SIDE = 2.50
EXTRA_GATE_ID = -1

VARIANTS = (
    ("base_20m_ha_only", None),
    ("globex_net_direction_agrees", "globex_direction"),
    ("0830_close_side_of_globex_midpoint_agrees", "globex_midpoint_side"),
    ("rth_0930_open_gap_from_0830_agrees", "rth_gap_direction"),
    ("rth_0930_open_breakout_of_globex_range_agrees", "rth_open_breakout"),
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def et_dt(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(ET)


def sign(x: float, eps: float = 1e-9) -> int:
    return 1 if x > eps else -1 if x < -eps else 0


def overnight_context(raw: list[rr.Bar], session_days: list[date]) -> dict[date, dict]:
    """Compute each session's complete prior Globex state through 08:30 ET."""
    by_day: dict[date, list[rr.Bar]] = defaultdict(list)
    for bar in raw:
        local = et_dt(bar.ts)
        if local.hour >= 18:
            session_day = local.date() + timedelta(days=1)
        elif local.hour < 8 or (local.hour == 8 and local.minute < 30):
            session_day = local.date()
        else:
            continue
        by_day[session_day].append(bar)

    rth_open_by_day: dict[date, rr.Bar] = {}
    for bar in raw:
        local = et_dt(bar.ts)
        if local.hour == 9 and local.minute == 30:
            rth_open_by_day[local.date()] = bar

    out: dict[date, dict] = {}
    for day in session_days:
        bars = sorted(by_day.get(day, ()), key=lambda b: b.ts)
        # A complete Globex observation needs the regular 18:00 ET start and a
        # final 1m bar ending at 08:30 ET; otherwise leave its features NA.
        start_ts = int(datetime.combine(day - timedelta(days=1), time(18, 0), ET).timestamp())
        end_ts = int(datetime.combine(day, time(8, 30), ET).timestamp())
        bars = [b for b in bars if start_ts <= b.ts and b.ts + 60 <= end_ts]
        first = bars[0] if bars and bars[0].ts == start_ts else None
        final = bars[-1] if bars and bars[-1].ts + 60 == end_ts else None
        rth_open = rth_open_by_day.get(day)
        item = {
            "session_date_et": day.isoformat(),
            "globex_bars": len(bars),
            "globex_start_open": first.o if first else None,
            "globex_0830_close": final.c if final else None,
            "globex_high": max((b.h for b in bars), default=None),
            "globex_low": min((b.l for b in bars), default=None),
            "rth_0930_open": rth_open.o if rth_open else None,
            "rth_open_bar_ts_utc": datetime.fromtimestamp(rth_open.ts, timezone.utc).isoformat() if rth_open else None,
        }
        if first and final:
            high = float(item["globex_high"])
            low = float(item["globex_low"])
            close0830 = final.c
            item["globex_direction"] = sign(close0830 - first.o)
            item["globex_midpoint_side"] = sign(close0830 - (high + low) / 2.0)
            item["globex_range_points"] = high - low
            if rth_open:
                item["rth_gap_direction"] = sign(rth_open.o - close0830)
                item["rth_open_breakout"] = (1 if rth_open.o > high else -1 if rth_open.o < low else 0)
            else:
                item["rth_gap_direction"] = None
                item["rth_open_breakout"] = None
        else:
            for key in ("globex_direction", "globex_midpoint_side", "globex_range_points",
                        "rth_gap_direction", "rth_open_breakout"):
                item[key] = None
        out[day] = item
    return out


def wilson(wins: int, n: int, z: float = 1.959963984540054) -> list[float] | None:
    if n <= 0:
        return None
    p = wins / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    half = z * ((p * (1.0 - p) / n + z * z / (4.0 * n * n)) ** 0.5) / den
    return [round(100 * (center - half), 4), round(100 * (center + half), 4)]


def metric(trades: list[rr.Trade], days: list[date], start: date | None,
           end: date | None) -> dict:
    selected = [t for t in trades
                if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
                and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    active_days = [d for d in days if (start is None or d >= start) and (end is None or d < end)]
    result = rr.metrics(selected, None, None, active_days)
    result["win_rate_wilson95_pct"] = wilson(result["wins"], result["trades"])
    result["trades_per_5_sessions"] = result["trades"] * 5.0 / len(active_days) if active_days else 0.0
    return result


def context_gate_signals(signals: dict[int, rr.Signal], contexts: dict[date, dict],
                         feature: str | None) -> tuple[dict[int, rr.Signal], dict[str, int]]:
    out: dict[int, rr.Signal] = {}
    counts = Counter()
    for ts, signal in signals.items():
        if feature is None:
            out[ts] = rr.Signal(signal.ts, signal.direction, signal.st_line, signal.htf)
            continue
        local = rr.et_datetime(ts)
        day = local.date()
        relevant_rth_flip = time(9, 29) <= local.time().replace(tzinfo=None) < time(16, 0)
        value = contexts.get(day, {}).get(feature)
        # RTH-open-derived values are known only after the 09:30 open. The
        # 09:29 signal can enter at 09:30, so it is deliberately not allowed
        # through a gate that depends on that very opening print.
        if feature in ("rth_gap_direction", "rth_open_breakout") and local.time().replace(tzinfo=None) < time(9, 30):
            value = None
        okay = value is not None and value != 0 and int(value) == signal.direction
        states = (*signal.htf, (EXTRA_GATE_ID, signal.direction if okay else -signal.direction))
        out[ts] = rr.Signal(signal.ts, signal.direction, signal.st_line, states)
        base_qualified = relevant_rth_flip and dict(signal.htf).get(20) == signal.direction
        if base_qualified:
            counts["base_20m_ha_qualified"] += 1
            if okay:
                counts["overnight_filter_qualified"] += 1
        if base_qualified and value is None:
            counts["feature_unavailable"] += 1
        elif base_qualified and value == 0:
            counts["feature_neutral"] += 1
    return out, dict(counts)


def summarize_loso(raw: list[rr.Bar], signals: dict[int, rr.Signal],
                   st_context: dict, days: list[date], gates: tuple[int, ...]) -> dict:
    folds = []
    for held_out in days:
        active_days = set(days) - {held_out}
        trades = rr.simulate(raw, signals, st_context, TARGET, RISK, gates,
                             slippage_ticks=SLIPPAGE_TICKS, point_value=POINT_VALUE,
                             commission_per_side=COMMISSION_SIDE,
                             cooldown_minutes=COOLDOWN, active_session_days=active_days)
        row = metric(trades, sorted(active_days), None, None)
        folds.append({"omitted_session_et": held_out.isoformat(), **row})

    def finite_range(key: str) -> dict:
        vals = [f[key] for f in folds if f.get(key) is not None]
        return {"defined_folds": len(vals), "min": min(vals) if vals else None,
                "median": sorted(vals)[len(vals) // 2] if vals else None,
                "max": max(vals) if vals else None}

    return {
        "type": "leave-one-session-out metric sensitivity; no parameters are fitted in folds",
        "folds": folds,
        "folds_count": len(folds),
        "all_but_one_session_summary": {
            "trades": finite_range("trades"),
            "win_rate_pct": finite_range("win_rate_pct"),
            "profit_factor": finite_range("profit_factor"),
            "net_usd": finite_range("net_usd"),
            "max_trade_close_drawdown_usd": finite_range("max_trade_close_drawdown_usd"),
        },
    }


def main() -> dict:
    raw, raw_source = rr.load_bars(RAW_PATH)
    ha20, ha20_source = rr.load_bars(HA20_PATH)
    st60, st60_source = rr.load_bars(ST60_PATH)
    for path, info in ((RAW_PATH, raw_source), (HA20_PATH, ha20_source), (ST60_PATH, st60_source)):
        info["sha256"] = sha(path)
    _, session_days = rr.rth_calendar(raw)
    split_idx = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_day = session_days[split_idx]
    first_day = session_days[0]
    base_signals, st_context = grid.build_signals(raw, ha20, st60, 14, 3.5)
    contexts = overnight_context(raw, session_days)
    complete_context_days = sum(contexts[d]["globex_direction"] is not None for d in session_days)

    results = []
    for name, feature in VARIANTS:
        gated_signals, qualification = context_gate_signals(base_signals, contexts, feature)
        gates = (20,) if feature is None else (20, EXTRA_GATE_ID)
        trades = rr.simulate(raw, gated_signals, st_context, TARGET, RISK, gates,
                             slippage_ticks=SLIPPAGE_TICKS, point_value=POINT_VALUE,
                             commission_per_side=COMMISSION_SIDE, cooldown_minutes=COOLDOWN)
        row = {
            "variant": name,
            "feature": feature,
            "eligible_flip_counts": qualification,
            "all": metric(trades, session_days, None, None),
            "train": metric(trades, session_days, first_day, split_day),
            "holdout": metric(trades, session_days, split_day, None),
            "trades_by_session": {},
            "max_entries_per_session": max(Counter(rr.et_datetime(t.entry_ts).date() for t in trades).values(), default=0),
            "loso": summarize_loso(raw, gated_signals, st_context, session_days, gates),
        }
        for day in session_days:
            day_trades = [t for t in trades if rr.et_datetime(t.entry_ts).date() == day]
            row["trades_by_session"][day.isoformat()] = {
                "trades": len(day_trades), "wins": sum(t.pnl > 0 for t in day_trades),
                "net_usd": round(sum(t.pnl for t in day_trades), 2),
            }
        if name == "base_20m_ha_only":
            expected = (16, 15, 93.75, 16.928571428571427, 5575.0, 350.0)
            got = (row["all"]["trades"], row["all"]["wins"], row["all"]["win_rate_pct"],
                   row["all"]["profit_factor"], row["all"]["net_usd"],
                   row["all"]["max_trade_close_drawdown_usd"])
            if got[0:2] != expected[0:2] or any(abs(float(a) - float(b)) > 1e-8 for a, b in zip(got[2:], expected[2:])):
                raise AssertionError(f"20m-HA lead baseline parity failed: {got}")
        results.append(row)

    return {
        "status": "small_predeclared_context_ablation_screen_only",
        "candidate": {
            "entry": "1m standard OHLC Supertrend(ATR 14, factor 3.5) flips; next RTH 1m open",
            "htf_gate": "native exported 20m Heikin-Ashi Supertrend(ATR 14, factor 3.5), previous completed bar mapped at signal bar open",
            "target_points": TARGET, "risk_cap_points": RISK, "cooldown_minutes": COOLDOWN,
            "costs": {"nq_contracts": 1, "point_value_usd_per_point": POINT_VALUE,
                      "commission_usd_per_side": COMMISSION_SIDE,
                      "adverse_slippage_ticks_per_market_fill": SLIPPAGE_TICKS},
            "execution": "regular 1m OHLC, target limit fill at target; stops and market exits pay 2 ticks adverse; stop assumed first if 1m OHLC touches both stop and target; close flat at last observed RTH bar",
        },
        "context_definitions": {
            "globex_direction": "sign(08:30 close - prior date 18:00 open)",
            "globex_midpoint_side": "sign(08:30 close - midpoint of high/low over prior 18:00–08:30 Globex bars)",
            "rth_gap_direction": "sign(09:30 RTH open - 08:30 Globex close); available for a signal at/after 09:30 only, so the 09:29 signal cannot qualify",
            "rth_open_breakout": "+1 if 09:30 RTH open is above Globex high, -1 if below Globex low, 0 otherwise; available for a signal at/after 09:30 only",
            "filter_rule": "Require the feature direction (+1/-1) to match the 1m signal direction, in addition to the existing 20m HA gate. Neutral or missing feature states block entry/reversal but do not block an opposite 1m flip from exiting an open trade.",
            "baseline": "Same candidate with 20m HA gate and no extra overnight feature.",
        },
        "sample": {
            "rth_sessions": len(session_days),
            "session_dates_et": [d.isoformat() for d in session_days],
            "train_sessions": split_idx, "train_last_et": session_days[split_idx - 1].isoformat(),
            "holdout_sessions": len(session_days) - split_idx,
            "holdout_first_et": split_day.isoformat(), "holdout_last_et": session_days[-1].isoformat(),
            "complete_globex_feature_sessions": complete_context_days,
            "globex_rule": "Require exact 18:00 ET starting bar and an exact 08:29 ET final bar (close at 08:30); no missing/open-ended overnight context is filled forward.",
        },
        "sources": {
            "nq_1m_regular": raw_source,
            "nq_20m_heikin_ashi": ha20_source,
            "nq_60m_standard_loaded_for_context_builder_but_not_gated": st60_source,
        },
        "daily_context": [contexts[d] for d in session_days],
        "results": results,
        "limitations": [
            "This is only 16 observed RTH sessions (11 train, 5 holdout); it cannot validate weekly or annual performance.",
            "The 14/3.5 + 20m-HA candidate came from a 14,400-setting screen that already used these five later sessions; this is a post-screen development ablation, not untouched validation.",
            "The tested filters are hand-chosen directional rules, not a broad search; any apparent improvement is vulnerable to selection bias and small-sample noise.",
            "Leave-one-session-out is pooled-metric sensitivity, not out-of-sample model training. Folds are highly overlapping and are not independent evidence.",
            "The 20m HA source is a chart export; TradingView request.security timing, Pine compilation, broker-emulator fills, queue priority, and tick extremes are not verified here.",
        ],
    }


def markdown(data: dict) -> str:
    lines = [
        "# Overnight context ablation — 1m NQ 20m-HA screen lead",
        "",
        "## Fixed candidate and method",
        "",
        "The base is 1m standard-OHLC Supertrend(ATR 14, factor 3.5), confirmed 20m Heikin-Ashi Supertrend gate, TP 20 points, risk cap 80 points, 360-minute spacing, one NQ contract, $2.50 per side, and two adverse ticks per market fill. Entries are next RTH 1m opens; exits use regular 1m OHLC with stop-first ambiguity and end-of-RTH flattening.",
        "",
        "Four filters were predeclared, each requiring its directional sign to match the entry signal: (1) Globex 18:00 open to 08:30 close direction; (2) 08:30 close above/below the midpoint of that Globex range; (3) 09:30 open gap from the 08:30 close; and (4) 09:30 open breaking above/below the Globex high/low. The RTH-open features are available only to signals at or after 09:30; the 09:29 signal cannot use the same opening print. A failed extra gate blocks entry/reversal while allowing an opposite 1m flip to exit a live trade.",
        "",
        f"Tape: {data['sample']['rth_sessions']} observed sessions, {data['sample']['train_sessions']} train through {data['sample']['train_last_et']}, {data['sample']['holdout_sessions']} later sessions from {data['sample']['holdout_first_et']} to {data['sample']['holdout_last_et']}. Complete exact 18:00–08:30 Globex features: {data['sample']['complete_globex_feature_sessions']}/{data['sample']['rth_sessions']} sessions.",
        "",
        "## Results",
        "",
        "| Variant | Split | Trades / wins | Win rate (Wilson 95%) | PF | Net USD | Max close DD USD | Trades / 5 sessions |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in data["results"]:
        for split in ("all", "train", "holdout"):
            m = row[split]
            ci = m["win_rate_wilson95_pct"]
            ci_text = "n/a" if ci is None else f"{ci[0]:.1f}–{ci[1]:.1f}%"
            pf = "undefined" if m["profit_factor"] is None else f"{m['profit_factor']:.3f}"
            lines.append(f"| {row['variant']} | {split} | {m['trades']} / {m['wins']} | {m['win_rate_pct']:.1f}% ({ci_text}) | {pf} | {m['net_usd']:.2f} | {m['max_trade_close_drawdown_usd']:.2f} | {m['trades_per_5_sessions']:.2f} |")
    lines += ["", "### Leave-one-session-out sensitivity", "",
              "Each row reruns the same fixed rule with one RTH session excluded; no parameters are fitted. Folds overlap, so this measures sensitivity to individual dates rather than providing independent validation.",
              "",
              "| Variant | Trades range across 15-session folds | WR range | PF range (defined folds) | Net range USD |",
              "|---|---:|---:|---:|---:|"]
    for row in data["results"]:
        s = row["loso"]["all_but_one_session_summary"]
        wr = s["win_rate_pct"]
        pf = s["profit_factor"]
        net = s["net_usd"]
        pf_text = (f"{pf['min']:.3f}–{pf['max']:.3f} ({pf['defined_folds']}/16)"
                   if pf["defined_folds"] else "undefined (0/16)")
        lines.append(f"| {row['variant']} | {s['trades']['min']}–{s['trades']['max']} | {wr['min']:.1f}–{wr['max']:.1f}% | {pf_text} | {net['min']:.2f}–{net['max']:.2f} |")
    lines += ["", "## Limits", "",
              "The base was selected from a 14,400-setting screen that already used the five later sessions; these results are development work and the later slice is not untouched. The sample is only 16 sessions, the filters are hand-chosen and post-screen, and leave-one-session-out folds overlap. Any high holdout result can be one or two trades. No long-run 92% accuracy, 3+ trades/week, PF 9, or profit claim follows.",
              "",
              "Source paths, SHA256 values, per-session outcomes, detailed fold rows, exact feature values, and full metric intervals are in `overnight_context_ablation_20261222.json`. Reproduce with `python /workspace/overnight_context_ablation_20261222.py`.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    result = main()
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(markdown(result), encoding="utf-8")
    print(f"wrote {OUT_JSON}")
    print(f"wrote {OUT_MD}")
