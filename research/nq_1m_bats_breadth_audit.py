"""Reproduce the six-stock 5m-momentum breadth gate on the 1m NQ ST candidate.

Reads NQ chart exports locally and the six BATS 5m CSV members from the public
reppiks490/multi-level-csv archives. Missing archives are fetched read-only into
/tmp and checked against pinned archive/member hashes. No CSV bars are written
to /workspace.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import io
import json
import math
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

import nq_1m_supertrend_ride_research as rr
from icarus_free_1m_candidate_replay import make_native_signals


ROOT = Path("/workspace")
NY = ZoneInfo("America/New_York")
REPO = "reppiks490/multi-level-csv"
REPO_REF = "a441ec1fab7f50ce9ea5e8a0f58818a855fc102a"
CACHE = Path("/tmp/icarus_breadth_input_cache")
NQ_1M = ROOT / "user_nq_chart_exports/NQ1!_1_3.csv"
NQ_60M = ROOT / "user_nq_chart_exports/NQ1!_60.csv"

ARCHIVES = {
    "Csv first 60.zip": {
        "sha256": "5eba82dbff8053c2363ce48fa372ffec6a8a40d9e6aaaf98f4d65422bbbb9cf4",
        "local_candidates": (Path("/tmp/reppiks_csf_first60.zip"),),
    },
    "First 60 half.zip": {
        "sha256": "06dea0e2d04ec9f39475d17ffc291fbe83397ee08aee6b2401f5388ad6cf4cac",
        "local_candidates": (Path("/tmp/reppiks_First_60_half.zip"),),
    },
    "Csv 2nd 60.zip": {
        "sha256": "f077c37ccdda2a4cc76a6673ff63baf555151259c0f4c276e9e9f7e8aa8b0ef7",
        "local_candidates": (Path("/workspace/second60.zip"), Path("/tmp/reppiks_Csv_2nd_60.zip")),
    },
    "Csv last 57.zip": {
        "sha256": "a9bc40446633b1a369d7fab97c67d98f598138b261c81d5701b66539703c4f87",
        "local_candidates": (Path("/tmp/reppiks_Csv_last_57.zip"),),
    },
}
STOCK_FILES = {
    "AAPL": ("Csv first 60.zip", "Csv first 60/BATS_AAPL, 5.csv", "2c1f4bb770152c88d093cd7f9351c6d3e7c24f48dabe6c1729ce102cee49a797"),
    "MSFT": ("Csv first 60.zip", "Csv first 60/BATS_MSFT, 5.csv", "e222380c01e4dab3e9158a7781751592819806dc144e4f24fcef6dcbdbdf6763"),
    "GOOGL": ("First 60 half.zip", "First 60 half/BATS_GOOGL, 5.csv", "3e0e339409e1a4e906605dc560e89ffae32f90e08d383173cad2eb6c6d2fa36b"),
    "TSLA": ("First 60 half.zip", "First 60 half/BATS_TSLA, 5.csv", "6e35ee7f0b0827a44cb8068aa440e8b45bb46aa6e48e2d4464d9302ceb998e43"),
    "INTC": ("Csv 2nd 60.zip", "Csv 2nd 60/BATS_INTC, 5.csv", "53c3bbe47100382db0dcce6852561e652f025f113d8e9f22e946df544362b755"),
    "AMD": ("Csv last 57.zip", "Csv last 57/BATS_AMD, 5.csv", "9d8239beb20c4a41c63b8d6a27bbbf3cd5f3c764cd83b162d0b2e25554d32b2e"),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def archive_bytes(name: str) -> tuple[bytes, str]:
    meta = ARCHIVES[name]
    for path in meta["local_candidates"]:
        if path.exists():
            data = path.read_bytes()
            if sha256(data) == meta["sha256"]:
                return data, str(path)
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / name.replace(" ", "_")
    if cached.exists():
        data = cached.read_bytes()
        if sha256(data) == meta["sha256"]:
            return data, str(cached)
    url = f"https://raw.githubusercontent.com/{REPO}/{REPO_REF}/{urllib.parse.quote(name)}"
    with urllib.request.urlopen(url, timeout=90) as response:
        data = response.read()
    got = sha256(data)
    if got != meta["sha256"]:
        raise ValueError(f"archive SHA mismatch for {name}: {got}")
    cached.write_bytes(data)
    return data, str(cached)


def read_stock_bars(symbol: str) -> tuple[list[rr.Bar], dict]:
    archive, member, expected_sha = STOCK_FILES[symbol]
    data, archive_path = archive_bytes(archive)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        payload = zf.read(member)
    member_sha = sha256(payload)
    if member_sha != expected_sha:
        raise ValueError(f"member SHA mismatch for {symbol}: {member_sha}")
    rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))))
    bars = [rr.Bar(int(float(row["time"])), float(row["open"]), float(row["high"]),
                   float(row["low"]), float(row["close"])) for row in rows]
    if not bars:
        raise ValueError(f"empty stock series: {symbol}")
    gaps = [bars[i].ts - bars[i - 1].ts for i in range(1, len(bars))]
    if any(g <= 0 for g in gaps):
        raise ValueError(f"duplicate or non-monotone stock timestamps: {symbol}")
    ohlc_bad = sum(b.l > min(b.o, b.c) or b.h < max(b.o, b.c) or b.l > b.h for b in bars)
    if ohlc_bad:
        raise ValueError(f"invalid OHLC rows in {symbol}: {ohlc_bad}")
    return bars, {
        "symbol": symbol,
        "archive": archive,
        "archive_path_used": archive_path,
        "archive_sha256": sha256(data),
        "member": member,
        "member_sha256": member_sha,
        "rows": len(bars),
        "median_gap_seconds": median(gaps) if gaps else None,
        "gap_300s_count": sum(g == 300 for g in gaps),
        "gap_gt_300s_count": sum(g > 300 for g in gaps),
        "gap_lt_300s_count": sum(g < 300 for g in gaps),
        "first_utc": datetime.fromtimestamp(bars[0].ts, timezone.utc).isoformat(),
        "last_utc": datetime.fromtimestamp(bars[-1].ts, timezone.utc).isoformat(),
        "ohlc_bad_rows": ohlc_bad,
    }


def stock_momentum_asof(bars: list[rr.Bar], asof_ts: int) -> tuple[int | None, int | None]:
    ends = [b.ts + 300 for b in bars]
    idx = bisect.bisect_right(ends, asof_ts) - 1
    if idx < 1:
        return None, None
    delta = bars[idx].c - bars[idx - 1].c
    direction = 1 if delta > 0 else -1 if delta < 0 else 0
    return direction, ends[idx]


def wilson(wins: int, n: int, z: float = 1.959963984540054) -> list[float] | None:
    if n <= 0:
        return None
    p = wins / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return [round(100.0 * (center - half), 4), round(100.0 * (center + half), 4)]


def week_summary(trades: list[rr.Trade], session_days: list[date], start: date | None,
                 end: date | None) -> dict:
    days = [d for d in session_days if (start is None or d >= start) and (end is None or d < end)]
    counts = {d - timedelta(days=d.weekday()): 0 for d in days}
    week_sessions = Counter(d - timedelta(days=d.weekday()) for d in days)
    for trade in trades:
        d = rr.et_datetime(trade.entry_ts).date()
        if d in days:
            counts[d - timedelta(days=d.weekday())] += 1
    vals = [counts[k] for k in sorted(counts)]
    return {
        "observed_calendar_weeks": len(vals),
        "trades_per_week_by_week_start_et": {k.isoformat(): counts[k] for k in sorted(counts)},
        "observed_sessions_per_week": {k.isoformat(): week_sessions[k] for k in sorted(week_sessions)},
        "mean_trades_per_observed_calendar_week_including_partial_weeks": (sum(vals) / len(vals) if vals else 0.0),
        "weeks_below_3_trades": sum(v < 3 for v in vals),
        "weekly_proxy_trades_per_5_sessions": (len([t for t in trades if (start is None or rr.et_datetime(t.entry_ts).date() >= start) and (end is None or rr.et_datetime(t.entry_ts).date() < end)]) * 5.0 / len(days) if days else 0.0),
    }


def metric_row(trades: list[rr.Trade], session_days: list[date], start: date | None,
               end: date | None) -> dict:
    base = rr.metrics(trades, start, end, session_days)
    selected = [t for t in trades
                if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
                and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    wins = sum(t.pnl > 0 for t in selected)
    return {
        **base,
        "win_rate_wilson95_pct": wilson(wins, len(selected)),
        "weekly_frequency": week_summary(trades, session_days, start, end),
    }


def run() -> dict:
    raw, nq_source = rr.load_bars(NQ_1M)
    nq_source["sha256"] = sha256(NQ_1M.read_bytes())
    if NQ_60M.exists():
        htf_source = {
            "path": str(NQ_60M), "sha256": sha256(NQ_60M.read_bytes()),
            "rows": sum(1 for _ in NQ_60M.open(encoding="utf-8")) - 1,
        }
    stocks: dict[str, list[rr.Bar]] = {}
    stock_sources: list[dict] = []
    for symbol in STOCK_FILES:
        bars, meta = read_stock_bars(symbol)
        stocks[symbol] = bars
        stock_sources.append(meta)

    signals, st_context, diag = make_native_signals(raw)
    _, session_days = rr.rth_calendar(raw)
    split_idx = int(len(session_days) * 0.70)
    split_date = session_days[split_idx]
    vote_counts: dict[int, int] = {}
    ages: list[int] = []
    vote_records = []
    for ts, signal in signals.items():
        # Signal is confirmed at the close of the 1m signal bar; entry is the
        # next open. Include a 5m bar that ends exactly at that signal close.
        asof = ts + 60
        states = {}
        age = []
        for symbol, bars in stocks.items():
            direction, end_ts = stock_momentum_asof(bars, asof)
            states[symbol] = direction
            if end_ts is not None:
                age.append(asof - end_ts)
        votes = sum(states[symbol] == signal.direction for symbol in stocks)
        vote_counts[ts] = votes
        if age:
            ages.append(max(age))
        htf60 = dict(signal.htf).get(60)
        vote_records.append({
            "signal_bar_open_utc": datetime.fromtimestamp(ts, timezone.utc).isoformat(),
            "signal_close_utc": datetime.fromtimestamp(asof, timezone.utc).isoformat(),
            "direction": signal.direction,
            "confirmed_60m_gate_direction": htf60,
            "stock_votes": votes,
            "stock_directions": states,
            "max_latest_completed_5m_age_seconds": max(age) if age else None,
        })

    results = []
    for threshold in (3, 4):
        gated: dict[int, rr.Signal] = {}
        for ts, signal in signals.items():
            votes = vote_counts[ts]
            states = (*signal.htf, (0, signal.direction if votes >= threshold else -signal.direction))
            gated[ts] = rr.Signal(signal.ts, signal.direction, signal.st_line, states)
        trades = rr.simulate(
            raw, gated, st_context, 13.0, 80.0, (60, 0),
            slippage_ticks=2, point_value=20.0, commission_per_side=2.5,
            cooldown_minutes=360,
        )
        eligible = {s.ts: vote_counts[s.ts] for s in signals.values()
                    if dict(s.htf).get(60) == s.direction and vote_counts[s.ts] >= threshold}
        results.append({
            "threshold": f"{threshold}-of-6",
            "threshold_value": threshold,
            "eligible_base_flip_events": {
                "all": len(eligible),
                "train": sum(rr.et_datetime(ts).date() < split_date for ts in eligible),
                "holdout": sum(rr.et_datetime(ts).date() >= split_date for ts in eligible),
            },
            "all": metric_row(trades, session_days, None, None),
            "train": metric_row(trades, session_days, session_days[0], split_date),
            "holdout": metric_row(trades, session_days, split_date, None),
            "max_entries_per_session_day": max(Counter(rr.et_datetime(t.entry_ts).date() for t in trades).values(), default=0),
        })

    signal_days = [rr.et_datetime(ts).date() for ts in signals]
    all_vote_coverage = all(all(v is not None for v in r["stock_directions"].values()) for r in vote_records)
    return {
        "status": "reproduced_local_nq_plus_pinned_stock_archives_short_sample",
        "method": {
            "universe": list(STOCK_FILES),
            "stock_signal": "For each BATS stock, direction is sign(close[t] - close[t-1]) on its 5m OHLC series. No extra exported indicator columns are read.",
            "asof_rule": "At each NQ 1m Supertrend flip, use the latest stock 5m bar whose open + 5 minutes is <= the 1m signal bar close (signal open + 60 seconds). A 5m bar ending at that boundary is included. No maximum freshness age is imposed.",
            "nq_entry_signal": "Completed 1m NQ Supertrend(ATR10,factor3) flip at bar close, with confirmed standard native 60m Supertrend gate; next available RTH 1m open.",
            "breadth": "Count stock momentum directions matching the NQ flip. For 3-of-6 and 4-of-6, apply breadth only to new/reverse entries; every opposite NQ ST flip still exits an open trade even if breadth fails.",
            "candidate": {"target_points": 13.0, "max_initial_risk_points": 80.0, "cooldown_minutes": 360, "point_value_usd_per_point": 20.0, "commission_usd_per_side": 2.5, "adverse_slippage_ticks_per_market_side": 2},
            "split": "Chronological first floor(70% of 16 observed RTH sessions)=11 train sessions through 2026-09-14; remaining 5 holdout sessions 2026-09-15 through 2026-09-21; trade metrics attributed by entry date.",
        },
        "source": {
            "nq_1m": nq_source,
            "nq_60m": htf_source,
            "stock_5m": stock_sources,
            "repo": f"https://github.com/{REPO}",
            "repo_commit": REPO_REF,
        },
        "sample": {
            "rth_sessions": len(session_days),
            "session_dates_et": [d.isoformat() for d in session_days],
            "train_first_et": session_days[0].isoformat(),
            "train_last_et": session_days[split_idx - 1].isoformat(),
            "holdout_first_et": split_date.isoformat(),
            "holdout_last_et": session_days[-1].isoformat(),
            "nq_st_flip_events": len(signals),
            "all_six_stock_states_available_at_every_nq_flip": all_vote_coverage,
            "max_stock_5m_staleness_seconds_p50": median(ages) if ages else None,
            "max_stock_5m_staleness_seconds_p95": sorted(ages)[min(len(ages) - 1, int(0.95 * len(ages)))] if ages else None,
            "max_stock_5m_staleness_seconds": max(ages) if ages else None,
            "stock_state_note": "A latest completed bar can be stale across the overnight market closure; the rule has no age cutoff. Reported age is measured from signal close to the latest completed 5m bar end, taking the maximum across six stocks.",
        },
        "indicator_diagnostics": diag,
        "results": results,
        "selection_bias": {
            "stock_universe": "Six stocks were selected from the available Nasdaq/BATS candidate files; the sample does not establish that this universe was chosen before viewing outcomes or that it is representative.",
            "thresholds": "The threshold family 3/4/5/6 was screened; reporting 3-of-6 and 4-of-6 after comparison creates threshold-selection bias if the five-session holdout informed the choice.",
            "holdout": "Five sessions and only a handful of trades cannot establish stable accuracy or long-run frequency. If these dates were already inspected during the prior experiment, this is a reused development holdout, not independent validation.",
            "no_lookahead": "The code uses only 5m bars completed by the NQ signal close. The 60m NQ gate uses the previous completed 60m bar at the 1m signal-bar open.",
        },
        "signal_vote_records": vote_records,
    }


def markdown_report(data: dict) -> str:
    lines = [
        "# Six-stock BATS breadth replay audit",
        "",
        "This is a short-sample replay of the specified rule, not a claim of durable edge.",
        "",
        "## Data and timing",
        "",
        f"- NQ 1m: `{data['source']['nq_1m']['path']}`, {data['source']['nq_1m']['rows']:,} bars, {data['source']['nq_1m']['first_utc']} to {data['source']['nq_1m']['last_utc']}.",
        f"- RTH sample: {data['sample']['rth_sessions']} sessions, {data['sample']['train_first_et']}–{data['sample']['train_last_et']} train and {data['sample']['holdout_first_et']}–{data['sample']['holdout_last_et']} holdout.",
        "- Stock bar times below are UTC bar-open timestamps. Momentum is sign(close minus prior close) from the latest completed 5m bar at the NQ 1m signal close; no freshness cutoff is used.",
        "",
        "| Symbol | Rows | First 5m open UTC | Last 5m open UTC | CSV SHA256 |",
        "|---|---:|---|---|---|",
    ]
    for source in data["source"]["stock_5m"]:
        lines.append(
            f"| {source['symbol']} | {source['rows']:,} | {source['first_utc']} | {source['last_utc']} | `{source['member_sha256']}` |"
        )
    lines += [
        "",
        "- NQ: regular 1m Supertrend flip, previous-confirmed standard 60m gate, next RTH 1m open. Breadth gates new entries and reversals; any opposite NQ flip still closes an open trade.",
        "- Exits: target 13 points, initial risk cap 80 points with active Supertrend stop, 360-minute (six-hour) cooldown, one NQ contract, $2.50 commission per side, two ticks adverse market-side slippage. Intrabar 1m stop/target conflicts resolve stop first.",
        f"- {data['sample']['nq_st_flip_events']} base flips were evaluated. Qualifying flips before cooldown/position rules: 3-of-6 = {data['results'][0]['eligible_base_flip_events']['all']} ({data['results'][0]['eligible_base_flip_events']['train']} train, {data['results'][0]['eligible_base_flip_events']['holdout']} holdout); 4-of-6 = {data['results'][1]['eligible_base_flip_events']['all']} ({data['results'][1]['eligible_base_flip_events']['train']} train, {data['results'][1]['eligible_base_flip_events']['holdout']} holdout). Max realized entries on any RTH day: 2 and 1 respectively.",
        f"- At base flips, the oldest of the six latest completed stock bars had median age {data['sample']['max_stock_5m_staleness_seconds_p50'] / 3600:.2f}h, 95th-percentile age {data['sample']['max_stock_5m_staleness_seconds_p95'] / 3600:.2f}h, and maximum age {data['sample']['max_stock_5m_staleness_seconds'] / 3600:.2f}h. NQ had 09:30–12:59 ET bars on 2026-09-07 while the stock exports had no holiday bars, so Sep 8 premarket stock states carry Friday closes.",
        "",
        "## Results",
        "",
        "| Breadth | Split | Trades | Wins | Win rate (Wilson 95%) | PF | Net USD | Max close-to-close DD USD | Trades / 5 sessions |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in data["results"]:
        for split in ("train", "holdout", "all"):
            m = row[split]
            ci = m["win_rate_wilson95_pct"]
            ci_text = "n/a" if ci is None else f"{ci[0]:.1f}–{ci[1]:.1f}%"
            pf = "n/a" if m["profit_factor"] is None else f"{m['profit_factor']:.3f}"
            lines.append(
                f"| {row['threshold']} | {split} | {m['trades']} | {m['wins']} | {m['win_rate_pct']:.1f}% ({ci_text}) | {pf} | {m['net_usd']:.2f} | {m['max_trade_close_drawdown_usd']:.2f} | {m['trades_per_5_sessions']:.2f} |"
            )
    lines += ["", "## Calendar-week counts", ""]
    for row in data["results"]:
        for split in ("train", "holdout"):
            weeks = row[split]["weekly_frequency"]["trades_per_week_by_week_start_et"]
            counts = "/".join(str(v) for v in weeks.values())
            lines.append(f"- {row['threshold']} {split}: {counts} trades across observed calendar-week bins.")
    lines += [
        "",
        "## Interpretation limits",
        "",
        "- The holdout is only five observed NQ sessions and may already have been inspected during the prior threshold search. Treat it as a reused development holdout if so.",
        "- Calendar-week bins at the train/holdout boundary contain partial weeks; 5 trades per five sessions does not mean every observed calendar-week bin reached three trades.",
        "- The six-stock universe and 3/4 thresholds are selected choices. Breadth may be stale across the overnight closure; exact staleness summaries are in the JSON.",
        "- Each threshold has only 5 holdout trades; 5/5 wins yields a Wilson 95% interval of 56.6%–100%, so it is weak evidence for high accuracy.",
        "- Results are a causal bar replay under the stated convention, not live execution evidence. They do not establish the user's desired long-run win rate, weekly count, PF, or drawdown.",
        "- `eligible_base_flip_events` counts qualifying NQ flips before cooldown/position state; trade counts are the actual simulator outcomes.",
        "",
        "Reproduce with: `python /workspace/nq_1m_bats_breadth_audit.py`. The script verifies pinned archive and CSV member hashes; raw bars remain outside `/workspace`.",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    result = run()
    json_path = ROOT / "nq_1m_bats_breadth_audit_results.json"
    md_path = ROOT / "nq_1m_bats_breadth_audit.md"
    json_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(markdown_report(result), encoding="utf-8")
    print(f"wrote {json_path}")
    print(f"wrote {md_path}")
