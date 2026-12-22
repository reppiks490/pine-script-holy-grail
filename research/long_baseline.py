"""Fixed development-only NQ/MNQ replay. No search, raw bar export or Pine execution."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import astuple
from datetime import date, datetime, time, timedelta
import hashlib
from itertools import groupby
import json
import math
from pathlib import Path
from statistics import mean, pstdev

import icarus_1m_st_mtf_grid as grid
import nq_1m_supertrend_ride_research as rr
from icarus_pine_order_model_replay import wilson_interval


REPO = Path(__file__).resolve().parents[1]
DEFAULT_DATA = REPO.parent / "nq-public-research" / "development"
OUTPUT = Path(__file__).with_suffix(".json")
HANDOFF = REPO / "handoffs" / "2026-12-22_long_baseline.md"
START, END = date(2024, 9, 23), date(2025, 11, 7)
SPLIT = date(2025, 10, 1)
EQUITY = 100_000
FEE = 2.50
POINT_VALUES = {"NQ": 20, "MNQ": 2}
# Local RTH exceptions observed on both tapes, fixed before scoring. A zero
# means no 09:30–16:00 RTH bars, not necessarily an entire futures closure.
EXCEPTIONS = {
    "2024-11-28": (780, "Thanksgiving"),
    "2024-11-29": (795, "Friday after Thanksgiving"),
    "2024-12-24": (795, "Christmas Eve"),
    "2024-12-25": (0, "Christmas"),
    "2025-01-01": (0, "New Year’s Day"),
    "2025-01-09": (0, "National Day of Mourning"),
    "2025-01-20": (780, "Martin Luther King Jr. Day"),
    "2025-02-17": (780, "Presidents Day"),
    "2025-04-18": (0, "Good Friday"),
    "2025-05-26": (780, "Memorial Day"),
    "2025-06-19": (780, "Juneteenth"),
    "2025-07-03": (795, "Day before Independence Day"),
    "2025-07-04": (780, "Independence Day"),
    "2025-09-01": (780, "Labor Day"),
}
EARLY = {date.fromisoformat(d): m for d, (m, _) in EXCEPTIONS.items() if m}
WEEKDAYS = [START + timedelta(days=i) for i in range((END - START).days + 1) if i % 7 < 5]
SESSIONS = {d: EXCEPTIONS.get(d.isoformat(), (960, ""))[0] for d in WEEKDAYS}
DAYS = [d for d in WEEKDAYS if SESSIONS[d]]


def clock(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def week(day: date) -> str:
    return day.strftime("%G-W%V")


def coverage(bars: list[rr.Bar]) -> tuple[dict, dict]:
    actual = defaultdict(set)
    for bar in bars:
        local = rr.et_datetime(bar.ts)
        actual[local.date()].add(local.hour * 60 + local.minute)
    gaps, weeks = {}, {}
    for d in WEEKDAYS:
        row = weeks.setdefault(week(d), {"scheduled_sessions": 0, "covered_sessions": 0,
                                         "exception_dates": [], "coverage": "complete"})
        if d.isoformat() in EXCEPTIONS:
            row["exception_dates"].append(d.isoformat())
        expected = set(range(570, SESSIONS[d]))
        row["scheduled_sessions"] += int(bool(expected))
        if actual[d] - expected:
            raise ValueError(f"Unscheduled RTH minutes on {d}. Check the dated schedule.")
        missing = expected - actual[d]
        if missing:
            gaps[d.isoformat()] = [clock(m) for m in sorted(missing)]
            row["coverage"] = "undercovered"
        elif expected:
            row["covered_sessions"] += 1
    return gaps, weeks


def drawdown(marks, point_value: int) -> dict:
    """Peak-to-trough dollars and percent, each measured against its own running peak."""
    peak, dollars, pct = EQUITY, 0.0, 0.0
    for value in marks:
        peak = max(peak, value)
        dollars = max(dollars, peak - value)
        pct = max(pct, 100 * (peak - value) / peak)
    return {"usd": dollars, "points": dollars / point_value, "pct": pct}


def risk(trades: list[rr.Trade], rth: list[rr.Bar], point_value: int) -> dict:
    daily = Counter()
    balance, closes, marked = EQUITY, [], []
    timestamps = [bar.ts for bar in rth]
    for trade in trades:
        day = rr.et_datetime(trade.exit_ts).date()
        if day != rr.et_datetime(trade.entry_ts).date() or day not in DAYS:
            raise ValueError("Unexpected carry or out-of-window trade")
        daily[day] += trade.pnl
        # Stop and target timestamps denote the exit minute's open. At the
        # terminal session close the last mark is the realized, slipped fill.
        exit_minute = trade.exit_ts - (60 if trade.exit_reason == "session_close" else 0)
        for i in range(bisect_left(timestamps, trade.entry_ts), bisect_left(timestamps, exit_minute)):
            marked.append(balance + (rth[i].c - trade.entry_price) * trade.direction * point_value - FEE)
        balance += trade.pnl
        closes.append(balance)
        marked.append(balance)
    balance, day_closes, returns = EQUITY, [], []
    for d in DAYS:
        returns.append(daily[d] / balance)
        balance += daily[d]
        day_closes.append(balance)
    daily_dd = drawdown(day_closes, point_value)
    avg = mean(returns)
    sigma = pstdev(returns)
    downside = math.sqrt(mean(min(x, 0) ** 2 for x in returns))
    annual_growth = (balance / EQUITY) ** (252 / len(DAYS)) - 1
    return {
        "trade_close_dd": drawdown(closes, point_value),
        "one_minute_close_and_realized_dd": drawdown(marked, point_value),
        "session_close_dd": daily_dd,
        "sharpe_252": avg * math.sqrt(252) / sigma if sigma else None,
        "sortino_252": avg * math.sqrt(252) / downside if downside else None,
        "calmar_252": annual_growth / (daily_dd["pct"] / 100) if daily_dd["pct"] else None,
        "worst_session_usd": min(daily[d] for d in DAYS),
        "worst_trade_usd": min((t.pnl for t in trades), default=None),
        "longest_loss_streak": max((sum(1 for _ in group) for loss, group in
                                    groupby(trades, lambda t: t.pnl < 0) if loss), default=0),
    }


def summarize(trades: list[rr.Trade], days: list[date]) -> dict:
    m = rr.metrics(trades, None, None, days)
    m["scratches"] = m["trades"] - m["wins"] - m["losses"]
    m["wilson_95_pct"] = wilson_interval(m["wins"], m["trades"])
    m["payoff_ratio"] = m["average_win_usd"] / abs(m["average_loss_usd"]) if m["losses"] else None
    return m


def score(trades: list[rr.Trade], rth: list[rr.Bar], weeks: dict, value: int, ticks: int) -> dict:
    m = summarize(trades, DAYS)
    counts = Counter(week(rr.et_datetime(t.exit_ts).date()) for t in trades)
    for k, row in weeks.items():
        row[f"completed_trades_{ticks}_ticks"] = counts[k]
    covered = [counts[k] for k, row in weeks.items() if row["coverage"] == "complete"]
    regular = [counts[k] for k, row in weeks.items()
               if row["coverage"] == "complete" and not row["exception_dates"]]
    by_split = {}
    for label, before in (("before_2025_10_01", True), ("from_2025_10_01", False)):
        selected = [t for t in trades if (rr.et_datetime(t.exit_ts).date() < SPLIT) == before]
        by_split[label] = summarize(selected, [d for d in DAYS if (d < SPLIT) == before])
    return {
        **m, **grid.spacing(trades), **risk(trades, rth, value),
        "splits": by_split,
        "trade_ledger_sha256": hashlib.sha256(json.dumps([astuple(t) for t in trades]).encode()).hexdigest(),
        "frequency": {
            "calendar_weeks": len(weeks),
            "zero_trade_weeks": sum(counts[k] == 0 for k in weeks),
            "covered_weeks": len(covered),
            "covered_weeks_at_least_3": sum(n >= 3 for n in covered),
            "minimum_covered_week_trades": min(covered, default=None),
            "covered_regular_five_day_weeks": len(regular),
            "covered_regular_five_day_weeks_at_least_3": sum(n >= 3 for n in regular),
            "weekly_floor_met": bool(covered) and all(n >= 3 for n in covered),
            "trades_per_52_calendar_weeks": len(trades) * 52 / len(weeks),
        },
    }


def replay(path: Path, symbol: str) -> dict:
    bars, source = rr.load_bars(path)
    # Discard the generic helper's unrelated archive label and machine path.
    del source["archive_member"], source["path"]
    source["file"] = path.name
    source["off_tick_values"] = source.pop("off_nq_tick_ohlc_values")
    if source["ohlc_violations"] or source["off_tick_values"] or any(b.ts % 60 for b in bars):
        raise ValueError(f"Invalid prices or minute timestamps for {symbol}")
    begin = int(datetime.combine(START, time(), rr.ET).timestamp())
    finish = int(datetime.combine(END, time(16), rr.ET).timestamp())
    bars = [b for b in bars if b.ts < finish]
    source["prior_context_bars"] = sum(b.ts < begin for b in bars)
    source["bars_used_with_warmup"] = len(bars)
    if not source["prior_context_bars"]:
        raise ValueError("Prior ETH warmup is required")
    rth = [b for b in bars if b.ts >= begin and rr.is_rth(b.ts)]
    gaps, weeks = coverage(rth)
    # Reconstruct the extended-session contexts before restricting the chart.
    ha20 = rr.heikin_ashi_bars(grid.aggregate_utc(bars, 20))
    std60 = grid.aggregate_utc(bars, 60)
    signals, context = grid.build_signals(bars, ha20, std60, 14, 3.5)
    cases = {}
    for ticks in (2, 4):
        trades = rr.simulate_pine_order_model(
            rth, signals, context, target_pts=20, max_risk_pts=80, gates=(20,),
            slippage_ticks=ticks, point_value=POINT_VALUES[symbol], commission_per_side=FEE,
            cooldown_minutes=360, chart_session="rth", session_close_overrides=EARLY)
        cases[str(ticks)] = score(trades, rth, weeks, POINT_VALUES[symbol], ticks)
    return {"source": source, "point_value_usd": POINT_VALUES[symbol], "rth_minutes": len(rth),
            "missing_rth_minutes_et": gaps, "weeks": weeks, "slippage_ticks": cases}


def make_report(result: dict) -> str:
    runs = result["instruments"]
    rows = [(symbol, ticks, metrics) for symbol, data in runs.items()
            for ticks, metrics in data["slippage_ticks"].items()]
    base = runs["NQ"]["slippage_ticks"]["2"]
    losses = sum(m["net_usd"] < 0 for _, _, m in rows)
    below_floor = sum(m["win_rate_pct"] < 92 for _, _, m in rows)
    poor_payoff = sum(abs(m["average_loss_usd"]) > 2 * m["average_win_usd"] for _, _, m in rows)
    decision = "Reject the fixed candidate." if losses or below_floor else "Independent validation required."
    lines = [
        "# Fixed Supertrend candidate on longer NQ and MNQ development data",
        "",
        f"**{decision}** Across the {len(rows)} instrument and cost combinations, {losses} lost money, "
        f"{below_floor} fell below 92% wins and {poor_payoff} had average losses more than twice the average win. "
        "The feeds cover the same underlying market and dates, so pooling them would overstate the evidence.",
        "",
        f"The scoring window runs from {START} through {END} inclusive, with {len(DAYS)} scheduled RTH dates. "
        "Earlier extended-hours bars initialize the indicators. All periods here are development data.",
        "",
        "## Full-window results",
        "",
        "Slippage is in adverse ticks per market or stop fill. PF uses net trade outcomes. Dollar figures are USD.",
        "",
        "| Contract | Ticks | Wins / trades | Win rate (Wilson 95%) | PF | Net | Mean win / loss | Expectancy | Weeks ≥3 / covered |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for symbol, ticks, m in rows:
        lo, hi = m["wilson_95_pct"]
        f = m["frequency"]
        lines.append(f"| {symbol} | {ticks} | {m['wins']}/{m['trades']} | {m['win_rate_pct']:.2f}% "
                     f"({lo:.2f}–{hi:.2f}%) | {m['profit_factor']:.4f} | {m['net_usd']:,.2f} | "
                     f"{m['average_win_usd']:.2f} / {m['average_loss_usd']:.2f} | "
                     f"{m['expectancy_usd_per_trade']:.2f} | {f['covered_weeks_at_least_3']}/{f['covered_weeks']} |")
    lines += [
        "",
        "## Chronological development splits",
        "",
        f"The historical cutoff is {SPLIT} UTC. Each RTH date falls entirely on one side of it.",
        "",
        "| Contract | Ticks | Before cutoff, wins / trades | PF | Net | From cutoff, wins / trades | PF | Net |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for symbol, ticks, m in rows:
        a, b = m["splits"].values()
        lines.append(f"| {symbol} | {ticks} | {a['wins']}/{a['trades']} | {a['profit_factor']:.4f} | "
                     f"{a['net_usd']:,.2f} | {b['wins']}/{b['trades']} | {b['profit_factor']:.4f} | {b['net_usd']:,.2f} |")
    lines += [
        "",
        "## Equity risk",
        "",
        "| Contract | Ticks | Trade-close DD | Session-close DD | 1m marked DD | Sharpe | Sortino | Calmar |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for symbol, ticks, m in rows:
        marked = m["one_minute_close_and_realized_dd"]
        lines.append(f"| {symbol} | {ticks} | {m['trade_close_dd']['usd']:,.2f} | {m['session_close_dd']['usd']:,.2f} | "
                     f"{marked['usd']:,.2f} ({marked['pct']:.2f}%) | {m['sharpe_252']:.2f} | "
                     f"{m['sortino_252']:.2f} | {m['calmar_252']:.2f} |")
    lines += [
        "",
        result["risk_basis"],
        "",
        "## Coverage and frequency",
        "",
        f"All {base['frequency']['calendar_weeks']} Monday–Friday weeks are counted, including any with no trades. "
        "The weekly floor uses weeks with every scheduled minute. Dated exceptions follow both feeds, "
        "without independent verification against an exchange calendar. January 9, 2025 has bars through 09:29 ET only before the break.",
        "",
        "| Local RTH exception | Dates |",
        "|---|---|",
    ]
    for minutes in (780, 795, 0):
        label = clock(minutes) + " ET close" if minutes else "No RTH"
        dates = ", ".join(d for d, (m, _) in EXCEPTIONS.items() if m == minutes)
        lines.append(f"| {label} | {dates} |")
    lines += [
        "",
        "Weeks missing any scheduled minutes stay in P&L and the ledger but drop out of the weekly floor calculation. "
        "Missing extended-session bars can affect reconstructed indicators even when RTH coverage is complete.",
        "",
    ]
    for symbol, data in runs.items():
        for day, minutes in data["missing_rth_minutes_et"].items():
            lines.append(f"- {symbol} lacks {', '.join(minutes)} ET on {day} ({week(date.fromisoformat(day))}).")
    lines += [
        "",
        "The working range is 160–200 trades per year. The pace column scales all observed trades over calendar weeks.",
        "",
        "| Contract | Ticks | Minimum in covered weeks | Zero-trade weeks | Trades / 52 weeks | Shortest same-day gap (min) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for symbol, ticks, m in rows:
        f = m["frequency"]
        lines.append(f"| {symbol} | {ticks} | {f['minimum_covered_week_trades']} | {f['zero_trade_weeks']} | "
                     f"{f['trades_per_52_calendar_weeks']:.1f} | {m['minimum_same_day_gap_minutes']:.0f} |")
    lines += [
        "",
        "## Model and limits",
        "",
        result["execution"],
        "",
        result["margin"],
        "",
        result["sources"],
        "",
        "## Reproduction",
        "",
        "Run from the repository root with the prepared development files in one directory.",
        "",
        "```sh",
        "python -B research/long_baseline.py --data-dir ../nq-public-research/development",
        "```",
        "",
        "| Prepared file | SHA-256 |",
        "|---|---|",
    ]
    for data in runs.values():
        source = data["source"]
        lines.append(f"| `{source['file']}` | `{source['sha256']}` |")
    lines += [
        "",
        "The [JSON](../research/long_baseline.json) includes complete weekly counts, source and trade-ledger digests, "
        "exit counts, spacing, payoff, loss streaks, split intervals and drawdown in dollars, points and percent. "
        "The [runner](../research/long_baseline.py) publishes aggregates only.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA,
                        help="Directory containing the two prepared development files nq_1m.csv and mnq_1m.csv")
    args = parser.parse_args()
    result = {
        "status": "Fixed candidate, development data only. No optimization or forward evaluation.",
        "window_et_inclusive": [START.isoformat(), END.isoformat()],
        "chronological_split_utc": SPLIT.isoformat(),
        "original_pine_before_margin_change_sha256": "b48be3d0ffc38d442d859f7f50165a393247b36e0437cab965a76cc5dd316b1b",
        "python_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                          (Path(__file__), Path(grid.__file__), Path(rr.__file__),
                           Path(__file__).with_name("icarus_pine_order_model_replay.py"))},
        "sources": "NQ is labelled continuous adjusted. Back-adjustment is inferred and the roll formula is unverified. "
                   "MNQ uses Branden Morris outright contracts selected by highest previous-session volume. "
                   "Roll discontinuities and differing adjustment policies may affect indicators. "
                   "No additional adjustment or synthetic bars were applied. Neither feed establishes TradingView parity.",
        "execution": "The Python model uses extended-session standard 1m Supertrend(14, 3.5) flips and the last completed "
                     "20m Heikin Ashi direction. UTC-aligned 20m HA and 60m standard bars are rebuilt from available minutes. "
                     "Only the 20m direction gates entries. Market orders fill at the next available RTH bar open. "
                     "Opposite flips can close positions even when reversal is blocked. "
                     "The model cancels orders and flattens at the dated session close. "
                     "One contract targets 20 points with an 80-point initial risk cap and 360-minute submission spacing. "
                     "The first bracket uses a two-tick projection in both cases. Later stops rebase to the fill and trail. "
                     "Same-minute ties use stop first. Touched targets assume limit fills. Market and stop fills incur two "
                     "or four ticks of 0.25 points, plus $2.50 commission per side on every trade. "
                     "NQ uses $20 per point and MNQ uses $2. TradingView compilation, queue position and broker fills remain unverified.",
        "margin": "P&L assumes sufficient capital and margin for every one-contract fill. "
                  "The pre-fix Pine v6 declaration inherited 100% margin, which would block NQ entries at $100,000 on these dates. "
                  "Python does not simulate margin rejection, liquidation or broker requirements.",
        "risk_basis": "Equity starts at $100,000. Minute marks include open P&L less entry commission and realized fills. "
                      "They omit intraminute extremes. Daily returns include zero-trade sessions. Sharpe uses population "
                      "volatility and Sortino uses downside RMS against zero, both annualized over 252 sessions. "
                      "Calmar divides compounded annual growth by maximum session-close percentage drawdown.",
        "schedule": {
            "basis": "Observed local RTH schedule, weekdays 09:30–16:00 America/New_York. Exchange calendar unverified.",
            "exceptions": {d: {"close_et": clock(m) if m else None, "occasion": label}
                           for d, (m, label) in EXCEPTIONS.items()},
            "denominator": "Require all scheduled RTH minutes for weekly floor. Retain incomplete weeks in trade metrics.",
        },
        "instruments": {s: replay(args.data_dir / f"{s.lower()}_1m.csv", s) for s in POINT_VALUES},
    }
    report = make_report(result)
    OUTPUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    HANDOFF.write_text(report, encoding="utf-8")
    print(f"Wrote {OUTPUT.name} and {HANDOFF.name}")


if __name__ == "__main__":
    main()
