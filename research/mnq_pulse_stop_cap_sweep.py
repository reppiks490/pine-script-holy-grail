"""SUPERSEDED historical stop-cap attempt; do not use as PULSE evidence.

The old runner never updated ``PulseStrategy.paused``, so it failed to enforce
its stated four-hour entry gap. It also substituted EMA/PERCENTRANK context for
the PULSE Supertrend/DMI context. Corrected results are produced by
``pulse_stop_cap_current_engine_replay.py``. This file remains only to preserve
the audit trail for the superseded aggregate artifact.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, "/workspace/icarus-engine")
from icarus_engine.emulator import Emulator
from icarus_engine.pine.ta import ATR, EMA, PERCENTRANK
from icarus_engine.pine.timeframe import Aggregator, Bar
from icarus_engine.strategy.inputs import Inputs
from icarus_engine.strategy.pulse import PulseStrategy


DATA = Path("/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv")
OUT = Path("/workspace/mnq_pulse_stop_cap_sweep_20261222.json")
MD = Path("/workspace/mnq_pulse_stop_cap_sweep_20261222.md")
ET = ZoneInfo("America/New_York")
STOP_CAPS = (20, 40, 60, 80, 100)


def load_source() -> tuple[list[Bar], str]:
    blob = DATA.read_bytes()
    rows = csv.DictReader(blob.decode("utf-8-sig").splitlines())
    out: list[Bar] = []
    for row in rows:
        # This file stores 5m bar close times. The Pine port expects bar opens.
        ts = int(datetime.fromisoformat(row["ts"].replace("Z", "+00:00")).timestamp()) - 300
        out.append(Bar(ts, float(row["open"]), float(row["high"]),
                       float(row["low"]), float(row["close"]), float(row["volume"])))
    return out, hashlib.sha256(blob).hexdigest()


def resample(source: list[Bar], minutes: int, source_minutes: int = 5) -> list[Bar]:
    agg = Aggregator(minutes)
    out: list[Bar] = []
    for bar in source:
        out.extend(agg.push(bar, source_minutes))
    return out


class Track:
    """Causal EMA direction and ATR percentile track indexed by close time."""

    def __init__(self, bars: list[Bar], minutes: int):
        self.close_times: list[int] = []
        self.directions: list[float] = []
        self.regimes: list[float] = []
        self.flip_ages: list[float] = []
        ema, atr, rank = EMA(20), ATR(14), PERCENTRANK(200)
        previous, age = 0.0, 0.0
        for bar in bars:
            mean = ema.update(bar.c)
            percentile = rank.update(atr.update(bar.h, bar.l, bar.c))
            direction = 0.0 if math.isnan(mean) else (1.0 if bar.c > mean else -1.0)
            age = 0.0 if direction != previous else age + 1.0
            previous = direction
            self.close_times.append(bar.ts + minutes * 60)
            self.directions.append(direction)
            self.regimes.append(percentile / 100.0 if not math.isnan(percentile) else 0.5)
            self.flip_ages.append(age)

    def at(self, timestamp: int) -> tuple[float, float, float]:
        index = bisect.bisect_right(self.close_times, timestamp) - 1
        if index < 0:
            return 0.0, 0.5, 0.0
        return self.directions[index], self.regimes[index], self.flip_ages[index]


def make_context(bars5: list[Bar]):
    # Same five HTF periods and 5m LTF available from the prior replay; 2m data
    # cannot be reconstructed from 5m OHLC and is neutral rather than fabricated.
    htf = [Track(resample(bars5, n), n) for n in (60, 240, 1440, 7200, 30240)]
    ltf5 = Track(bars5, 5)
    return htf, ltf5


def run_one(chart: list[Bar], htf_tracks: list[Track], ltf5: Track, stop_pts: int) -> dict:
    inp = Inputs(
        tp1_pts=13, tp2_pts=39, sl_pts=stop_pts, tp1_split_pct=50,
        qty_contracts=1, point_value=20.0, tpsl_mode="Fixed Points",
        evo_mode="Evolved", evo_signal_source="Standard",
        use_tide=False, use_adaptive_threshold=False, conf_min_votes=5,
        use_cycle=False, use_session_bias=False, overnight_context_end="0830",
        arm_max_chase_atr=0.75, use_session=True, use_entry_window=True,
        use_eod_flat=True, min_entry_gap_minutes=240,
    )
    # One NQ-equivalent contract: $20/point, $2.50 per side, 2 tick slippage.
    em = Emulator(100_000.0, 2.50, 0.25, 20.0, slippage_ticks=2)
    strategy = PulseStrategy(inp, em, mintick=0.25, tf_minutes=10)
    for index, bar in enumerate(chart):
        em.process_bar(bar, index)
        context_htf = [(track.at(bar.ts)[0], track.at(bar.ts)[1]) for track in htf_tracks]
        direction, regime, age = ltf5.at(bar.ts)
        context_ltf = [(0.0, 10.0, 0.5), (direction, age, regime)]
        strategy.on_bar(bar, index, context_htf, context_ltf)
    return {
        "closed": list(em.closed),
        "signals": sum(event.get("kind") == "signal" for event in strategy.events),
    }


def metric(closed: list, bar_lo: int, bar_hi: int) -> tuple[dict, list]:
    rows = [trade for trade in closed if bar_lo <= trade.entry_bar < bar_hi]
    n = len(rows)
    wins = [trade.profit for trade in rows if trade.profit > 0]
    losses = [trade.profit for trade in rows if trade.profit < 0]
    net = sum(trade.profit for trade in rows)
    gross_win = sum(wins)
    gross_loss = -sum(losses)
    equity = peak = drawdown = 0.0
    for trade in rows:
        equity += trade.profit
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    result = {
        "trades": n,
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": round(100.0 * len(wins) / n, 4) if n else 0.0,
        "profit_factor": round(gross_win / gross_loss, 6) if gross_loss else None,
        "net_usd": round(net, 2),
        "max_closed_trade_drawdown_usd": round(drawdown, 2),
        "average_win_usd": round(statistics.fmean(wins), 2) if wins else 0.0,
        "average_loss_usd": round(statistics.fmean(losses), 2) if losses else 0.0,
    }
    return result, rows


def weekly(rows: list, lo: int, hi: int) -> dict:
    weeks: dict[tuple[int, int], int] = defaultdict(int)
    for trade in rows:
        if not (lo <= trade.entry_bar < hi):
            continue
        date = datetime.fromtimestamp(trade.entry_ts, timezone.utc).astimezone(ET).date()
        iso = date.isocalendar()
        weeks[(iso.year, iso.week)] += 1
    values = list(weeks.values())
    return {
        "active_weeks": len(values),
        "median_trades_per_active_week": statistics.median(values) if values else 0,
        "mean_trades_per_active_week": round(statistics.fmean(values), 4) if values else 0.0,
        "active_weeks_below_3": sum(value < 3 for value in values),
        "active_week_min": min(values) if values else 0,
        "active_week_max": max(values) if values else 0,
        "counts": {f"{year}-W{week:02d}": count for (year, week), count in sorted(weeks.items())},
    }


def risk_ratios(rows: list, lo: int, hi: int, chart: list[Bar]) -> dict:
    """Daily RTH risk metrics with zero-trade dates retained in the series."""
    rth_dates: set = set()
    for index in range(lo, hi):
        local = datetime.fromtimestamp(chart[index].ts, timezone.utc).astimezone(ET)
        minute = local.hour * 60 + local.minute
        if 9 * 60 + 30 <= minute < 16 * 60:
            rth_dates.add(local.date())
    daily_pnl = {date: 0.0 for date in sorted(rth_dates)}
    selected = [trade for trade in rows if lo <= trade.entry_bar < hi]
    for trade in selected:
        entry_date = datetime.fromtimestamp(trade.entry_ts, timezone.utc).astimezone(ET).date()
        if entry_date in daily_pnl:
            daily_pnl[entry_date] += trade.profit
    returns = [pnl / 100_000.0 for pnl in daily_pnl.values()]
    n = len(returns)
    mean_return = statistics.fmean(returns) if returns else 0.0
    sample_sd = statistics.stdev(returns) if n > 1 else 0.0
    downside_dev = math.sqrt(sum(min(value, 0.0) ** 2 for value in returns) / n) if n else 0.0
    sharpe = (mean_return / sample_sd * math.sqrt(252.0)) if sample_sd else None
    sortino = (mean_return / downside_dev * math.sqrt(252.0)) if downside_dev else None
    net = sum(daily_pnl.values())
    start_equity = 100_000.0
    ending_equity = start_equity + net
    annualized_geo = ((ending_equity / start_equity) ** (252.0 / n) - 1.0) if n and ending_equity > 0 else None

    equity = peak = start_equity
    max_drawdown = max_drawdown_fraction = 0.0
    for trade in sorted(selected, key=lambda item: (item.exit_ts, item.entry_ts)):
        equity += trade.profit
        peak = max(peak, equity)
        drawdown = peak - equity
        max_drawdown = max(max_drawdown, drawdown)
        if peak > 0:
            max_drawdown_fraction = max(max_drawdown_fraction, drawdown / peak)
    calmar = annualized_geo / max_drawdown_fraction if annualized_geo is not None and max_drawdown_fraction > 0 else None
    return {
        "rth_sessions_in_series": n,
        "zero_trade_rth_sessions": sum(value == 0.0 for value in daily_pnl.values()),
        "mean_daily_return_pct": round(mean_return * 100.0, 6),
        "sample_daily_volatility_pct": round(sample_sd * 100.0, 6),
        "daily_downside_deviation_pct_target_0": round(downside_dev * 100.0, 6),
        "sharpe_annualized_sqrt252": round(sharpe, 6) if sharpe is not None else None,
        "sortino_annualized_sqrt252": round(sortino, 6) if sortino is not None else None,
        "annualized_geometric_return_pct": round(annualized_geo * 100.0, 6) if annualized_geo is not None else None,
        "trade_close_max_drawdown_usd": round(max_drawdown, 2),
        "trade_close_max_drawdown_fraction_of_peak": round(max_drawdown_fraction, 8),
        "calmar_annualized": round(calmar, 6) if calmar is not None else None,
        "fixed_starting_equity_usd": start_equity,
        "ending_equity_usd": round(ending_equity, 2),
    }


def main() -> None:
    bars5, source_sha = load_source()
    chart = resample(bars5, 10)
    htf_tracks, ltf5 = make_context(bars5)
    midpoint = len(chart) // 2
    configs = []
    for stop in STOP_CAPS:
        replay = run_one(chart, htf_tracks, ltf5, stop)
        closed = replay["closed"]
        full, all_rows = metric(closed, 0, len(chart))
        early, _ = metric(closed, 0, midpoint)
        late, _ = metric(closed, midpoint, len(chart))
        configs.append({
            "stop_cap_points": stop,
            "signals": replay["signals"],
            "metrics": {
                "full": {**full, "weekly_frequency": weekly(all_rows, 0, len(chart)),
                         "risk_ratios": risk_ratios(all_rows, 0, len(chart), chart)},
                "early_half": {**early, "weekly_frequency": weekly(all_rows, 0, midpoint),
                               "risk_ratios": risk_ratios(all_rows, 0, midpoint, chart)},
                "late_half": {**late, "weekly_frequency": weekly(all_rows, midpoint, len(chart)),
                              "risk_ratios": risk_ratios(all_rows, midpoint, len(chart), chart)},
            },
        })
        print(f"stop {stop:3d}: full n={full['trades']:3d}, win={full['win_rate_pct']:6.2f}%, "
              f"PF={full['profit_factor']}, net=${full['net_usd']:,.2f}, "
              f"DD=${full['max_closed_trade_drawdown_usd']:,.2f}", flush=True)

    payload = {
        "title": "Frozen PULSE 10m stop-cap sweep",
        "source": {
            "path": str(DATA),
            "sha256": source_sha,
            "bars_5m": len(bars5),
            "bars_10m": len(chart),
            "first_10m_bar_open_utc": datetime.fromtimestamp(chart[0].ts, timezone.utc).isoformat(),
            "last_10m_bar_open_utc": datetime.fromtimestamp(chart[-1].ts, timezone.utc).isoformat(),
        },
        "method": {
            "signal_profile": "10m PULSE Evolved / Standard OHLC, conf5, TP1 13, TP2 39, qty1 NQ-equivalent",
            "variable": "sl_pts only",
            "stops_points": list(STOP_CAPS),
            "costs": {"point_value_usd": 20, "commission_usd_per_side": 2.5, "slippage_ticks": 2, "tick_size": 0.25},
            "fill_model": "icarus-engine Emulator; market entries next bar open, stop-first path semantics, target limits, EOD/reversal exits as in PulseStrategy",
            "partial_exit_note": "With qty=1, the current Python port assigns all quantity to TP1; TP2 runner is not active. This preserves the previous NQ-equivalent replay semantics.",
            "context": "Causal HTF context from local 5m tape (1h/4h/1d/1w/1M), 5m LTF; 2m LTF neutral because unavailable. Context is read at the chart bar open.",
            "split": "early/late halves by 10m bar count; metrics use entry-bar membership",
            "weekly_frequency": "ISO weeks with at least one trade; zero-trade weeks are not included in the active-week median/min/max",
            "risk_ratio_convention": {
                "daily_pnl_attribution": "Net trade P&L is assigned to the trade entry date in America/New_York.",
                "daily_series": "All observed RTH dates in each bar-count segment, including zero-trade dates; RTH bars are 09:30-16:00 ET opens.",
                "equity": "Fixed $100,000 starting equity; daily return is net daily P&L / $100,000 (no position-size compounding).",
                "split_metrics": "Full, early, and late statistics are computed separately; early/late each start from a fresh $100,000 equity base and use their own RTH-date series.",
                "sharpe": "mean(daily returns) / sample stdev(daily returns) * sqrt(252).",
                "sortino": "mean(daily returns) / sqrt(mean(min(daily return, 0)^2)) * sqrt(252), target return 0.",
                "calmar": "annualized geometric return ((ending equity / $100,000)^(252 / RTH session count) - 1) / max trade-close drawdown fraction; drawdown is relative to prior equity peak including initial equity.",
            },
            "unavailable": "No 2m lower-timeframe bars in this long tape; precise parity with the stored NQ replay is not claimed.",
        },
        "runs": configs,
    }
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# Frozen PULSE stop-cap sweep on MNQ 5m tape", "",
        "## Scope", "",
        f"The only varied strategy input is initial `sl_pts`: `{', '.join(map(str, STOP_CAPS))}` points.",
        f"Source: `{DATA.name}` ({len(bars5):,} 5m bars; {len(chart):,} aggregated 10m bars; SHA-256 `{source_sha}`).",
        "Execution uses one NQ-equivalent contract ($20/point), $2.50 per side, 2 ticks of adverse slippage, and the same frozen 13/39 target, conf5, 240-minute spacing, session, entry-window, and EOD settings as the prior replay.",
        "The one-contract engine path assigns the whole position to TP1, so the TP2 runner is inactive. Causal HTF/5m context is rebuilt from the source; the 2m LTF slot is neutral because 2m data is unavailable.",
        "Early/late are equal halves by 10m bar count. Weekly summaries report active ISO weeks; zero-trade weeks are omitted from active-week medians.", "",
        "## Results", "",
        "| Stop cap | Split | Trades | Win rate | PF | Net | Max DD | Avg win | Avg loss | Active weeks | Median / week | Weeks <3 |",
        "|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for run in configs:
        stop = run["stop_cap_points"]
        for label, key in (("Full", "full"), ("Early", "early_half"), ("Late", "late_half")):
            m = run["metrics"][key]
            w = m["weekly_frequency"]
            pf = "∞" if m["profit_factor"] is None else f"{m['profit_factor']:.3f}"
            lines.append(
                f"| {stop} | {label} | {m['trades']} | {m['win_rate_pct']:.2f}% | {pf} | "
                f"${m['net_usd']:,.0f} | ${m['max_closed_trade_drawdown_usd']:,.0f} | "
                f"${m['average_win_usd']:,.2f} | ${m['average_loss_usd']:,.2f} | "
                f"{w['active_weeks']} | {w['median_trades_per_active_week']} | {w['active_weeks_below_3']} |"
            )
    lines += ["", "## Reproduction", "", "```bash", "python /workspace/mnq_pulse_stop_cap_sweep.py", "```", "",
              "## Daily risk ratios", "",
              "Daily P&L is attributed to each trade's entry date in ET. The return series includes every observed RTH date in each segment, including zero-trade dates, uses fixed $100,000 starting equity, and annualizes Sharpe/Sortino with sqrt(252). Early/late ratios are recomputed on their own 257-session slices and each segment restarts at $100,000. Sortino target return is zero. Calmar uses annualized geometric return divided by trade-close max drawdown as a fraction of prior peak equity.", "",
              "| Stop cap | Split | RTH dates | Sharpe | Sortino | Annual geo return | Max DD / peak | Calmar |",
              "|---:|:---|---:|---:|---:|---:|---:|---:|"]
    for run in configs:
        for label, key in (("Full", "full"), ("Early", "early_half"), ("Late", "late_half")):
            risk = run["metrics"][key]["risk_ratios"]
            def show(value):
                return "n/a" if value is None else f"{value:.3f}"
            lines.append(
                f"| {run['stop_cap_points']} | {label} | {risk['rth_sessions_in_series']} | "
                f"{show(risk['sharpe_annualized_sqrt252'])} | {show(risk['sortino_annualized_sqrt252'])} | "
                f"{risk['annualized_geometric_return_pct']:.2f}% | "
                f"{risk['trade_close_max_drawdown_fraction_of_peak']:.2%} | {show(risk['calmar_annualized'])} |"
            )
    lines += ["", "Full metrics and per-week trade counts are in the adjacent JSON file. The run does not claim exact parity with the prior NQ replay because 2m LTF history is unavailable and the input tape is MNQ 5m.", ""]
    MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT} and {MD}", flush=True)


if __name__ == "__main__":
    main()
