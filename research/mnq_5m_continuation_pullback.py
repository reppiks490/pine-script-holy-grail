#!/usr/bin/env python3
"""One locked 5m MNQ continuation/pullback experiment.

The experiment replaces the locked proxy's 5m Supertrend-flip entry with an
EMA20 pullback/reclaim entry. It keeps the same 5m/20m HA Supertrend settings,
completed-HTF mapping, target, stop cap, trailing, session, cooldown, and costs.
It is a 5m MNQ proxy, not NQ 1m evidence.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/workspace")
REPO_ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
BASELINE_RUNNER = ROOT / "mnq_5m_supertrend_locked_proxy.py"
BASELINE_JSON = ROOT / "mnq_5m_supertrend_locked_proxy.json"
DATA = ROOT / "mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv"
PINE = REPO_ROOT / "pine/icarus_free_1m_supertrend_candidate.pine"
SPLIT = int(datetime(2025, 10, 1, tzinfo=timezone.utc).timestamp())
STEP = 300
TICK = 0.25
FEE = 2.50
SLIPPAGE_TICKS = 2
POINT_VALUE = 20.0
TARGET_POINTS = 20.0
MAX_RISK_POINTS = 80.0
COOLDOWN_MINUTES = 360
EMA_LENGTH = 20

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "icarus-engine"))


def load_baseline_module():
    spec = importlib.util.spec_from_file_location("locked_mnq_proxy", BASELINE_RUNNER)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load the locked baseline runner")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = load_baseline_module()
rr = base.rr
tr = base.tr
from icarus_engine.pine.ta import EMA  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def close_fill(pos, ts, price, reason):
    return rr.close_trade(pos, ts, price, reason,
                          slippage_ticks=SLIPPAGE_TICKS,
                          point_value=POINT_VALUE)


def ema20_series(bars):
    # This is the repository's Pine-compatible EMA recurrence: SMA seed at
    # length 20, then alpha=2/(20+1) on confirmed standard 5m closes.
    calc = EMA(EMA_LENGTH)
    return [calc.update(b.c) for b in bars]


def pullback_signals(bars, d5, line5, htf20, ema20):
    """A confirmed cross back through EMA20 in an already aligned trend.

    At the signal bar open, the last completed 20m Heikin-Ashi Supertrend must
    agree with the current and previous 5m Supertrend directions. A long fires
    only when the previous 5m close was at/below its EMA20 and the current
    confirmed close is above EMA20; the short rule is symmetric. The signal
    submits for the next 5m open. No threshold was selected from later data.
    """
    signals = {}
    for i in range(1, len(bars)):
        d = d5[i]
        if d not in (-1, 1) or d5[i - 1] != d or htf20[i] != d:
            continue
        if not math.isfinite(ema20[i - 1]) or not math.isfinite(ema20[i]):
            continue
        if d > 0:
            reclaimed = bars[i - 1].c <= ema20[i - 1] and bars[i].c > ema20[i]
        else:
            reclaimed = bars[i - 1].c >= ema20[i - 1] and bars[i].c < ema20[i]
        if reclaimed and line5[i] is not None:
            signals[bars[i].ts] = rr.Signal(
                bars[i].ts, d, float(line5[i]), ((20, htf20[i]),))
    return signals


def candidate_replay(bars, d5, line5, htf20):
    """Replay the one pullback rule with locked proxy entry/exit semantics."""
    ema20 = ema20_series(bars)
    signals = pullback_signals(bars, d5, line5, htf20, ema20)
    rth, days = rr.rth_calendar(bars)
    last_rth_bar = {base.day(b.ts): b.ts for b in rth}
    rth_gaps = {b.ts for a, b in zip(rth, rth[1:])
                if base.day(a.ts) == base.day(b.ts) and b.ts != a.ts + STEP}
    events = []
    events.extend((ts, "internal_rth_gaps") for ts in sorted(rth_gaps))
    events.extend((ts, "early_end_dates") for ts in last_rth_bar.values()
                  if rr.et_minute(ts) < 955)

    trades = []
    pos = pending_entry = last_entry = None
    pending_close = False
    for i, bar in enumerate(bars):
        active = rr.is_rth(bar.ts)
        can_submit = rr.is_rth(bar.ts + STEP)
        if not active and not can_submit:
            if pos or pending_close or pending_entry:
                raise ValueError("unexpected overnight position/order")
            continue

        if bar.ts in rth_gaps and pos:
            events.append((bar.ts, "gaps_while_position_open"))
        closed_this_bar = False

        if pending_close:
            trades.append(close_fill(pos, bar.ts, bar.o, "supertrend_flip"))
            pending_close = False
            pos = None
            closed_this_bar = True

        if pending_entry is not None:
            sig = pending_entry
            pending_entry = None
            if bar.ts != sig.ts + STEP or not active:
                events.append((sig.ts, "missed_next_open_entries"))
            else:
                if pos or (last_entry is not None and bar.ts - last_entry < COOLDOWN_MINUTES * 60):
                    raise ValueError("position/cooldown invariant failed")
                last_entry = bar.ts
                pos = rr.open_trade(
                    sig, bar, TARGET_POINTS, MAX_RISK_POINTS,
                    slippage_ticks=SLIPPAGE_TICKS, point_value=POINT_VALUE,
                    commission_per_side=FEE)
                # Match the frozen Pine proxy's relative first-bar risk, based
                # on signal close plus declared entry slippage; reset to actual
                # fill after that first bar if it survives.
                pos["fill_stop"] = pos["stop"]
                side = sig.direction
                projected = bars[i - 1].c + side * SLIPPAGE_TICKS * TICK
                distance = side * (projected - sig.st_line)
                risk = min(MAX_RISK_POINTS, distance) if distance > 0 else MAX_RISK_POINTS
                pos["stop"] = pos["entry"] - side * TICK * max(1, math.ceil(risk / TICK))
                if pos["stop"] != pos["fill_stop"]:
                    events.append((bar.ts, "relative_first_stop_differs"))

        if pos is not None:
            low_stop, high_target = sorted((pos["stop"], pos["target"]))
            if bar.l <= low_stop and bar.h >= high_target:
                events.append((bar.ts, "dual_touch_stop_first"))
                if low_stop < bar.o < high_target:
                    events.append((bar.ts, "dual_touch_open_inside_bracket"))
            closed = rr.touch_exit(
                pos, bar, slippage_ticks=SLIPPAGE_TICKS,
                point_value=POINT_VALUE)
            if closed is not None:
                trades.append(closed)
                closed_this_bar = True
                if closed.exit_reason == "target":
                    if (bar.h if pos["direction"] > 0 else bar.l) == pos["target"]:
                        events.append((bar.ts, "target_touch_without_trade_through"))
                if bar.ts == pos["entry_ts"]:
                    events.append((bar.ts, "entry_bar_exits"))
                pos = None
            elif bar.ts == pos["entry_ts"]:
                pos["stop"] = pos["fill_stop"]

        if active and bar.ts == last_rth_bar[base.day(bar.ts)]:
            if pos is not None:
                trades.append(close_fill(pos, bar.ts + STEP, bar.c, "session_close"))
                pos = None
            continue

        # Opposite confirmed 5m Supertrend flip exits on the next available RTH
        # open, exactly as the frozen proxy. It does not create pullback entries.
        flip = i > 0 and d5[i - 1] is not None and d5[i] is not None and d5[i - 1] != d5[i]
        if can_submit and flip and pos is not None and d5[i] != pos["direction"]:
            pending_close = True

        sig = signals.get(bar.ts)
        cooldown_ok = last_entry is None or bar.ts + STEP - last_entry >= COOLDOWN_MINUTES * 60
        if can_submit and sig is not None and pos is None and not closed_this_bar and cooldown_ok:
            pending_entry = sig

    if pos is not None or pending_entry is not None or pending_close:
        raise ValueError("truncated position or order")
    return trades, events, days, signals


def daily_summary(trades, days, start, end):
    selected = [t for t in trades if start <= t.entry_ts < end]
    session_days = [d for d in days if start <= int(datetime(
        d.year, d.month, d.day, 12, tzinfo=rr.ET).timestamp()) < end]
    pnl_by_day = defaultdict(float)
    for t in selected:
        pnl_by_day[base.day(t.exit_ts)] += t.pnl
    values = [pnl_by_day[d] for d in session_days]
    return {
        "sessions_present": len(session_days),
        "positive_sessions": sum(x > 0 for x in values),
        "negative_sessions": sum(x < 0 for x in values),
        "flat_sessions": sum(x == 0 for x in values),
        "best_session_net_usd": max(values, default=0.0),
        "worst_session_net_usd": min(values, default=0.0),
        "daily_pnl_rows": [
            {"et_date": d.isoformat(), "net_usd": round(pnl_by_day[d], 2)}
            for d in session_days
        ],
    }


def ledger_rows(label, trades):
    out = []
    for t in trades:
        out.append({
            "strategy": label,
            "direction": "long" if t.direction > 0 else "short",
            "entry_utc": datetime.fromtimestamp(t.entry_ts, timezone.utc).isoformat(),
            "entry_price": t.entry_price,
            "exit_utc": datetime.fromtimestamp(t.exit_ts, timezone.utc).isoformat(),
            "exit_price": t.exit_price,
            "exit_reason": t.exit_reason,
            "net_usd": t.pnl,
            "net_points_nq_economics": t.pnl / POINT_VALUE,
        })
    return out


def main():
    bars = base.read_source()
    d5, line5, htf20, context_meta = base.contexts(bars)
    baseline_trades, baseline_events, days = base.replay(bars, d5, line5, htf20)
    candidate_trades, candidate_events, candidate_days, signals = candidate_replay(
        bars, d5, line5, htf20)
    if candidate_days != days:
        raise ValueError("baseline and candidate session calendars differ")

    spans = {
        "full": (bars[0].ts, bars[-1].ts + STEP),
        "train": (bars[0].ts, SPLIT),
        "later": (SPLIT, bars[-1].ts + STEP),
    }
    metrics = {"baseline": {}, "pullback": {}}
    for span, (start, end) in spans.items():
        metrics["baseline"][span] = base.summarize(
            baseline_trades, baseline_events, days, start, end)
        metrics["pullback"][span] = base.summarize(
            candidate_trades, candidate_events, days, start, end)

    # Re-run the existing, source-locked baseline and compare its important
    # metrics to the stored artifact before using it as the comparator.
    stored = json.loads(BASELINE_JSON.read_text(encoding="utf-8"))
    replayed = base.run()["metrics"]
    parity_fields = ("trades", "wins", "losses", "net_usd", "profit_factor", "win_rate_pct")
    parity = {}
    for span in ("full", "train", "later"):
        checks = {}
        for field in parity_fields:
            want = stored["metrics"][span][field]
            got = replayed[span][field]
            equal = (want == got if isinstance(want, (int, str)) else
                     math.isclose(float(want), float(got), rel_tol=1e-10, abs_tol=1e-7))
            checks[field] = {"stored": want, "replayed": got, "match": equal}
            if not equal:
                raise ValueError(f"baseline parity mismatch: {span}.{field}: {want} != {got}")
        parity[span] = checks

    daily = {"baseline": {}, "pullback": {}}
    for span, (start, end) in spans.items():
        daily["baseline"][span] = daily_summary(baseline_trades, days, start, end)
        daily["pullback"][span] = daily_summary(candidate_trades, days, start, end)

    trade_rows = (ledger_rows("baseline_supertrend_flip", baseline_trades)
                  + ledger_rows("ema20_pullback_reclaim", candidate_trades))
    ledger_path = OUT / "mnq_5m_continuation_trade_ledger.csv"
    with ledger_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(trade_rows[0].keys()) if trade_rows else [
            "strategy", "direction", "entry_utc", "entry_price", "exit_utc", "exit_price",
            "exit_reason", "net_usd", "net_points_nq_economics"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(trade_rows)

    paths = [DATA, PINE, BASELINE_RUNNER, BASELINE_JSON,
             ROOT / "nq_1m_supertrend_ride_research.py",
             ROOT / "trading_research.py",
             ROOT / "icarus-engine/icarus_engine/pine/ta.py",
             Path(__file__).resolve(), ledger_path]
    results = {
        "label": "one fixed 5m MNQ pullback/continuation experiment",
        "proxy_warning": "MNQ 5m OHLC with NQ-equivalent economics; this is not 1m NQ evidence.",
        "data": {
            "path": str(DATA), "sha256": sha(DATA), "rows": len(bars),
            "first_bar_open_utc": datetime.fromtimestamp(bars[0].ts, timezone.utc).isoformat(),
            "last_bar_open_utc": datetime.fromtimestamp(bars[-1].ts, timezone.utc).isoformat(),
            "last_bar_close_utc": datetime.fromtimestamp(bars[-1].ts + STEP, timezone.utc).isoformat(),
            "split_utc": datetime.fromtimestamp(SPLIT, timezone.utc).isoformat(),
            "rth_sessions": len(days),
        },
        "fixed_rule": {
            "context": "20m Heikin-Ashi Supertrend(ATR 14, factor 3.5), using only the last completed 20m bar at the 5m signal-bar open; context is built from extended-session standard 5m bars without interpolation.",
            "local_trend": "standard OHLC 5m Supertrend(ATR 14, factor 3.5) must agree with context on both the prior and signal bar.",
            "pullback_entry": "EMA(20) reclaim on the confirmed 5m close: long if prior close <= prior EMA and current close > current EMA; short if prior close >= prior EMA and current close < current EMA. Submit at next available RTH 5m open.",
            "exit_management": "same as the locked baseline: 20-point target; initial stop derived from the signal-bar 5m Supertrend line with 80-point cap; stop trails after confirmed 5m closes; opposite 5m Supertrend flip exits next RTH open; flatten at last observed RTH bar; six-hour entry spacing.",
            "execution": "2 ticks adverse slippage on market/stop fills; resting target at limit; stop-first when a 5m bar touches both; $2.50 commission/side; $20/point NQ-equivalent economics; one contract.",
            "fixed_design_choices": [
                "Used the 20m HA context to match the frozen candidate and avoid a second timeframe search; 60m standard/HA is an untested alternative, not included.",
                "Used an EMA20 close reclaim after a close on the other side, rather than wick-only or multi-bar pullback thresholds, to keep entry confirmation causal and non-discretionary.",
                "Kept the baseline exit management and risk settings unchanged so this tests one entry substitution; no parameters were selected on the later split.",
            ],
        },
        "baseline_parity_check": {
            "scope": "re-run of the exact existing locked 5m baseline runner against its stored JSON, before using it as comparator; trade count, wins/losses, net, PF and win rate must match exactly/tightly.",
            "tradingview_status": "local replay parity only; TradingView compilation/native broker-emulator parity was not established by this experiment.",
            "checks": parity,
        },
        "context_diagnostics": context_meta,
        "metrics": metrics,
        "daily_session_metrics": daily,
        "trade_counts": {
            "pullback_signal_count": len(signals),
            "baseline_trade_ledger_count": len(baseline_trades),
            "pullback_trade_ledger_count": len(candidate_trades),
            "baseline_dual_touch_stop_first_count": sum(n == "dual_touch_stop_first" for _, n in baseline_events),
            "pullback_dual_touch_stop_first_count": sum(n == "dual_touch_stop_first" for _, n in candidate_events),
        },
        "source_sha256": {str(p): sha(p) for p in paths},
        "outputs": {"ledger_csv": str(ledger_path)},
    }
    result_path = OUT / "mnq_5m_continuation_pullback.json"
    result_path.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(result_path), "ledger": str(ledger_path),
        "metrics": metrics, "signals": len(signals),
        "baseline_parity": parity,
    }, indent=2))


if __name__ == "__main__":
    main()
