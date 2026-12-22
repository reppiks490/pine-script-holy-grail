"""Small replay for the lean Free-plan 1m Supertrend candidate.

Signals are computed from the supplied regular 1m NQ OHLC export. The confirmed
HTF states use the matching exported standard 10m/20m/60m bars, with the
previous completed HTF value mapped to each 1m bar open (the same causal shape
as request.security(..., expression[1], lookahead=barmerge.lookahead_on)).

This is a short-sample replay, not TradingView broker-emulator validation.
"""
from __future__ import annotations

import bisect
import math
import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import nq_1m_supertrend_ride_research as rr


ROOT = Path("/workspace")
ONE_MINUTE = ROOT / "user_nq_chart_exports/NQ1!_1_3.csv"
HTF_PATHS = {
    60: ROOT / "user_nq_chart_exports/NQ1!_60.csv",
}
SUBBAR_PATHS = {
    "30s": ROOT / "user_nq_tick_exports/NQ_30s.csv",
    "10s": ROOT / "user_nq_tick_exports/NQ_10s.csv",
    "1s": ROOT / "user_nq_tick_exports/NQ_1s.csv",
}
STARTING_EQUITY = 100000.0


def mapped_context(raw: list[rr.Bar], htf_min: int) -> dict[int, tuple[int | None, float | None]]:
    htf, _ = rr.load_bars(HTF_PATHS[htf_min])
    dirs, lines = rr.supertrend(htf, rr.BASE_ST_LENGTH, rr.BASE_ST_FACTOR)
    # HTF CSV rows are bar opens. A previous completed bar is available at its
    # open + native duration, including after the futures session gap.
    ends = [b.ts + htf_min * 60 for b in htf]
    out: dict[int, tuple[int | None, float | None]] = {}
    for b in raw:
        idx = bisect.bisect_right(ends, b.ts) - 1
        out[b.ts] = ((dirs[idx], lines[idx]) if idx >= 0 else (None, None))
    return out


def make_native_signals(raw: list[rr.Bar]) -> tuple[
        dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], dict[str, Any]]:
    dirs, lines = rr.supertrend(raw, rr.BASE_ST_LENGTH, rr.BASE_ST_FACTOR)
    st_context = {b.ts: (dirs[i], lines[i]) for i, b in enumerate(raw)}
    htf_context = {60: mapped_context(raw, 60)}
    signals: dict[int, rr.Signal] = {}
    for i in range(1, len(raw)):
        if dirs[i] is None or dirs[i - 1] is None or lines[i] is None or dirs[i] == dirs[i - 1]:
            continue
        b = raw[i]
        states = ((60, htf_context[60][b.ts][0]),)
        signals[b.ts] = rr.Signal(b.ts, int(dirs[i]), float(lines[i]), states)
    diag = {
        "one_minute_st_ready_bars": sum(d is not None for d in dirs),
        "one_minute_flip_count": len(signals),
        "confirmed_native_htf_ready_at_1m_opens": {
            "60": sum(htf_context[60][b.ts][0] is not None for b in raw)
        },
        "htf_mapping": "latest exported HTF bar whose open + native duration <= 1m bar open",
    }
    return signals, st_context, diag


def source_info(path: Path) -> dict[str, Any]:
    bars, source = rr.load_bars(path)
    source["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    source["rows"] = len(bars)
    return source


def add_risk_metrics(trades: list[rr.Trade], base: dict[str, Any],
                     session_days: list[date], start: date | None,
                     end: date | None) -> dict[str, Any]:
    selected = [t for t in trades
                if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
                and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    days = [d for d in session_days if (start is None or d >= start) and (end is None or d < end)]
    day_pnl = {d: 0.0 for d in days}
    for trade in selected:
        day = rr.et_datetime(trade.entry_ts).date()
        if day in day_pnl:
            day_pnl[day] += trade.pnl
    daily_returns = [day_pnl[d] / STARTING_EQUITY for d in days]
    mean = sum(daily_returns) / len(daily_returns) if daily_returns else 0.0
    variance = (sum((x - mean) ** 2 for x in daily_returns) / (len(daily_returns) - 1)
                if len(daily_returns) > 1 else 0.0)
    stdev = math.sqrt(variance)
    downside = math.sqrt(sum(min(x, 0.0) ** 2 for x in daily_returns) / len(daily_returns)) if daily_returns else 0.0
    sharpe = mean / stdev * math.sqrt(252) if stdev > 0 else None
    sortino = mean / downside * math.sqrt(252) if downside > 0 else None
    net_return = sum(daily_returns)
    annual_return = ((1.0 + net_return) ** (252.0 / len(days)) - 1.0
                     if days and 1.0 + net_return > 0 else None)
    dd_fraction = base["max_trade_close_drawdown_usd"] / STARTING_EQUITY
    calmar = annual_return / dd_fraction if annual_return is not None and dd_fraction > 0 else None
    return {
        **base,
        "starting_equity_usd": STARTING_EQUITY,
        "daily_return_sharpe_annualized_252": sharpe,
        "daily_return_sortino_annualized_252": sortino,
        "daily_return_calmar_annualized_252": calmar,
        "risk_metric_basis": "Daily net PnL by entry session, divided by fixed $100,000 starting equity; 252-session annualization. Too few sessions for stable inference.",
    }


def spacing_diagnostic(trades: list[rr.Trade], cooldown_minutes: int) -> dict[str, Any]:
    by_day: dict[date, list[int]] = {}
    for trade in trades:
        day = rr.et_datetime(trade.entry_ts).date()
        by_day.setdefault(day, []).append(trade.entry_ts)
    gaps = sorted((b - a) / 60.0 for times in by_day.values()
                  for a, b in zip(sorted(times), sorted(times)[1:]))
    max_per_day = max((len(v) for v in by_day.values()), default=0)
    return {
        "max_entries_per_rth_day": max_per_day,
        "at_most_two_entries_per_rth_day": max_per_day <= 2,
        "minimum_same_day_entry_gap_minutes": min(gaps) if gaps else None,
        "all_same_day_entries_spaced_at_least_cooldown": all(g >= cooldown_minutes for g in gaps),
        "entries_spaced_more_than_six_hours_if_default_360": all(g >= 360 for g in gaps),
    }


def subbar_precision_ab(raw: list[rr.Bar], signals: dict[int, rr.Signal],
                        st_context: dict[int, tuple[int | None, float | None]]) -> list[dict[str, Any]]:
    rth, _ = rr.rth_calendar(raw)
    by_day: dict[date, list[rr.Bar]] = {}
    for bar in rth:
        by_day.setdefault(rr.et_datetime(bar.ts).date(), []).append(bar)
    reports = []
    for label, path in SUBBAR_PATHS.items():
        if not path.exists():
            continue
        subbars, source = rr.load_subbars(path)
        by_minute = rr.subbars_by_minute(subbars)
        valid_days = []
        checks = []
        for day, minute_bars in sorted(by_day.items()):
            counts: dict[int, int] = {}
            covered = exact = expected = 0
            for base in minute_bars:
                children = by_minute.get(base.ts, [])
                counts[len(children)] = counts.get(len(children), 0) + 1
                if children:
                    covered += 1
                    expected_children = {"30s": 2, "10s": 6}.get(label)
                    if expected_children is not None and len(children) == expected_children:
                        expected += 1
                    aggregate = (children[0].o, max(x.h for x in children),
                                 min(x.l for x in children), children[-1].c)
                    if all(abs(a - b) <= 1e-8 for a, b in zip(
                            aggregate, (base.o, base.h, base.l, base.c))):
                        exact += 1
            accepted = covered == len(minute_bars) and exact == len(minute_bars)
            if label in ("30s", "10s"):
                accepted = accepted and expected == len(minute_bars)
            if accepted:
                valid_days.append(day)
            checks.append({
                "date_et": day.isoformat(), "one_minute_rth_bars": len(minute_bars),
                "subbar_count_distribution": {str(k): v for k, v in sorted(counts.items())},
                "all_minutes_covered": covered == len(minute_bars),
                "all_minute_ohlc_reaggregates_exactly": exact == len(minute_bars),
                "expected_subbar_count_all_minutes": (expected == len(minute_bars) if label in ("30s", "10s") else None),
                "accepted": accepted,
            })
        days = set(valid_days)
        baseline = rr.simulate(raw, signals, st_context, 13.0, 80.0, (60,),
                               cooldown_minutes=360, active_session_days=days)
        magnified = rr.simulate(raw, signals, st_context, 13.0, 80.0, (60,),
                                cooldown_minutes=360, active_session_days=days,
                                execution_subbars=by_minute)
        sig = lambda t: (t.direction, t.entry_ts, t.exit_ts, round(t.entry_price, 8),
                         round(t.exit_price, 8), round(t.pnl, 8), t.exit_reason)
        baseline_by_entry = {(t.direction, t.entry_ts): t for t in baseline}
        subbar_by_entry = {(t.direction, t.entry_ts): t for t in magnified}
        changed = []
        for key in sorted(set(baseline_by_entry) | set(subbar_by_entry)):
            a = baseline_by_entry.get(key)
            b = subbar_by_entry.get(key)
            if a is None or b is None or sig(a) != sig(b):
                changed.append({
                    "direction": key[0],
                    "entry_ts_utc": datetime.fromtimestamp(key[1], timezone.utc).isoformat(),
                    "baseline_1m": None if a is None else {"exit_ts_utc": datetime.fromtimestamp(a.exit_ts, timezone.utc).isoformat(), "exit_reason": a.exit_reason, "pnl_usd": a.pnl},
                    "subbar": None if b is None else {"exit_ts_utc": datetime.fromtimestamp(b.exit_ts, timezone.utc).isoformat(), "exit_reason": b.exit_reason, "pnl_usd": b.pnl},
                })
        reports.append({
            "resolution": label,
            "source": source,
            "accepted_rth_sessions": len(valid_days),
            "accepted_dates_et": [d.isoformat() for d in valid_days],
            "daily_overlap_checks": checks,
            "baseline_1m_metrics": rr.metrics(baseline, None, None, valid_days),
            "subbar_metrics": rr.metrics(magnified, None, None, valid_days),
            "exact_trade_signatures_match": [sig(t) for t in baseline] == [sig(t) for t in magnified],
            "changed_trade_signatures": len(changed),
            "changed_trade_summary": changed,
        })
    return reports


def run() -> dict[str, Any]:
    raw, one_source = rr.load_bars(ONE_MINUTE)
    htf_sources = {str(tf): source_info(path) for tf, path in HTF_PATHS.items()}
    signals, st_context, diagnostics = make_native_signals(raw)
    _, session_days = rr.rth_calendar(raw)
    split_idx = max(1, min(len(session_days) - 1, int(len(session_days) * 0.70)))
    split_date = session_days[split_idx]
    controls = [
        {"label": "tp13_risk80_no_cooldown", "cooldown_minutes": 0, "target_points": 13.0, "max_initial_risk_points": 80.0},
        {"label": "tp13_risk80_cooldown240m", "cooldown_minutes": 240, "target_points": 13.0, "max_initial_risk_points": 80.0},
        {"label": "tp13_risk80_cooldown360m_default", "cooldown_minutes": 360, "target_points": 13.0, "max_initial_risk_points": 80.0},
        {"label": "tp13_risk80_cooldown480m", "cooldown_minutes": 480, "target_points": 13.0, "max_initial_risk_points": 80.0},
        {"label": "tp20_risk80_cooldown360m", "cooldown_minutes": 360, "target_points": 20.0, "max_initial_risk_points": 80.0},
        {"label": "tp30_risk80_cooldown360m", "cooldown_minutes": 360, "target_points": 30.0, "max_initial_risk_points": 80.0},
    ]
    results = []
    for control in controls:
        trades = rr.simulate(
            raw, signals, st_context, float(control["target_points"]),
            float(control["max_initial_risk_points"]), (60,),
            slippage_ticks=2, point_value=20.0, commission_per_side=2.5,
            cooldown_minutes=control["cooldown_minutes"],
        )
        row = {
            **control,
            "gates": [60],
            "all": add_risk_metrics(trades, rr.metrics(trades, None, None, session_days), session_days, None, None),
            "train": add_risk_metrics(trades, rr.metrics(trades, session_days[0], split_date, session_days), session_days, session_days[0], split_date),
            "holdout": add_risk_metrics(trades, rr.metrics(trades, split_date, None, session_days), session_days, split_date, None),
            "holdout_trade_dates_et": [rr.et_datetime(t.entry_ts).date().isoformat()
                                        for t in trades
                                        if rr.et_datetime(t.entry_ts).date() >= split_date],
            "all_spacing_diagnostic": spacing_diagnostic(trades, int(control["cooldown_minutes"])),
            "goal_checks": {},
        }
        for split_name in ("all", "train", "holdout"):
            stats = row[split_name]
            start, end = ((None, None) if split_name == "all" else
                          (session_days[0], split_date) if split_name == "train" else
                          (split_date, None))
            split_trades = [t for t in trades
                            if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
                            and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
            split_spacing = spacing_diagnostic(split_trades, 360)
            numeric_pass = stats["win_rate_pct"] >= 92.0 and stats["trades_per_5_sessions"] >= 3.0 and stats["profit_factor"] is not None and stats["profit_factor"] >= 9.0
            spacing_pass = split_spacing["at_most_two_entries_per_rth_day"] and split_spacing["entries_spaced_more_than_six_hours_if_default_360"]
            row["goal_checks"][split_name] = {
                "win_rate_at_least_92_pct": stats["win_rate_pct"] >= 92.0,
                "at_least_3_trades_per_5_sessions": stats["trades_per_5_sessions"] >= 3.0,
                "profit_factor_at_least_9": stats["profit_factor"] is not None and stats["profit_factor"] >= 9.0,
                "entry_spacing_at_most_2_per_day_and_6h_gap": split_spacing["at_most_two_entries_per_rth_day"] and split_spacing["entries_spaced_more_than_six_hours_if_default_360"],
                "meets_all_three_numeric_targets": numeric_pass,
                "meets_numeric_targets_and_spacing": numeric_pass and spacing_pass,
            }
        results.append(row)
    return {
        "status": "short_sample_screen_only",
        "candidate": "regular 1m Supertrend flip entries with confirmed exported 60m standard-candle Supertrend gate; confirmed 10m/20m Heikin Ashi are display-only in Pine; 13 point minimum target; 80 point initial risk cap; 360 minute entry spacing default",
        "sources": {"1m": one_source, "native_htf_exports": htf_sources},
        "split": {
            "sessions_total": len(session_days),
            "train_sessions": split_idx,
            "train_first_date_et": session_days[0].isoformat(),
            "train_last_date_et": session_days[split_idx - 1].isoformat(),
            "holdout_sessions": len(session_days) - split_idx,
            "holdout_first_date_et": split_date.isoformat(),
            "holdout_last_date_et": session_days[-1].isoformat(),
            "rule": "chronological 70/30 split by observed RTH session date; trade metrics attributed to entry date",
        },
        "method": {
            "entry": "standard 1m Supertrend (ATR 10, factor 3) flip at a confirmed 1m close; market entry at next RTH 1m open",
            "htf": "native exported standard 60m Supertrend (ATR 10, factor 3); 60m is the single default gate; 10m/20m Heikin Ashi are Pine display-only and are not part of this replay",
            "htf_availability": "Only the prior completed HTF value is mapped to each 1m bar open; equivalent intended Pine shape is request.security(..., [st[1], dir[1]], lookahead_on). This timing remains unverified in TradingView for this exact Pine source.",
            "execution": "1m regular OHLC; next-open market fills, 2 ticks adverse market slippage, stop-first same-bar ambiguity, resting target at exact limit, $2.50 per side, one NQ contract; Supertrend trail updates after close; RTH-only entries and session-end flattening. Target is never below 13 NQ points.",
            "cooldown": "Block entries and reversals until configured minutes have elapsed from the previous entry. The default 360 minutes allows another same-day entry only after six hours.",
            "annualization": "None. Per-five-session frequency is shown as a local weekly proxy; sample is short and session coverage is irregular.",
        },
        "diagnostics": diagnostics,
        "scorecard_targets": {
            "win_rate": ">=92%",
            "frequency": ">=3 trades per 5 observed RTH sessions (weekly proxy)",
            "profit_factor": ">=9 aspiration; undefined PF when there are no losing trades does not count as meeting target",
            "entry_spacing": "no more than 2 entries per RTH day; any same-day entries at least 360 minutes apart under default",
        },
        "results": results,
        "subbar_execution_precision_ab_default_candidate": subbar_precision_ab(raw, signals, st_context),
        "top_bottom_tick_precision_diagnostic": {
            "nq_mintick_points": 0.25,
            "one_minute_ohlc_values_on_tick_grid": one_source["off_nq_tick_ohlc_values"] == 0,
            "individual_tick_data": "NQ_1tick.csv covers only 2026-09-22 05:48:54–05:54:06 UTC (outside the scored RTH sample); it does not verify RTH top/bottom execution.",
            "lower_timeframe_bars": "The 30s export overlaps 8 fully validated RTH sessions; 10s overlaps 3 fully validated RTH sessions (2026-09-17, 2026-09-18, 2026-09-21; its file begins at 2026-09-16 22:00 UTC); 1s overlaps one fully validated RTH session (2026-09-21). They test subbar ordering on those windows, not tick queue priority or exact top/bottom fills.",
            "interpretation": "A 1m high/low touch confirms only that price traded through a level within the minute; it does not prove a resting limit order filled at the top/bottom tick. No tick-level accuracy claim is made.",
        },
        "limitations": [
            "Only 16 observed RTH sessions are present, including five holdout sessions; results do not establish a stable win rate or 3-4 trades per calendar week.",
            "The exported 10m/20m/60m bars provide native HTF boundaries, but TradingView's request.security merge and broker emulator have not been run against this Pine candidate.",
            "The current replay uses the repository simulator's conservative OHLC path assumptions; actual intrabar order can differ.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
