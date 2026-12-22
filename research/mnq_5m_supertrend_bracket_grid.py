"""240-case bracket/spacing screen for the locked 5m MNQ proxy.

No input fitting is performed. All 240 cases are reported. Results are a
5m MNQ stress test with NQ-equivalent economics, not 1m NQ evidence.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import mnq_5m_supertrend_locked_proxy as base

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "mnq_5m_supertrend_bracket_grid_2026-12-22.json"
MD = ROOT / "mnq_5m_supertrend_bracket_grid_2026-12-22.md"
TARGETS = (13., 15., 18., 20., 25., 30., 40., 50.)
RISK_CAPS = (10., 15., 20., 25., 30., 40., 60., 80., 100., 120.)
GAPS = (240, 360, 480)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run() -> dict:
    bars = base.read_source()
    d5, line, mapped, context_meta = base.contexts(bars)
    start, end = bars[0].ts, bars[-1].ts + base.STEP
    spans = {"full": (start, end), "train": (start, base.SPLIT), "later": (base.SPLIT, end)}
    days = None
    rows = []
    specs = [(tp, cap, gap) for tp in TARGETS for cap in RISK_CAPS for gap in GAPS]
    assert len(specs) == 240 and (20., 80., 360) in specs
    for i, (target, cap, gap) in enumerate(specs, 1):
        base.TARGET, base.CAP, base.GAP = target, cap, gap
        trades, events, days = base.replay(bars, d5, line, mapped)
        metrics = {name: base.summarize(trades, events, days, a, z)
                   for name, (a, z) in spans.items()}
        rows.append({"target_points": target, "risk_cap_points": cap,
                     "spacing_minutes": gap, "metrics": metrics})
        if (target, cap, gap) == (20., 80., 360):
            full = metrics["full"]
            if (full["trades"], full["wins"], full["net_usd"]) != (259, 196, -5970.0):
                raise ValueError(f"Locked baseline mismatch: {full}")
        if i % 10 == 0:
            OUT.write_text(json.dumps({"status": "in_progress", "completed": len(rows),
                                       "expected": len(specs), "results": rows}, indent=2,
                                      allow_nan=False) + "\n")
            print(f"{i:3d}/{len(specs)} completed", flush=True)
    if days is None:
        raise ValueError("No parameter rows ran")
    chosen_train = sorted(rows, key=lambda r: (r["metrics"]["train"]["profit_factor"],
                                                 r["metrics"]["train"]["net_usd"]), reverse=True)
    chosen_later = sorted(rows, key=lambda r: (r["metrics"]["later"]["profit_factor"],
                                                 r["metrics"]["later"]["net_usd"]), reverse=True)
    best_split_floor = max(rows, key=lambda r: min(r["metrics"]["train"]["profit_factor"],
                                                     r["metrics"]["later"]["profit_factor"]))
    best_later_winrate = max(rows, key=lambda r: r["metrics"]["later"]["win_rate_pct"])
    full_good = sum(r["metrics"]["full"]["net_usd"] > 0 and
                    r["metrics"]["full"]["profit_factor"] > 1 for r in rows)
    later_good = sum(r["metrics"]["later"]["net_usd"] > 0 and
                     r["metrics"]["later"]["profit_factor"] > 1 for r in rows)
    def hits_scorecard(row: dict, period: str) -> bool:
        m = row["metrics"][period]
        return (m["win_rate_pct"] >= 90 and m["profit_factor"] >= 2.1 and
                m["trades_per_elapsed_week"] >= 3)
    full_scorecard = sum(hits_scorecard(row, "full") for row in rows)
    later_scorecard = sum(hits_scorecard(row, "later") for row in rows)
    both_periods_profitable = sum(
        all(r["metrics"][period]["net_usd"] > 0 and r["metrics"][period]["profit_factor"] > 1
            for period in ("train", "later")) for r in rows)
    data = {
        "status": "complete_240_case_5m_bracket_screen",
        "selection_policy": "All 240 predeclared target/risk/spacing combinations are reported; none is promoted.",
        "source_sha256": {str(p.relative_to(ROOT)): sha(p) for p in
                          (base.DATA, base.PINE, Path(base.__file__), Path(__file__),
                           ROOT / "trading_research.py")},
        "tape_rows": len(bars), "observed_rth_sessions": len(days),
        "chronological_split_utc": datetime.fromtimestamp(base.SPLIT, timezone.utc).isoformat(),
        "fixed_signal": {"entry_chart": "5m standard OHLC from MNQ tape",
                         "supertrend_atr": base.ATR, "supertrend_factor": base.FACTOR,
                         "higher_timeframe_gate": "prior completed 20m Heikin Ashi Supertrend, extended session",
                         "contracts": 1, "point_value_usd": base.COST["point_value"],
                         "commission_per_side_usd": base.FEE,
                         "slippage_ticks_per_side": base.COST["slippage_ticks"],
                         "tick_size": base.TICK,
                         "risk_model": "relative first-bar stop, then fill-based reset and 5m Supertrend trail; same-bar stop first"},
        "context_metadata": context_meta,
        "grid": {"targets": TARGETS, "risk_caps": RISK_CAPS, "spacing_minutes": GAPS,
                 "count": len(specs)},
        "summary_counts": {"full_net_positive_and_pf_gt_1": full_good,
                           "later_net_positive_and_pf_gt_1": later_good,
                           "train_and_later_net_positive_and_pf_gt_1": both_periods_profitable,
                           "full_hits_90pct_pf2_1_and_3_per_week": full_scorecard,
                           "later_hits_90pct_pf2_1_and_3_per_week": later_scorecard},
        "best_min_train_later_pf_row": {"target_points": best_split_floor["target_points"],
                                        "risk_cap_points": best_split_floor["risk_cap_points"],
                                        "spacing_minutes": best_split_floor["spacing_minutes"],
                                        "train": best_split_floor["metrics"]["train"],
                                        "later": best_split_floor["metrics"]["later"]},
        "best_later_winrate_row": {"target_points": best_later_winrate["target_points"],
                                   "risk_cap_points": best_later_winrate["risk_cap_points"],
                                   "spacing_minutes": best_later_winrate["spacing_minutes"],
                                   "full": best_later_winrate["metrics"]["full"],
                                   "later": best_later_winrate["metrics"]["later"]},
        "top_training_rows": [{"target_points": r["target_points"],
                               "risk_cap_points": r["risk_cap_points"],
                               "spacing_minutes": r["spacing_minutes"],
                               "train": r["metrics"]["train"],
                               "later": r["metrics"]["later"]} for r in chosen_train[:10]],
        "top_later_rows": [{"target_points": r["target_points"],
                            "risk_cap_points": r["risk_cap_points"],
                            "spacing_minutes": r["spacing_minutes"],
                            "train": r["metrics"]["train"],
                            "later": r["metrics"]["later"]} for r in chosen_later[:10]],
        "results": rows,
        "limitations": [
            "This is a 5m MNQ signal/price proxy, not the 1m NQ deployment strategy.",
            "The later split has already been viewed in the wider research and is development data, not a fresh holdout.",
            "All 5m OHLC dual touches use stop-first. The separate NQ 1000-tick audit only conditionally resolves two of five and does not prove MNQ fill order.",
            "Raw market bars are not included in the result file."
        ]
    }
    OUT.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    lines = [
        "# 240-case 5m bracket and spacing screen — 2026-12-22", "",
        "This screen crosses eight targets, ten stop caps and three cooldowns for the frozen 5m MNQ Supertrend(14, 3.5) / 20m extended-session HA gate. All 240 rows use NQ-equivalent economics and are reported; the same 2025-10-01 split is used. It is a 5m proxy, not a 1m NQ validation.", "",
        f"Full-period net-positive/PF>1 rows: **{full_good}/240**. Later-split net-positive/PF>1 rows: **{later_good}/240**.", "",
        f"Rows meeting 90% wins, PF 2.1, and 3 trades/week: **{full_scorecard}/240 full** and **{later_scorecard}/240 later**. {both_periods_profitable}/240 rows were net-positive with PF>1 in both train and later; the best minimum split PF was {min(best_split_floor['metrics']['train']['profit_factor'],best_split_floor['metrics']['later']['profit_factor']):.3f} at TP{best_split_floor['target_points']:.0f}/risk{best_split_floor['risk_cap_points']:.0f}/{best_split_floor['spacing_minutes']}m, with {best_split_floor['metrics']['train']['win_rate_pct']:.1f}%/{best_split_floor['metrics']['later']['win_rate_pct']:.1f}% wins.", "",
        f"The highest later win rate was {best_later_winrate['metrics']['later']['win_rate_pct']:.2f}% at TP{best_later_winrate['target_points']:.0f}/risk{best_later_winrate['risk_cap_points']:.0f}/{best_later_winrate['spacing_minutes']}m, but later PF was {best_later_winrate['metrics']['later']['profit_factor']:.3f}, pace {best_later_winrate['metrics']['later']['trades_per_elapsed_week']:.2f}/week, and full-period win rate {best_later_winrate['metrics']['full']['win_rate_pct']:.2f}%.", "",
        "## Top training-split rows", "",
        "| Target | Risk cap | Gap min | Train trades | Train wins | Train PF | Train net | Later trades | Later wins | Later PF | Later net |", "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
    ]
    for r in chosen_train[:10]:
        tr, la = r["metrics"]["train"], r["metrics"]["later"]
        lines.append(f"| {r['target_points']:.0f} | {r['risk_cap_points']:.0f} | {r['spacing_minutes']} | {tr['trades']} | {tr['wins']} ({tr['win_rate_pct']:.1f}%) | {tr['profit_factor']:.3f} | ${tr['net_usd']:,.0f} | {la['trades']} | {la['wins']} ({la['win_rate_pct']:.1f}%) | {la['profit_factor']:.3f} | ${la['net_usd']:,.0f} |")
    lines += ["", "## Top later-split rows", "", "| Target | Risk cap | Gap min | Later trades | Later wins | Later PF | Later net | Full PF | Full net |", "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in chosen_later[:10]:
        la, full = r["metrics"]["later"], r["metrics"]["full"]
        lines.append(f"| {r['target_points']:.0f} | {r['risk_cap_points']:.0f} | {r['spacing_minutes']} | {la['trades']} | {la['wins']} ({la['win_rate_pct']:.1f}%) | {la['profit_factor']:.3f} | ${la['net_usd']:,.0f} | {full['profit_factor']:.3f} | ${full['net_usd']:,.0f} |")
    lines += ["", "## Reproduction and limits", "", "Run `python -B mnq_5m_supertrend_bracket_grid.py`. The JSON contains all 240 parameter rows, full/train/later metrics, weekly counts, risk ratios and source hashes. The stop-first assumption remains sensitive to five 5m entry bars with dual touches; the NQ 1,000-tick cross-feed check only covers two of those events and cannot establish exact MNQ order. This same historical period has already been used in development, so none of the displayed later rows is a fresh validation.", ""]
    MD.write_text("\n".join(lines))
    return data, "\n".join(lines)


if __name__ == "__main__":
    data, note = run()
    print(note, flush=True)
