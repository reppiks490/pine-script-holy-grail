"""Risk-ratio diagnostics for the frozen NQ 1m ST/20m-HA bracket screen.

Consumes the trade-level JSON emitted by nq_1m_20mha_cap_sensitivity.py. The
ratios are descriptive only: the NQ1! sample was used during selection and the
Yahoo sample is short. Daily risk is marked at RTH session closes, so intraday
floating drawdown and gaps/slippage beyond the modeled cost are not captured.
"""
from __future__ import annotations

import json
import math
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
INPUT = BASE_DIR / "nq_1m_20mha_cap_sensitivity_2026-12-22.json"
OUTPUT = BASE_DIR / "nq_1m_daily_risk_ratio_diagnostic_2026-12-22.json"
REPORT = BASE_DIR / "nq_1m_daily_risk_ratio_diagnostic_2026-12-22.md"
START_EQUITY = 100_000.0
SESSIONS_PER_YEAR = 252


def wilson(wins: int, n: int, z: float = 1.959963984540054) -> list[float] | None:
    if not n:
        return None
    p = wins / n
    z2 = z * z
    den = 1 + z2 / n
    center = (p + z2 / (2 * n)) / den
    half = z * math.sqrt((p * (1 - p) + z2 / (4 * n)) / n) / den
    return [round(100 * (center - half), 2), round(100 * (center + half), 2)]


def scope_days(source: dict[str, Any], split: str) -> list[date]:
    days = [date.fromisoformat(x) for x in source["rth_sessions_et"]]
    split_info = source.get("development_split") or {}
    cut = split_info.get("holdout_first_et")
    if split == "train" and cut:
        return [d for d in days if d < date.fromisoformat(cut)]
    if split == "holdout" and cut:
        return [d for d in days if d >= date.fromisoformat(cut)]
    return days


def summarize(source: dict[str, Any], row: dict[str, Any], split: str) -> dict[str, Any]:
    base = row[split]
    trades = sorted(base.get("trade_rows", []), key=lambda t: t["entry_et"])
    days = scope_days(source, split)
    day_pnl = {d: 0.0 for d in days}
    pnl = [float(t["net_usd"]) for t in trades]
    for trade in trades:
        day = date.fromisoformat(trade["entry_et"][:10])
        if day in day_pnl:
            day_pnl[day] += float(trade["net_usd"])

    equity = START_EQUITY
    peak = equity
    max_dd = 0.0
    max_dd_pct = 0.0
    daily_returns: list[float] = []
    daily_equity: list[dict[str, Any]] = []
    for day in days:
        start = equity
        daily_return = day_pnl[day] / start if start > 0 else 0.0
        equity += day_pnl[day]
        peak = max(peak, equity)
        max_dd = max(max_dd, peak - equity)
        # A later equity high cannot reduce an earlier drawdown.
        max_dd_pct = max(max_dd_pct, (peak - equity) / peak)
        daily_returns.append(daily_return)
        daily_equity.append({"session_et": day.isoformat(), "net_usd": round(day_pnl[day], 2),
                             "equity_close_usd": round(equity, 2),
                             "daily_return_pct": round(daily_return * 100, 5)})

    mean = sum(daily_returns) / len(daily_returns) if daily_returns else 0.0
    stdev = (math.sqrt(sum((x - mean) ** 2 for x in daily_returns) / (len(daily_returns) - 1))
             if len(daily_returns) > 1 else 0.0)
    downside_rms = (math.sqrt(sum(min(x, 0.0) ** 2 for x in daily_returns) / len(daily_returns))
                    if daily_returns else 0.0)
    sharpe = mean / stdev * math.sqrt(SESSIONS_PER_YEAR) if stdev else None
    sortino = mean / downside_rms * math.sqrt(SESSIONS_PER_YEAR) if downside_rms else None
    cagr = ((equity / START_EQUITY) ** (SESSIONS_PER_YEAR / len(days)) - 1
            if days and equity > 0 else None)
    calmar = cagr / max_dd_pct if cagr is not None and max_dd_pct > 0 else None

    winners = [x for x in pnl if x > 0]
    losers = [x for x in pnl if x < 0]
    gross_win = sum(winners)
    gross_loss = abs(sum(losers))
    avg_win = gross_win / len(winners) if winners else None
    avg_loss = gross_loss / len(losers) if losers else None
    payoff = avg_win / avg_loss if avg_win is not None and avg_loss else None
    break_even = avg_loss / (avg_win + avg_loss) if avg_win is not None and avg_loss else None
    longest_loss_streak = streak = 0
    for value in pnl:
        streak = streak + 1 if value < 0 else 0
        longest_loss_streak = max(longest_loss_streak, streak)

    weekly = Counter()
    for trade in trades:
        d = date.fromisoformat(trade["entry_et"][:10])
        iso = d.isocalendar()
        weekly[f"{iso.year}-W{iso.week:02d}"] += 1
    weeks_with_sessions: dict[str, int] = {}
    for d in days:
        iso = d.isocalendar()
        key = f"{iso.year}-W{iso.week:02d}"
        weeks_with_sessions[key] = weeks_with_sessions.get(key, 0) + 1

    return {
        "sessions": len(days),
        "trades": len(trades),
        "wins": len(winners),
        "losses": len(losers),
        "win_rate_pct": round(100 * len(winners) / len(trades), 4) if trades else 0.0,
        "wilson_95_pct": wilson(len(winners), len(trades)),
        "net_usd": round(sum(pnl), 2),
        "net_nq_points_after_costs": round(sum(pnl) / 20.0, 4),
        "expectancy_usd_per_trade": round(sum(pnl) / len(pnl), 2) if pnl else 0.0,
        "profit_factor": round(gross_win / gross_loss, 6) if gross_loss else None,
        "average_win_usd": round(avg_win, 2) if avg_win is not None else None,
        "average_loss_usd_abs": round(avg_loss, 2) if avg_loss is not None else None,
        "avg_win_to_avg_loss_ratio": round(payoff, 6) if payoff is not None else None,
        "break_even_win_rate_from_sample_payoff_pct": round(100 * break_even, 4) if break_even is not None else None,
        "largest_loss_usd": round(min(losers), 2) if losers else None,
        "longest_consecutive_loss_streak": longest_loss_streak,
        "daily_return_sharpe_annualized_252": round(sharpe, 6) if sharpe is not None else None,
        "daily_return_sortino_annualized_252": round(sortino, 6) if sortino is not None else None,
        "daily_return_calmar_annualized_252": round(calmar, 6) if calmar is not None else None,
        "daily_close_max_drawdown_usd": round(max_dd, 2),
        "daily_close_max_drawdown_pct_of_peak_equity": round(100 * max_dd_pct, 6),
        "ending_equity_usd": round(equity, 2),
        "weekly_trade_counts": {k: weekly.get(k, 0) for k in sorted(weeks_with_sessions)},
        "weeks_with_at_least_3_trades": sum(weekly.get(k, 0) >= 3 for k in weeks_with_sessions),
        "observed_weeks": len(weeks_with_sessions),
        "daily_equity": daily_equity,
        "ratio_basis": "Daily net PnL is assigned to entry session and compounded against prior session equity. Includes zero-trade observed RTH days. Sharpe and Sortino use 252-session annualization; Calmar uses compounded annualized return / daily-close max drawdown. Daily-close marks miss intraday floating drawdown. Ratios are unstable on these short, selected samples.",
    }


def main() -> None:
    data = json.loads(INPUT.read_text(encoding="utf-8"))
    report = {
        "status": "descriptive risk-ratio diagnostic; no configuration selection",
        "source_file": INPUT.name,
        "starting_equity_usd": START_EQUITY,
        "costs_and_model_from_input": data["profile"],
        "source_results": [],
        "interpretation_limits": [
            "The NQ1! 16-session sample was used during strategy screening; its later five-session slice is not an untouched final test.",
            "The Yahoo NQ=F sample has only six completed RTH sessions and does not establish annual performance.",
            "Sharpe, Sortino, and Calmar annualization from 6–16 sessions is descriptive arithmetic, not stable estimation.",
            "Drawdown is based on session-close equity from completed trades; it omits intraday mark-to-market, queue position, and unmodeled execution costs.",
            "All rows are included. This diagnostic does not select a new Pine default.",
        ],
    }
    for source in data["sources"]:
        source_out = {"name": source["name"], "rth_session_count": source["session_count"], "results": []}
        for row in source["results"]:
            result = {k: summarize(source, row, k) for k in ("all", "train", "holdout") if k in row}
            source_out["results"].append({"target_points": row["target_points"],
                                          "risk_cap_points": row["risk_cap_points"],
                                          **result})
        report["source_results"].append(source_out)

    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Frozen 1m candidate risk-ratio diagnostic",
        "",
        "This report recomputes daily risk ratios from the trade-level output of `nq_1m_20mha_cap_sensitivity.py`. It includes the full predeclared TP/risk sensitivity, not just the saved Pine defaults.",
        "",
        "Daily net trade PnL is booked to entry session, zero-trade observed RTH sessions are retained, daily returns compound against previous session equity, and Sharpe/Sortino/Calmar are annualized at 252 sessions. Drawdown uses session-close equity only.",
        "",
        "## All-session results",
        "",
        "| Source | TP / risk | Trades | Win % | Wilson 95% CI | PF | Net $ | Daily-close DD $ | Avg win/loss | Sharpe | Sortino | Calmar | Weeks ≥3 / observed |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for source in report["source_results"]:
        for row in source["results"]:
            m = row["all"]
            pf = f"{m['profit_factor']:.3f}" if m["profit_factor"] is not None else "undefined"
            payoff = f"{m['avg_win_to_avg_loss_ratio']:.3f}" if m["avg_win_to_avg_loss_ratio"] is not None else "undefined"
            ci = m["wilson_95_pct"]
            ci_text = f"{ci[0]:.1f}–{ci[1]:.1f}%" if ci is not None else "n/a"
            ratios = [m["daily_return_sharpe_annualized_252"], m["daily_return_sortino_annualized_252"], m["daily_return_calmar_annualized_252"]]
            ratio_text = [f"{x:.2f}" if x is not None else "undefined" for x in ratios]
            lines.append(f"| {source['name']} | {row['target_points']:g} / {row['risk_cap_points']:g} | {m['trades']} | {m['win_rate_pct']:.1f}% | {ci_text} | {pf} | {m['net_usd']:.0f} | {m['daily_close_max_drawdown_usd']:.0f} | {payoff} | {ratio_text[0]} | {ratio_text[1]} | {ratio_text[2]} | {m['weeks_with_at_least_3_trades']} / {m['observed_weeks']} |")
    lines += [
        "",
        "## Reading the ratios",
        "",
        "High annualized ratios from a handful of sessions can look impressive while remaining statistically fragile. The NQ1! 16-session data was already used to choose settings; the Yahoo feed contains six sessions. Neither supports long-run claims. The close-only drawdown can understate intraday risk, and ratio values are not live or broker-emulator results.",
        "",
        "The report preserves Wilson intervals, daily equity, week counts, max loss, and loss streaks in the adjacent JSON. Reproduce the base trade table with `python -B research/nq_1m_20mha_cap_sensitivity.py`, then run this diagnostic.",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUTPUT}")
    print(f"wrote {REPORT}")


if __name__ == "__main__":
    main()
