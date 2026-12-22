"""Replay the saved Free-plan Icarus preset with Pine-order-aligned rules.

This is a development-sample audit, not TradingView broker-emulator parity.
Raw user OHLC exports remain outside the public repository.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import icarus_1m_st_mtf_grid as grid
import nq_1m_supertrend_ride_research as rr


ROOT = Path(os.environ.get("ICARUS_DATA_ROOT", "/workspace")).resolve()
ARCHIVE = ROOT / "user_multi_chart_exports.zip"
PREFIX = "Csv files for different chart types/CME_MINI_DL_NQ1!, "
RAW_PATH = ROOT / "user_nq_chart_exports/NQ1!_1_3.csv"
HA20_PATH = ROOT / "user_nq_chart_exports/NQ1!_9.csv"
ST60_PATH = ROOT / "user_nq_chart_exports/NQ1!_60.csv"
PINE_PATH = Path(__file__).resolve().parents[1] / "pine/icarus_free_1m_supertrend_candidate.pine"
OUTPUT = Path(__file__).resolve().parent / "icarus_pine_order_model_replay_2026-12-22.json"
HANDOFF = Path(__file__).resolve().parents[1] / "handoffs/2026-12-22_pine_order_model_finalist_replay.md"
START_EQUITY = 100_000.0
SESSIONS_PER_YEAR = 252
EARLY_CLOSES = {date(2026, 9, 7): 13 * 60, date(2026, 11, 27): 13 * 60}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def from_member(path: Path, archive: ZipFile, member: str, digest: str):
    bars, info = rr.load_bars(path)
    if hashlib.sha256(archive.read(member)).hexdigest() != info["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {path.name} and {member}")
    source = Path(archive.filename)
    info.update(path=path.relative_to(source.parent).as_posix(), archive_member=member,
                archive_path=source.name, archive_sha256=digest)
    return bars, info


def wilson_interval(wins: int, n: int, z: float = 1.959963984540054) -> list[float] | None:
    if not n:
        return None
    p = wins / n
    z2 = z * z
    den = 1 + z2 / n
    center = (p + z2 / (2 * n)) / den
    half = z * math.sqrt((p * (1 - p) + z2 / (4 * n)) / n) / den
    return [round(100 * (center - half), 2), round(100 * (center + half), 2)]


def summarize(trades: list[rr.Trade], days: list[date], start: date | None,
              end: date | None) -> dict[str, Any]:
    selected = [t for t in trades
                if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
                and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    selected_days = [d for d in days if (start is None or d >= start) and (end is None or d < end)]
    base = rr.metrics(selected, None, None, selected_days)
    base["wilson_95_pct"] = wilson_interval(base["wins"], base["trades"])

    day_pnl = {d: 0.0 for d in selected_days}
    for trade in selected:
        day = rr.et_datetime(trade.entry_ts).date()
        if day in day_pnl:
            day_pnl[day] += trade.pnl
    equity = START_EQUITY
    peak = START_EQUITY
    max_dd = 0.0
    max_dd_pct = 0.0
    daily_returns: list[float] = []
    weekly: Counter[str] = Counter()
    observed_weeks: dict[str, int] = {}
    for day in selected_days:
        weekly_key = f"{day.isocalendar().year}-W{day.isocalendar().week:02d}"
        observed_weeks[weekly_key] = observed_weeks.get(weekly_key, 0) + 1
    for trade in selected:
        day = rr.et_datetime(trade.entry_ts).date()
        weekly_key = f"{day.isocalendar().year}-W{day.isocalendar().week:02d}"
        weekly[weekly_key] += 1
    for day in selected_days:
        daily_return = day_pnl[day] / equity if equity > 0 else 0.0
        daily_returns.append(daily_return)
        equity += day_pnl[day]
        peak = max(peak, equity)
        max_dd = max(max_dd, peak - equity)
        max_dd_pct = max(max_dd_pct, (peak - equity) / peak)
    mean = sum(daily_returns) / len(daily_returns) if daily_returns else 0.0
    stdev = (math.sqrt(sum((x - mean) ** 2 for x in daily_returns) / (len(daily_returns) - 1))
             if len(daily_returns) > 1 else 0.0)
    downside = (math.sqrt(sum(min(x, 0.0) ** 2 for x in daily_returns) / len(daily_returns))
                if daily_returns else 0.0)
    cagr = ((equity / START_EQUITY) ** (SESSIONS_PER_YEAR / len(selected_days)) - 1
            if selected_days and equity > 0 else None)
    complete_week_keys = {k for k, session_count in observed_weeks.items()
                          if session_count == 5}
    base.update({
        "sessions": len(selected_days),
        "trades_per_5_sessions": len(selected) * 5 / len(selected_days) if selected_days else 0.0,
        "sharpe_daily_annualized_252": mean / stdev * math.sqrt(SESSIONS_PER_YEAR) if stdev else None,
        "sortino_daily_annualized_252": mean / downside * math.sqrt(SESSIONS_PER_YEAR) if downside else None,
        "calmar_daily_close_annualized_252": cagr / max_dd_pct if cagr is not None and max_dd_pct else None,
        "max_daily_close_drawdown_usd": max_dd,
        "max_daily_close_drawdown_pct": max_dd_pct * 100,
        "weekly_trade_counts": {k: weekly.get(k, 0) for k in sorted(observed_weeks)},
        "weeks_with_3_or_more_trades": sum(weekly.get(k, 0) >= 3 for k in observed_weeks),
        "observed_weeks": len(observed_weeks),
        "complete_5_session_weeks": len(complete_week_keys),
        "complete_5_session_weeks_with_3_or_more_trades": sum(
            weekly.get(k, 0) >= 3 for k in complete_week_keys),
        "risk_ratio_basis": "Daily net PnL is booked to entry session, zero-trade observed RTH sessions are retained, returns compound from $100,000 starting equity, Sharpe/Sortino annualize at 252 sessions, and Calmar uses compounded annualized return divided by daily-close drawdown. Intraday floating drawdown is not included; estimates on 16 sessions are unstable.",
    })
    return base


def main() -> None:
    digest = sha256(ARCHIVE)
    with ZipFile(ARCHIVE) as archive:
        raw, raw_info = from_member(RAW_PATH, archive, PREFIX + "1 3.csv", digest)
        ha20, ha_info = from_member(HA20_PATH, archive, PREFIX + "9.csv", digest)
        st60, st60_info = from_member(ST60_PATH, archive, PREFIX + "60.csv", digest)
    _, days = rr.rth_calendar(raw)
    if len(days) < 4:
        raise ValueError(f"too few RTH sessions for chronology check: {len(days)}")

    split_index = max(1, min(len(days) - 1, math.floor(0.70 * len(days))))
    split_day = days[split_index]
    signals, st_context = grid.build_signals(raw, ha20, st60, 14, 3.5)
    common = dict(
        target_pts=20.0,
        max_risk_pts=80.0,
        gates=(20,),
        slippage_ticks=2,
        point_value=20.0,
        commission_per_side=2.5,
        cooldown_minutes=360,
        session_close_overrides=EARLY_CLOSES,
    )
    rth_chart_trades = rr.simulate_pine_order_model(raw, signals, st_context, **common)
    extended_chart_trades = rr.simulate_pine_order_model(
        raw, signals, st_context, chart_session="extended", **common)

    source_bundle = {
        "standard_1m": {**raw_info, "sha256": sha256(RAW_PATH)},
        "native_20m_heikin_ashi": {**ha_info, "sha256": sha256(HA20_PATH)},
        "native_60m_standard": {**st60_info, "sha256": sha256(ST60_PATH)},
        "pine_source_sha256": sha256(PINE_PATH),
        "simulator_sha256": sha256(Path(rr.__file__)),
        "signal_builder_sha256": sha256(Path(grid.__file__)),
    }
    splits = {
        "all": summarize(rth_chart_trades, days, None, None),
        "train": summarize(rth_chart_trades, days, days[0], split_day),
        "later_development": summarize(rth_chart_trades, days, split_day, None),
    }
    preopen_sensitivity = {
        "rth_chart_trade_count": len(rth_chart_trades),
        "extended_chart_trade_count": len(extended_chart_trades),
        "rth_chart": summarize(rth_chart_trades, days, None, None),
        "extended_chart": summarize(extended_chart_trades, days, None, None),
        "interpretation": "A 09:29 signal can execute at the 09:30 open only when the strategy has a 09:29 chart bar (extended chart). On a missing close-bar calculation, a pending market order may fill at the next chart open; the model preserves this across RTH/extended bars. The production replay uses the RTH-chart result; the extended-chart case is sensitivity only.",
    }
    result = {
        "status": "development_sample_source_aligned_python_execution_not_tradingview_parity",
        "profile": {
            "chart": "NQ1! standard OHLC 1-minute",
            "signal": "confirmed standard-OHLC 1m Supertrend flip; ATR length 14, factor 3.5",
            "gate": "confirmed 20-minute Heikin Ashi Supertrend direction",
            "target_points": 20.0,
            "max_initial_risk_points": 80.0,
            "cooldown_minutes": 360,
            "entry_chart_session": "RTH bars only; extended-hours data supplies 1m and HTF signal context",
            "early_close_overrides_et": {d.isoformat(): f"{m // 60:02d}:{m % 60:02d}" for d, m in EARLY_CLOSES.items()},
        },
        "costs": {"commission_per_contract_per_side_usd": 2.5,
                  "slippage_ticks_per_market_or_stop_fill": 2,
                  "tick_size_points": 0.25,
                  "nq_point_value_usd": 20.0,
                  "contracts": 1},
        "source": source_bundle,
        "sample": {"rth_sessions": len(days), "first_et": days[0].isoformat(),
                   "last_et": days[-1].isoformat(), "train_sessions": split_index,
                   "later_sessions": len(days) - split_index,
                   "train_last_et": days[split_index - 1].isoformat(),
                   "later_first_et": split_day.isoformat(),
                   "later_split_was_already_used_during_grid_screening": True},
        "execution_rules": [
            "Signals submit at confirmed bar close and fill at the next available RTH open, including after an internal missing-minute gap.",
            "Submission must occur at least one minute before the configured RTH close; pending orders are canceled on the Pine close bar.",
            "No synthetic session exit is added when a chart omits the configured close calculation; pending orders and positions can persist to the next chart open.",
            "Initial entry-bar bracket distances are tick-rounded from signal close and signal Supertrend; surviving positions then rebase from actual fill.",
            "Opposite confirmed flips close at the next available open even if HTF gate or cooldown blocks reversal.",
            "A bracket close observed on a bar blocks a new flat entry from that same bar's flip.",
            "Stop-first resolves same-bar stop/target collisions as a conservative Python OHLC assumption; TradingView's broker emulator is not verified.",
            "RTH-only chart is the primary run; extended chart 09:29 pre-open order behavior is a separate sensitivity.",
        ],
        "rth_chart": splits,
        "preopen_chart_session_sensitivity": preopen_sensitivity,
        "limitations": [
            "Only 16 user-supplied NQ RTH sessions are available; the later five sessions were reused by the 14,400-cell screen and are development data, not a fresh holdout.",
            "The sample cannot establish 160–200 trades/year, stable accuracy, PF, Sharpe, Sortino, Calmar, or low long-run drawdown.",
            "The replay uses standard OHLC bars, modeled costs, and conservative Python stop-first ties; it does not prove Pine compilation, TradingView merge timing, emulator parity, fills, or live profitability.",
            "A position still open at the end of the supplied bars is not emitted as a closed Trade; the supplied finalist tape has an exact eodBar on its scored sessions.",
            "Daily-close drawdown and ratios omit intrabar mark-to-market exposure and are unstable on this short sample.",
        ],
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    m = splits["all"]
    train = splits["train"]
    later = splits["later_development"]
    ext = preopen_sensitivity["extended_chart"]
    lines = [
        "# Pine-order-model replay of the saved Free-plan finalist",
        "",
        "## Frozen profile",
        "",
        "This replay applies the saved `pine/icarus_free_1m_supertrend_candidate.pine` defaults to the user's standard NQ 1-minute OHLC tape: Supertrend(14, 3.5), confirmed 20-minute Heikin Ashi direction gate, 20-point fixed target, 80-point initial risk cap, 360-minute spacing, one contract, $2.50 commission per side, and two ticks of market/stop slippage. The Pine early-close schedule entry for 2026-09-07 13:00 ET is included.",
        "",
        "The simulator is separate from the legacy grid engine and follows source order timing: queued next-available-open market fills, the one-minute close buffer, signal-close cooldown, signal-relative entry-bar bracket, fill-based later bracket, and same-bar close/re-entry suppression. Python stop-first OHLC collision handling is conservative and is not asserted to match TradingView's broker emulator.",
        "",
        "## Main RTH-chart replay",
        "",
        f"The source tape has {len(days)} observed RTH sessions, {days[0]} through {days[-1]}. The split is {split_index} training sessions through {days[split_index - 1]} and {len(days) - split_index} later development sessions beginning {split_day}. The later period was already used by the 14,400-combination screen.",
        "",
        "| Window | Trades / wins | Win rate | Wilson 95% interval | Trades / 5 sessions | PF | Net | Trade-close DD | Daily-close DD | Sharpe | Sortino | Calmar | Complete weeks ≥3 / complete 5-session weeks |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, row in (("All", m), ("Train", train), ("Later development", later)):
        ci = row["wilson_95_pct"]
        ci_text = f"{ci[0]:.1f}–{ci[1]:.1f}%" if ci else "n/a"
        pf_text = f"{row['profit_factor']:.3f}" if row["profit_factor"] is not None else "undefined"
        ratios = [row["sharpe_daily_annualized_252"], row["sortino_daily_annualized_252"], row["calmar_daily_close_annualized_252"]]
        ratio_text = [f"{x:.2f}" if x is not None else "undefined" for x in ratios]
        lines.append(f"| {label} | {row['trades']} / {row['wins']} | {row['win_rate_pct']:.2f}% | {ci_text} | {row['trades_per_5_sessions']:.2f} | {pf_text} | ${row['net_usd']:,.0f} | ${row['max_trade_close_drawdown_usd']:,.0f} | ${row['max_daily_close_drawdown_usd']:,.0f} | {ratio_text[0]} | {ratio_text[1]} | {ratio_text[2]} | {row['complete_5_session_weeks_with_3_or_more_trades']} / {row['complete_5_session_weeks']} |")
    lines += [
        "",
        "## Chart-session sensitivity",
        "",
        f"Running the full standard-OHLC archive as an extended-session chart, so a 09:29 signal and any post-close bars are executable, changes the trade count from {preopen_sensitivity['rth_chart_trade_count']} to {preopen_sensitivity['extended_chart_trade_count']}; extended-chart result is {ext['wins']}/{ext['trades']} wins, PF {ext['profit_factor']}, net ${ext['net_usd']:,.0f}. The RTH-chart result above remains the primary measurement because chart session determines which open can fill a pending order.",
        "",
        "## Interpretation",
        "",
        "These numbers replace the older 15/16 grid statistic for the purpose of this execution-model audit. Three complete five-session weeks each contain five trades, while the final partial week has one trade. Three complete weeks are still far too few to establish a true minimum weekly pace. These results do not constitute new out-of-sample validation: only 16 sessions are available and the later five were screened repeatedly. Daily ratios annualize a very short, selected sample and ignore intraday floating drawdown.",
        "",
        "TradingView compilation, `request.security` alignment on the live chart, and broker-emulator fills remain unverified. Reproduce with `python -B research/icarus_pine_order_model_replay.py` after placing the three user OHLC exports under `/workspace/user_nq_chart_exports/`.",
        "",
        "Source hashes and the complete result object are in `research/icarus_pine_order_model_replay_2026-12-22.json`.",
        "",
    ]
    HANDOFF.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT), "handoff": str(HANDOFF),
                      "all": m, "train": train, "later_development": later,
                      "extended_chart_count": preopen_sensitivity["extended_chart_trade_count"]}, indent=2))


if __name__ == "__main__":
    main()
