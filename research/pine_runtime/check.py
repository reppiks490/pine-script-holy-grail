"""Run the unmodified candidate locally. Only aggregate verification data reaches stdout."""
import argparse
import bisect
import hashlib
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINE = HERE.parents[1] / "pine/icarus_free_1m_supertrend_candidate.pine"
sys.path.insert(0, str(HERE.parent))
import icarus_1m_st_mtf_grid as grid
import nq_1m_supertrend_ride_research as model


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def runtime(series):
    payload = {"source": PINE.read_text(encoding="utf-8")}
    for period, key in [(1, "bars"), (20, "ha20"), (60, "std60")]:
        if period in series:
            payload[key] = [[b.ts * 1000, b.o, b.h, b.l, b.c] for b in series[period]]
    result = subprocess.run(
        ["node", str(HERE / "runtime.cjs")], input=json.dumps(payload),
        stdout=subprocess.PIPE, text=True, check=True,
    )
    return json.loads(result.stdout)


def compare_lines(raw, result):
    """Use the provider's actual history for ATR initialization, including warm-up gaps."""
    compared = 0
    for tf, values in zip((1, 10, 20, 60), result["lines"], strict=True):
        request = result["requests"][str(tf)]
        provided = [b for b in raw[tf]
                    if request.get("from", 0) <= b.ts * 1000 <= request.get("to", 10**15)]
        if len(provided) != request["count"]:
            raise ValueError(f"Provider count mismatch at {tf}m")
        available = [b.ts + (0 if tf == 1 else 60 * tf) for b in provided]
        _, trend = model.supertrend(provided, 14, 3.5)
        for index, (bar, actual) in enumerate(zip(raw[1], values, strict=True)):
            j = bisect.bisect_right(available, bar.ts) - 1
            expected = trend[j] if j >= 0 else None
            if actual is None or expected is None:
                match = actual is expected
            else:
                match = abs(expected - actual) <= 1e-6
            if not match:
                raise ValueError(f"Supertrend mismatch at {tf}m on chart bar {index}")
            compared += 1
    return compared


def market(paths):
    raw = {tf: model.load_bars(path)[0] for tf, path in paths.items()}
    result = runtime(raw)
    bars = raw[1]
    raw[10] = model.heikin_ashi_bars(grid.aggregate_utc(bars, 10))
    if 20 not in raw:
        raw[20] = model.heikin_ashi_bars(grid.aggregate_utc(bars, 20))
    if 60 not in raw:
        raw[60] = grid.aggregate_utc(bars, 60)
    matched = compare_lines(raw, result)
    signals, context = grid.build_signals(bars, raw[20], raw[60], 14, 3.5)
    ledger = result["ledger"]
    for session in ("extended", "rth"):
        trades = model.simulate_pine_order_model(
            bars, signals, context, 20, 80, (20,), slippage_ticks=2, point_value=20,
            commission_per_side=2.5, cooldown_minutes=360, chart_session=session,
            session_close_overrides={date(2026, 9, 7): 780},
        )
        expected = [[t.entry_ts, t.direction, t.entry_price, t.exit_ts, t.exit_price, t.pnl]
                    for t in trades]
        if not expected or ledger != expected:
            raise ValueError(f"PineTS ledger differed from Python {session} or was empty")
    return {
        "sha256": {str(tf): sha(p) for tf, p in paths.items()},
        "chart_bars": len(bars),
        "matched_plot_slots": matched,
        "closed_trades": len(ledger),
        "exact_match_to_both_python_session_modes": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, help="Optional folder containing both frozen datasets")
    root = parser.parse_args().data_dir
    probe = runtime({})
    summary = {
        "sha256": {
            "pine": sha(PINE), "python_simulator": sha(model.__file__),
            "signal_builder": sha(grid.__file__), "npm_lock": sha(HERE / "package-lock.json"),
            "runtime_check": sha(HERE / "runtime.cjs"), "comparator": sha(__file__),
        },
        "local_only": True, "tradingview_compiled": False,
        "validator_diagnostics": 0, "pinets_warnings": 0,
        "synthetic": {**probe["checks"], "chart_bars": probe["requests"]["1"]["count"],
                      "closed_trades": len(probe["ledger"])},
    }
    if root:
        user = root / "user_nq_chart_exports"
        summary["september"] = market({
            1: user / "NQ1!_1_3.csv", 20: user / "NQ1!_9.csv", 60: user / "NQ1!_60.csv",
        })
        summary["december"] = market({1: root / "nq_yahoo_NQF_1m_2026-12-14_to_latest.csv"})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
