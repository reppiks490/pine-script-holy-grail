"""Exploratory Stage B replay of the 60m IB-midpoint rule on NQ 1m development data."""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import icarus_1m_st_mtf_grid as grid
import nq_1m_supertrend_ride_research as rr


ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT / "user_nq_chart_exports/NQ1!_1_3.csv"
HA20_PATH = ROOT / "user_nq_chart_exports/NQ1!_9.csv"
ARCHIVE_PATH = ROOT / "user_multi_chart_exports.zip"
RAW_MEMBER = "Csv files for different chart types/CME_MINI_DL_NQ1!, 1 3.csv"
HA20_MEMBER = "Csv files for different chart types/CME_MINI_DL_NQ1!, 9.csv"
OUTPUT = Path(__file__).with_name("ib_midpoint_stage_b_replay_2026-12-22.json")
HANDOFF = Path(__file__).resolve().parents[1] / "handoffs/2026-12-22_ib_midpoint_stage_b_replay.md"
TARGET_POINTS = 20.0
RISK_CAP_POINTS = 40.0
POINT_VALUE_USD = 20.0
COMMISSION_PER_SIDE_USD = 2.50
TICK_POINTS = 0.25
CANDIDATE = "candidate_ib_bias_plus_confirmed_10m20m_ha"
TUNE_END = date(2025, 10, 1)
FORWARD_START = date(2026, 10, 5)
# Match the dated Pine override. This is a local schedule, not an exchange feed.
EARLY_CLOSES = {date(2026, 9, 7): time(13)}


def floor_tick(price: float) -> float:
    return math.floor(price / TICK_POINTS + 1e-10) * TICK_POINTS


def ceil_tick(price: float) -> float:
    return math.ceil(price / TICK_POINTS - 1e-10) * TICK_POINTS


def load_verified_source(path: Path, archive: ZipFile, archive_sha256: str,
                         member: str) -> tuple[list[rr.Bar], dict[str, Any]]:
    bars, info = rr.load_bars(path)
    if hashlib.sha256(archive.read(member)).hexdigest() != info["sha256"]:
        raise ValueError(f"SHA-256 mismatch between {path} and {archive.filename}::{member}")
    archive_path = Path(archive.filename)
    info.update(path=path.relative_to(archive_path.parent).as_posix(),
                archive_path=archive_path.name, archive_member=member,
                archive_sha256=archive_sha256)
    return bars, info


def wilson_bounds(wins: int, n: int) -> list[float] | None:
    if n == 0:
        return None
    z = 1.959963984540054
    p = wins / n
    z2 = z * z
    den = 1 + z2 / n
    center = p + z2 / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    return [100 * (center - half) / den, 100 * (center + half) / den]


def wilson(wins: int, n: int) -> list[float] | None:
    bounds = wilson_bounds(wins, n)
    return [round(x, 2) for x in bounds] if bounds else None


def session_matches(day: date, bars: list[rr.Bar]) -> bool:
    start = int(datetime.combine(day, time(9, 30), rr.ET).timestamp())
    end = int(datetime.combine(day, EARLY_CLOSES.get(day, time(16)), rr.ET).timestamp())
    return [b.ts for b in bars] == list(range(start, end, 60))


def complete_rth_days(raw: list[rr.Bar]) -> tuple[dict[date, list[rr.Bar]], list[date]]:
    rth_by_day: dict[date, list[rr.Bar]] = defaultdict(list)
    for b in raw:
        if rr.is_rth(b.ts):
            rth_by_day[rr.et_datetime(b.ts).date()].append(b)
    eligible = sorted(d for d, bars in rth_by_day.items()
                      if len(bars) == 390 and session_matches(d, bars))
    return rth_by_day, eligible


def week_coverage(rth_by_day: dict[date, list[rr.Bar]], eligible: list[date]) -> dict[str, Any]:
    """Check every scheduled minute, including short sessions and entirely absent weeks."""
    weeks = {}
    if not rth_by_day:
        return weeks
    first, last = min(rth_by_day), max(rth_by_day)
    monday = first - timedelta(days=first.weekday())
    eligible_set = set(eligible)
    while monday <= last:
        days = [monday + timedelta(days=i) for i in range(5)]
        incomplete = [d.isoformat() for d in days if not session_matches(d, rth_by_day.get(d, []))]
        shortened = [d.isoformat() for d in days if d in EARLY_CLOSES]
        coverage = "complete_with_shortened_session" if shortened else "complete"
        weeks[monday.strftime("%G-W%V")] = {
            "coverage": "partial" if incomplete else coverage,
            "scheduled_sessions": len(days),
            "covered_sessions": len(days) - len(incomplete),
            "complete_rth_sessions_observed": len(eligible_set.intersection(days)),
            "shortened_dates": shortened,
            "missing_or_incomplete_dates": incomplete,
        }
        monday += timedelta(days=7)
    return weeks


def make_htf_context(raw: list[rr.Bar], ha20: list[rr.Bar]) -> tuple[list[int | None], list[int | None], dict[str, Any]]:
    # The chart's extended-session 10m buckets are UTC-epoch aligned. The 20m
    # series is the user's native Heikin-Ashi export. Both mappings only expose
    # a direction whose HTF bar ended at or before the 1m signal bar's open.
    ha10 = rr.heikin_ashi_bars(grid.aggregate_utc(raw, 10))
    d10, _ = rr.supertrend(ha10, 14, 3.5)
    d20, _ = rr.supertrend(ha20, 14, 3.5)
    c10 = grid.map_context(raw, ha10, d10, 10)
    c20 = grid.map_context(raw, ha20, d20, 20)

    std20 = grid.aggregate_utc(raw, 20)
    derived20 = {b.ts: (h.o, h.h, h.l, h.c)
                 for b, h in zip(std20, rr.heikin_ashi_bars(std20))}
    last_1m_close = raw[-1].ts + 60
    overlaps: list[bool] = []
    for b in ha20:
        if b.ts in derived20 and b.ts + 20 * 60 <= last_1m_close:
            overlaps.append(all(abs(a - x) < 1e-7
                                for a, x in zip((b.o, b.h, b.l, b.c), derived20[b.ts])))
    compared = overlaps[30:]
    parity = {
        "completed_overlapping_native_20m_bars": len(overlaps),
        "initial_state_bars_skipped": min(30, len(overlaps)),
        "exact_native_vs_1m_reconstructed_after_warmup": sum(compared),
        "compared_after_warmup": len(compared),
        "interpretation": "Comparison is descriptive; the native export is used for candidate signals. This does not establish TradingView request.security merge parity.",
    }
    return c10, c20, parity


def ib_event(day_bars: list[rr.Bar]) -> dict[str, Any] | None:
    if len(day_bars) != 390:
        return None
    ib = day_bars[:60]
    ib_high = max(b.h for b in ib)
    ib_low = min(b.l for b in ib)
    ib_mid = (ib_high + ib_low) / 2
    close_1030 = ib[-1].c
    bias = 1 if close_1030 > ib_mid else -1 if close_1030 < ib_mid else 0
    first = None
    for i in range(60, min(360, len(day_bars))):
        b = day_bars[i]
        if b.c > ib_high:
            first = {"index": i, "direction": 1, "close": b.c, "signal_ts": b.ts + 60}
            break
        if b.c < ib_low:
            first = {"index": i, "direction": -1, "close": b.c, "signal_ts": b.ts + 60}
            break
    return {"ib_high": ib_high, "ib_low": ib_low, "ib_mid": ib_mid,
            "close_1030": close_1030, "bias": bias, "first": first}


def simulate_trade(day: date, day_bars: list[rr.Bar], signal_index: int,
                   side: int, ib_mid: float, slippage_ticks: int) -> dict[str, Any] | None:
    if signal_index + 1 >= len(day_bars):
        return None
    signal_bar = day_bars[signal_index]
    entry_bar = day_bars[signal_index + 1]
    if entry_bar.ts != signal_bar.ts + 60:
        return None
    slip = slippage_ticks * TICK_POINTS
    entry = entry_bar.o + side * slip
    raw_stop = max(ib_mid, entry - RISK_CAP_POINTS) if side > 0 else min(ib_mid, entry + RISK_CAP_POINTS)
    stop = floor_tick(raw_stop) if side > 0 else ceil_tick(raw_stop)
    target = entry + side * TARGET_POINTS
    reason = None
    exit_price = None
    exit_ts = None
    collision = False
    entry_gap_stop = stop >= entry if side > 0 else stop <= entry

    if entry_gap_stop:
        # The next open is already through the IB-midpoint stop. Treat the
        # market entry as immediately stopped at that same open, with adverse
        # slippage on both market-side fills.
        reason = "entry_open_already_through_ib_stop"
        exit_price = entry_bar.o - side * slip
        exit_ts = entry_bar.ts
    else:
        for b in day_bars[signal_index + 1:]:
            stop_hit = b.l <= stop if side > 0 else b.h >= stop
            target_hit = b.h >= target if side > 0 else b.l <= target
            if stop_hit and target_hit:
                collision = True
            if stop_hit:
                adverse_stop = min(b.o, stop) if side > 0 else max(b.o, stop)
                exit_price = adverse_stop - side * slip
                exit_ts = b.ts
                reason = "stop"
                break
            if target_hit:
                exit_price = target
                exit_ts = b.ts
                reason = "target"
                break
        if reason is None:
            last = day_bars[-1]
            exit_price = last.c - side * slip
            exit_ts = last.ts + 60
            reason = "session_close"
    net = (exit_price - entry) * side * POINT_VALUE_USD - 2 * COMMISSION_PER_SIDE_USD
    return {
        "date_et": day.isoformat(),
        "side": "long" if side > 0 else "short",
        "signal_bar_open_et": rr.et_datetime(signal_bar.ts).isoformat(),
        "signal_close_et": rr.et_datetime(signal_bar.ts + 60).isoformat(),
        "entry_et": rr.et_datetime(entry_bar.ts).isoformat(),
        "entry_price_with_slippage": round(entry, 4),
        "ib_mid": round(ib_mid, 4),
        "stop_price": round(stop, 4),
        "target_price": round(target, 4),
        "exit_et": rr.et_datetime(exit_ts).isoformat(),
        "exit_price_with_slippage": round(float(exit_price), 4),
        "exit_reason": reason,
        "ambiguous_stop_target_same_1m_bar": collision,
        "entry_open_already_through_ib_stop": entry_gap_stop,
        "net_usd": round(net, 2),
        "win": net > 0,
        "scratch": abs(net) < 1e-9,
    }


def metrics(trades: list[dict[str, Any]], coverage: dict[str, Any], slippage_ticks: int) -> dict[str, Any]:
    wins = [t["net_usd"] for t in trades if t["net_usd"] > 0]
    losses = [t["net_usd"] for t in trades if t["net_usd"] < 0]
    scratches = sum(t["scratch"] for t in trades)
    net = sum(t["net_usd"] for t in trades)
    equity = peak = max_dd = 0.0
    for t in trades:
        equity += t["net_usd"]
        peak = max(peak, equity)
        max_dd = max(max_dd, peak - equity)
    weekly_trades = Counter(date.fromisoformat(t["date_et"]).strftime("%G-W%V") for t in trades)
    weekly = {k: {**row, "trades": weekly_trades[k]} for k, row in coverage.items()}
    complete_counts = [w["trades"] for w in weekly.values() if w["coverage"] != "partial"]
    return {
        "slippage_ticks_each_market_or_stop_side": slippage_ticks,
        "trades": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "scratches": scratches,
        "win_rate_pct": round(100 * len(wins) / len(trades), 2) if trades else None,
        "wilson_95_pct": wilson(len(wins), len(trades)),
        "gross_profit_usd": sum(wins),
        "gross_loss_usd": abs(sum(losses)),
        "profit_factor": round(sum(wins) / abs(sum(losses)), 4) if losses else None,
        "net_usd": round(net, 2),
        "expectancy_usd_per_trade": round(net / len(trades), 2) if trades else None,
        "average_win_usd": round(sum(wins) / len(wins), 2) if wins else None,
        "average_loss_usd": round(sum(losses) / len(losses), 2) if losses else None,
        "max_trade_close_drawdown_usd": round(max_dd, 2),
        "exit_counts": dict(Counter(t["exit_reason"] for t in trades)),
        "same_bar_stop_target_ambiguities": sum(t["ambiguous_stop_target_same_1m_bar"] for t in trades),
        "weeks": weekly,
        "complete_weeks": len(complete_counts),
        "complete_weeks_with_at_least_3_trades": sum(n >= 3 for n in complete_counts),
        "complete_weekly_minimum_3": bool(complete_counts) and all(n >= 3 for n in complete_counts),
    }


def candidate_gates(variants: dict[str, Any]) -> dict[str, Any]:
    """Compare the two candidate cost cases before rounding rates for display."""
    base, stress = (variants[CANDIDATE][ticks]["metrics"] for ticks in ("2", "4"))
    bounds = wilson_bounds(base["wins"], base["trades"])

    def pf_at_least(m: dict[str, Any], minimum: float) -> bool:
        loss = m["gross_loss_usd"]
        return loss > 0 and m["gross_profit_usd"] / loss >= minimum

    def gate(m: dict[str, Any], passed: bool) -> dict[str, Any]:
        return {"variant": CANDIDATE,
                "slippage_ticks_each_market_or_stop_side": m["slippage_ticks_each_market_or_stop_side"],
                "passed": passed}

    return {
        "at_least_160_replay_trades": gate(base, base["trades"] >= 160),
        "complete_weekly_minimum_3": gate(base, base["complete_weekly_minimum_3"]),
        "two_sided_95_wilson_lower_bound_at_least_92_percent": gate(base, bounds is not None and bounds[0] >= 92),
        "net_profit_factor_at_least_2_1": gate(base, pf_at_least(base, 2.1)),
        "positive_expectancy_and_pf_at_least_1_5_at_four_ticks": gate(
            stress, stress["trades"] > 0 and stress["net_usd"] > 0 and pf_at_least(stress, 1.5)),
    }


def main() -> None:
    archive_sha = hashlib.sha256(ARCHIVE_PATH.read_bytes()).hexdigest()
    with ZipFile(ARCHIVE_PATH) as archive:
        raw, raw_info = load_verified_source(RAW_PATH, archive, archive_sha, RAW_MEMBER)
        ha20, ha20_info = load_verified_source(HA20_PATH, archive, archive_sha, HA20_MEMBER)
    rth_by_day, complete_days = complete_rth_days(raw)
    coverage = week_coverage(rth_by_day, complete_days)
    c10, c20, parity = make_htf_context(raw, ha20)
    raw_index = {b.ts: i for i, b in enumerate(raw)}

    events: dict[date, dict[str, Any]] = {}
    for d in complete_days:
        event = ib_event(rth_by_day[d])
        if event and event["first"] is not None:
            idx = raw_index[event["first"]["signal_ts"] - 60]
            event["raw_index"] = idx
            event["ha10_direction_at_signal_open"] = c10[idx]
            event["ha20_direction_at_signal_open"] = c20[idx]
            event["both_ha_match_break"] = c10[idx] == event["first"]["direction"] and c20[idx] == event["first"]["direction"]
        events[d] = event

    variants = {
        "raw_first_boundary_break": lambda e: e["first"] is not None,
        "ib_bias_match_without_ha_gate": lambda e: e["first"] is not None and e["bias"] == e["first"]["direction"],
        CANDIDATE: lambda e: e["first"] is not None and e["bias"] == e["first"]["direction"] and e.get("both_ha_match_break", False),
    }
    result_variants: dict[str, Any] = {}
    for name, predicate in variants.items():
        result_variants[name] = {}
        for slippage in (2, 4):
            trades: list[dict[str, Any]] = []
            skipped = 0
            for d in complete_days:
                e = events[d]
                if not predicate(e):
                    continue
                first = e["first"]
                if first is None:
                    continue
                trade = simulate_trade(d, rth_by_day[d], first["index"], first["direction"], e["ib_mid"], slippage)
                if trade is None:
                    skipped += 1
                else:
                    trades.append(trade)
            result_variants[name][str(slippage)] = {
                "metrics": metrics(trades, coverage, slippage),
                "skipped_missing_next_open": skipped,
                "trade_ledger": trades,
            }

    all_rth_dates = sorted(rth_by_day)
    split_counts = {
        "TUNE": sum(d < TUNE_END for d in complete_days),
        "development_HOLD": sum(TUNE_END <= d < FORWARD_START for d in complete_days),
        "FORWARD": sum(d >= FORWARD_START for d in complete_days),
    }
    gates = candidate_gates(result_variants)
    result = {
        "rule_id": "IB60-midpoint-first-boundary-close-break-v1",
        "status": "Exploratory Stage B replay on previously used development data. No tuning.",
        "source": {"standard_1m": raw_info, "native_20m_heikin_ashi": ha20_info},
        "context": {
            "supertrend_length": 14,
            "supertrend_factor": 3.5,
            "10m_ha": "reconstructed from standard extended-session 1m OHLC on UTC-epoch-aligned 10m buckets",
            "20m_ha": "user native export",
            "mapping": "only last completed HTF bar with close <= the signal bar open",
            "20m_parity_diagnostic": parity,
        },
        "fixed_rule": {
            "initial_balance": "09:30-10:30 ET, standard OHLC; frozen high/low/midpoint",
            "bias": "10:30 close strictly above/below IB midpoint",
            "signal": "first 1m close beyond frozen IB high/low from 10:30 through 15:29 ET; wick-only breaks ignored",
            "candidate_gate": "first break must agree with IB bias and with prior-completed 10m and 20m HA Supertrend(14,3.5) at signal bar open",
            "entry": "next 1m open with adverse market slippage",
            "stop": "long max(IB midpoint, fill - 40 points), short min(IB midpoint, fill + 40 points), rounded outward to tick; if next open is already through the stop, exit immediately at that open with adverse stop slippage",
            "target": "20-point resting limit assumed filled on a 1m OHLC touch with no target slippage. Queue and tick execution unverified.",
            "collision": "stop-first on any 1m bar touching both stop and target",
            "session_exit": "flatten at final RTH bar close with adverse market slippage",
            "costs": {"one_contract": True, "point_value_usd": POINT_VALUE_USD, "commission_per_side_usd": COMMISSION_PER_SIDE_USD, "base_adverse_slippage_ticks": 2, "stress_adverse_slippage_ticks": 4},
        },
        "sample": {
            "observed_rth_dates": [d.isoformat() for d in all_rth_dates],
            "complete_390_bar_rth_dates": [d.isoformat() for d in complete_days],
            "complete_sessions": len(complete_days),
            "unusable_rth_sessions": [d.isoformat() for d in all_rth_dates if d not in events],
            "schedule": {
                "basis": "Weekdays 09:30–16:00 ET with the dated Pine override. Exchange calendar unverified.",
                "early_closes_et": {d.isoformat(): t.strftime("%H:%M") for d, t in EARLY_CLOSES.items()},
                "week_rule": "Match every scheduled minute Monday through Friday ET. Include covered shortened weeks in the denominator. Only complete 390-minute sessions qualify for trades.",
            },
            "tune_end_exclusive": TUNE_END.isoformat(),
            "forward_start": FORWARD_START.isoformat(),
            "complete_sessions_by_split": split_counts,
            "sample_is_pre_forward": bool(all_rth_dates) and all_rth_dates[-1] < FORWARD_START,
            "selection_status": "Stage A froze only the directional event. Stage B introduced the execution profile on reused development data. These checks cannot establish final-period acceptance.",
        },
        "signal_diagnostics": {
            "complete_sessions": len(complete_days),
            "first_boundary_breaks": sum(e["first"] is not None for e in events.values()),
            "first_break_matches_ib_bias": sum(e["first"] is not None and e["first"]["direction"] == e["bias"] for e in events.values()),
            "first_break_matches_bias_and_both_ha": sum(e.get("both_ha_match_break", False) and e["first"]["direction"] == e["bias"] for e in events.values() if e["first"] is not None),
            "date_ledger": [{"date_et": d.isoformat(), **{k: v for k, v in e.items() if k != "raw_index"}} for d, e in sorted(events.items())],
        },
        "variants": result_variants,
        "exploratory_candidate_gates": gates,
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    labels = {"raw_first_boundary_break": "First break",
              "ib_bias_match_without_ha_gate": "Break + IB bias",
              CANDIDATE: "Bias + both HA gates"}
    diagnostics = result["signal_diagnostics"]
    candidate = result_variants[CANDIDATE]["2"]["metrics"]
    passed = sum(g["passed"] for g in gates.values())
    decision = "Reject this candidate." if passed < len(gates) else "Independent validation is still required."
    lines = [
        "# IB midpoint Stage B exploratory replay",
        "",
        f"**{decision}** The candidate cleared {passed}/{len(gates)} development checks. "
        f"It made at least three trades in {candidate['complete_weeks_with_at_least_3_trades']}/{candidate['complete_weeks']} "
        "weeks with full coverage under the dated schedule. Avoid tuning on this reused sample.",
        "",
        "[Stage A](2026-12-22_ib_midpoint_stage_a.md) froze only the directional event. "
        f"IB bias matched {diagnostics['first_break_matches_ib_bias']}/{diagnostics['first_boundary_breaks']} first breaks. "
        "Stage B introduced the confirmed HA gates and execution assumptions. The record provides no preregistered Stage B protocol.",
        "",
        f"Of {len(all_rth_dates)} observed RTH dates, {len(complete_days)} had all 390 minutes required by this replay. "
        f"Stage A split counts were {split_counts['TUNE']} TUNE, {split_counts['development_HOLD']} prior development "
        f"(HOLD window) and {split_counts['FORWARD']} FORWARD sessions. The forward window begins {FORWARD_START}. "
        "This sample offers no untouched validation.",
        "",
        "## Execution and results",
        "",
        "Both 10m and 20m HA Supertrends must agree with the bias and first close beyond the IB. "
        "Only bars completed by the signal bar’s open inform the gate. Entry uses the next standard 1m open. "
        "The stop is at the IB midpoint or 40 points from the fill, whichever is closer, rounded outward to the tick. "
        "A 1m touch assumes a fill at the 20-point limit. Queue position and actual execution remain unverified. "
        "Stops win same-bar ties. Positions flatten at the RTH close.",
        "",
        "One NQ contract earns $20 per point. Commission is $2.50 per side. "
        "The two-tick base case and four-tick stress case apply adverse slippage to market and stop fills. "
        "All dollar figures are USD. Drawdown uses closed trades only.",
        "",
        "| Variant | Ticks | Trades / wins | Win rate (Wilson 95%) | PF | Net | Expectancy | Avg win / loss | Drawdown | ≥3 trades / covered weeks |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, runs in result_variants.items():
        for slip in ("2", "4"):
            m = runs[slip]["metrics"]
            ci = m["wilson_95_pct"]
            rate = f"{m['win_rate_pct']}% ({ci[0]:.2f}–{ci[1]:.2f}%)" if ci else "n/a"
            pf = f"{m['profit_factor']:.4f}" if m["profit_factor"] is not None else "undefined"
            avg = " / ".join(str(m[k]) if m[k] is not None else "n/a"
                             for k in ("average_win_usd", "average_loss_usd"))
            expectancy = m["expectancy_usd_per_trade"] if m["trades"] else "n/a"
            lines.append(f"| {labels[name]} | {slip} | {m['trades']} / {m['wins']} | {rate} | {pf} | "
                         f"{m['net_usd']:,.0f} | {expectancy} | {avg} | {m['max_trade_close_drawdown_usd']:,.0f} | "
                         f"{m['complete_weeks_with_at_least_3_trades']}/{m['complete_weeks']} |")
    lines += [
        "",
        "## Weekly coverage",
        "",
        "The [dated Pine schedule](../pine/icarus_free_1m_supertrend_candidate.pine) uses weekdays 09:30–16:00 ET "
        "with a 13:00 close on 2026-09-07. The exchange calendar remains independently unverified. "
        "A covered week requires every scheduled minute, including all 210 minutes on the shortened day. "
        "That day counts for coverage only. Partial weeks are excluded from the frequency check. "
        "Trade counts show two / four ticks.",
        "",
        "| ET week | Coverage | Covered / scheduled sessions | 390-minute sessions | First break | Break + IB bias | Bias + both HA gates |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for week, row in coverage.items():
        counts = [" / ".join(str(runs[t]["metrics"]["weeks"][week]["trades"]) for t in ("2", "4"))
                  for runs in result_variants.values()]
        lines.append(f"| {week} | {row['coverage'].replace('_', ' ')} | "
                     f"{row['covered_sessions']}/{row['scheduled_sessions']} | "
                     f"{row['complete_rth_sessions_observed']} | " + " | ".join(counts) + " |")
    lines += [
        "",
        "## Candidate checks",
        "",
        "These checks use unrounded values. A missing profit factor or an empty set of covered weeks cannot pass. "
        "The trade count is descriptive. It cannot establish annual pace or a final-period result.",
        "",
        "| Development check | Adverse ticks | Result |",
        "|---|---:|---|",
    ]
    checks = {
        "at_least_160_replay_trades": "At least 160 trades in this replay",
        "complete_weekly_minimum_3": "At least three trades in every covered week",
        "two_sided_95_wilson_lower_bound_at_least_92_percent": "Two-sided 95% Wilson lower bound ≥92%",
        "net_profit_factor_at_least_2_1": "Net PF ≥2.1",
        "positive_expectancy_and_pf_at_least_1_5_at_four_ticks": "Positive expectancy and net PF ≥1.5",
    }
    for key, gate in gates.items():
        status = "Pass" if gate["passed"] else "Fail"
        lines.append(f"| {checks[key]} | {gate['slippage_ticks_each_market_or_stop_side']} | {status} |")
    lines += [
        "",
        "## Reproduction",
        "",
        f"From the repository root, run `python research/{Path(__file__).name}`. "
        f"Keep the private `{ARCHIVE_PATH.name}` and the two extracted files below in the repository’s parent directory. "
        "The script checks each CSV against its exact archive member before replay.",
        "",
        "| Extracted path | Archive member |",
        "|---|---|",
        f"| `{raw_info['path']}` | `{RAW_MEMBER}` |",
        f"| `{ha20_info['path']}` | `{HA20_MEMBER}` |",
        "",
        f"The [JSON result](../research/{OUTPUT.name}) contains the archive and CSV hashes, "
        "20m HA comparison, daily signals, complete trade ledgers and weekly coverage details.",
        "",
    ]
    HANDOFF.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT),
        "handoff": str(HANDOFF),
        "complete_sessions": len(complete_days),
        "signal_diagnostics": result["signal_diagnostics"],
        "metrics": {name: {slip: runs[slip]["metrics"] for slip in ("2", "4")} for name, runs in result_variants.items()},
    }, indent=2))


if __name__ == "__main__":
    main()
