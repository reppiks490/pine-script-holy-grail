"""Audit transaction and minute-bar exits for overlapping NQ probes."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import date, datetime, time
import hashlib
from itertools import product
import json
import math
from pathlib import Path
from zoneinfo import ZoneInfo


REPO = Path(__file__).resolve().parents[1]
DEFAULT_DATA = REPO.parent / "nq-public-research" / "mbo_0824"
OUTPUT = Path(__file__).with_suffix(".json")
HANDOFF = REPO / "handoffs" / "2026-12-22_tick_execution_audit.md"
ET = ZoneInfo("America/New_York")
DAY = date(2026, 8, 24)
SECOND = 1_000_000_000
MINUTE = 60 * SECOND
TARGETS, STOPS = (13, 20, 50, 100), (20, 40, 80)
DELAYS, HOLDS = (0, 100, 250, 500), (30, 60)
TICKS_PER_POINT, TICK_USD, SLIP, FEE = 4, 5, 2, 2.50


def ticks(price: str) -> int:
    value = float(price) * TICKS_PER_POINT
    if not value.is_integer() or value <= 0:
        raise ValueError("Expected a positive quarter-point NQ transaction price")
    return int(value)


@dataclass
class Tape:
    """One NQ contract in ascending UTC event nanoseconds. Preserve source order on ties."""
    ns: list[int]
    prices: list[int]  # integer ticks

    def __post_init__(self):
        if not self.ns or len(self.ns) != len(self.prices) or any(a > b for a, b in zip(self.ns, self.ns[1:])):
            raise ValueError("Empty, mismatched or unsorted tape")


@dataclass(frozen=True, slots=True)
class Fill:
    kind: str
    index: int  # event index or first event of the exit minute in the OHLC model
    exit_ticks: int
    net_usd: float
    collision: bool = False


class Window:
    """One independently timed entry. Reuse across both sides, brackets and deadlines.

    Portfolio callers supply their own causal signal time in ns, schedule and
    position eligibility. This object resolves one fixed bracket at a time.
    """

    def __init__(self, tape: Tape, signal_ns: int, delay_ms: int, last_deadline_ns: int):
        self.tape = tape
        if delay_ms < 0:
            raise ValueError("Latency cannot be negative")
        self.entry = bisect_left(tape.ns, signal_ns + delay_ms * 1_000_000)
        self.end = bisect_left(tape.ns, last_deadline_ns)
        self.last_deadline = last_deadline_ns
        if self.entry >= self.end or self.end == len(tape.ns):
            raise ValueError("Missing entry before expiry or transaction at/after expiry")
        self.price = tape.prices[self.entry]
        # Record first crossings independently of bar grouping. Searching these
        # running extrema gives the first qualifying trade, including tied times.
        self.highs, self.lows = [], []
        high = low = self.price
        for i in range(self.entry + 1, self.end):
            p = tape.prices[i]
            if p > high:
                high = p
                self.highs.append((p, i))
            if p < low:
                low = p
                self.lows.append((-p, i))
        # Rebuild the entry minute from its eligible suffix. Whole-bar extrema
        # before a delayed order must never be eligible to close that order.
        self.bars = []
        first = self.entry
        while first < self.end:
            boundary = (tape.ns[first] // MINUTE + 1) * MINUTE
            after = bisect_left(tape.ns, boundary, first + 1, self.end)
            prices = tape.prices[first:after]
            self.bars.append((first, prices[0], min(prices), max(prices)))
            first = after

    def _cross(self, side: int, level: int) -> int:
        records = self.highs if side > 0 else self.lows
        index = bisect_left(records, (side * level,))
        return records[index][1] if index < len(records) else self.end

    def _levels(self, deadline_ns, side, target, stop, penetration):
        if side not in (-1, 1) or target <= 0 or stop * TICKS_PER_POINT <= SLIP or penetration < 0:
            raise ValueError("Invalid direction or bracket")
        if not self.tape.ns[self.entry] < deadline_ns <= self.last_deadline:
            raise ValueError("Deadline outside observed window")
        end = bisect_left(self.tape.ns, deadline_ns, self.entry, self.end)
        entry = self.price + side * SLIP
        limit = entry + side * target * TICKS_PER_POINT
        return end, limit, limit + side * penetration, entry - side * stop * TICKS_PER_POINT

    def _fill(self, kind: str, index: int, side: int, price: int, collision=False) -> Fill:
        entry = self.price + side * SLIP
        exit_ticks = price if kind == "target" else price - side * SLIP
        net = side * (exit_ticks - entry) * TICK_USD - 2 * FEE
        return Fill(kind, index, exit_ticks, net, collision)

    def tick_fill(self, deadline_ns: int, side: int, target: int, stop: int, penetration=1) -> Fill:
        end, limit, trigger, loss = self._levels(deadline_ns, side, target, stop, penetration)
        hit, stopped = self._cross(side, trigger), self._cross(-side, loss)
        if hit < min(stopped, end):
            return self._fill("target", hit, side, limit)
        if stopped < end:
            return self._fill("stop", stopped, side, self.tape.prices[stopped])
        return self._fill("time", end, side, self.tape.prices[end])

    def bar_fill(self, deadline_ns: int, side: int, target: int, stop: int, penetration=1) -> Fill:
        if deadline_ns % MINUTE:
            raise ValueError("Bar audit needs a whole-minute deadline")
        end, limit, trigger, loss = self._levels(deadline_ns, side, target, stop, penetration)
        for first, opening, low, high in self.bars:
            if first >= end:
                break
            hit = high >= trigger if side > 0 else low <= trigger
            stopped = low <= loss if side > 0 else high >= loss
            if stopped:
                price = min(opening, loss) if side > 0 else max(opening, loss)
                return self._fill("stop", first, side, price, hit)
            if hit:
                return self._fill("target", first, side, limit)
        return self._fill("time", end, side, self.tape.prices[end])


def load_inputs(folder: Path) -> tuple[Tape, dict]:
    hashes = {name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
              for name in ("nq_trades.csv", "nq_1m.csv", "manifest.json")}
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if hashes["nq_trades.csv"] != manifest["trade_hash"] or hashes["nq_1m.csv"] != manifest["minute_hash"]:
        raise ValueError("Prepared file SHA-256 mismatch")
    ns, prices, minutes = [], [], {}
    last = None
    ties = 0
    with (folder / "nq_trades.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            t, ordinal = int(row["ts_event"]), int(row["file_row_number"])
            key = (t, ordinal)
            p, size = ticks(row["price"]), int(row["size"])
            if (last and key <= last) or row["symbol"] != "NQU6" or size <= 0:
                raise ValueError("Invalid NQU6 trade order, symbol or size")
            ties += int(bool(last and last[0] == t))
            last = key
            ns.append(t)
            prices.append(p)
            minute = t // MINUTE * 60
            o, h, l, _, v = minutes.get(minute, (p, p, p, p, 0))
            minutes[minute] = o, max(p, h), min(p, l), p, v + size
    minute_count = len(minutes)
    with (folder / "nq_1m.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            if row["symbol"] != "NQU6":
                raise ValueError("Mixed contracts")
            expected = tuple(ticks(row[k]) for k in ("open", "high", "low", "close")) + (int(row["volume"]),)
            if minutes.pop(int(row["time"]), None) != expected:
                raise ValueError("Trade-to-OHLCV reconciliation failed")
    if (minutes or len(ns) != manifest["trades"] or minute_count != manifest["rows"] or
            (ns[-1] // MINUTE - ns[0] // MINUTE + 1) != manifest["rows"]):
        raise ValueError("Unmatched trades or inconsistent manifest")
    return Tape(ns, prices), {
        "dataset": manifest["source"], "terms": manifest["terms"], "contract": "NQU6",
        "prepared_sha256": hashes, "original_parquet_sha256_from_manifest": manifest["parquet_hash"],
        "transactions": len(ns), "tied_to_previous_timestamp": ties, "ohlcv_minutes_reconciled": manifest["rows"],
    }


def distribution(values: list[int]) -> dict:
    ordered = sorted(values)
    return {"n": len(values), **{f"p{p}": ordered[math.ceil(len(values) * p / 100) - 1]
                               for p in (50, 95, 99, 100)}}


def classify(window: Window, end: int, side: int, tp: int, sl: int, base: Fill | None):
    tick = window.tick_fill(end, side, tp, sl)
    touch = window.tick_fill(end, side, tp, sl, 0)
    bar = window.bar_fill(end, side, tp, sl)
    bar_touch = window.bar_fill(end, side, tp, sl, 0)
    if base is None:
        base = tick
    # With identical price thresholds, only intraminute ordering can change
    # the exit reason between clipped OHLC and the ordered transaction replay.
    if bar.kind != tick.kind and not (bar.collision and tick.kind == "target"):
        raise AssertionError("Unexplained bar/transaction disagreement")
    if bar_touch.kind != touch.kind and not (bar_touch.collision and touch.kind == "target"):
        raise AssertionError("Unexplained touch disagreement")
    prices = window.tape.prices
    timed = tick.kind == "time"
    counts = Counter({
        "probes": 1,
        "tick_targets": int(tick.kind == "target"),
        "tick_stops": int(tick.kind == "stop"),
        "timed_exits": int(timed),
        "timed_price_differs_from_previous_close": int(timed and prices[tick.index] != prices[tick.index-1]),
        "net_scratches": int(tick.net_usd == 0),
        "penetration_bar_collisions": int(bar.collision),
        "bar_stop_tick_target": int(bar.kind != tick.kind),
        "bar_stop_and_tick_stop_different_fills": int(bar.kind == tick.kind == "stop" and bar.exit_ticks != tick.exit_ticks),
        "touch_bar_collisions": int(bar_touch.collision),
        "bar_stop_tick_target_on_touch": int(bar_touch.kind != touch.kind),
        "touch_target_then_penetration_stop": int(touch.kind == "target" and tick.kind == "stop"),
        "touch_target_then_penetration_timeout": int(touch.kind == "target" and timed),
        "penetration_later_target_event": int(touch.kind == tick.kind == "target" and tick.index > touch.index),
        "exit_reason_changed_vs_zero_delay": int(tick.kind != base.kind),
        "net_outcome_changed_vs_zero_delay": int(tick.net_usd != base.net_usd),
        "net_positive_status_changed_vs_zero_delay": int((tick.net_usd > 0) != (base.net_usd > 0)),
    })
    return tick, counts


def audit(tape: Tape) -> dict:
    start = int(datetime.combine(DAY, time(9, 30), ET).timestamp()) * SECOND
    close = start + 390 * MINUTE
    first, after = bisect_left(tape.ns, start), bisect_left(tape.ns, close)
    if len({t // MINUTE for t in tape.ns[first:after]}) != 390:
        raise ValueError("Expected every RTH minute")
    totals, by_bracket, by_side = {}, {}, {}
    drift = {delay: [] for delay in DELAYS}
    wait = {delay: [] for delay in DELAYS}
    for signal in range(start, start + 360 * MINUTE, MINUTE):
        deadlines = {h: min(signal + h * MINUTE, close) for h in HOLDS}
        reference = {}
        first_price = tape.prices[bisect_left(tape.ns, signal)]
        for delay in DELAYS:
            window = Window(tape, signal, delay, max(deadlines.values()))
            drift[delay].append(abs(window.price - first_price))
            wait[delay].append(tape.ns[window.entry] - signal - delay * 1_000_000)
            for hold, side, tp, sl in product(HOLDS, (1, -1), TARGETS, STOPS):
                end = deadlines[hold]
                key = hold, side, tp, sl
                fill, counts = classify(window, end, side, tp, sl, reference.get(key))
                if not delay:
                    reference[key] = fill
                counts["timed_at_session_boundary"] = int(end == close and fill.kind == "time")
                totals.setdefault((hold, delay), Counter()).update(counts)
                by_bracket.setdefault((hold, delay, tp, sl), Counter()).update(counts)
                by_side.setdefault((hold, delay, side), Counter()).update(counts)
    return {
        "rth_transactions": after - first,
        "rth_tied_to_previous_timestamp": sum(tape.ns[i] == tape.ns[i-1] for i in range(first+1, after)),
        "first_transaction_after_1600_wait_ns": tape.ns[after] - close,
        "signal_minutes": 360,
        "clipped_60_minute_signals": sum(i + 60 > 390 for i in range(360)),
        "entry_diagnostics": [{"delay_ms": d, "absolute_move_ticks_vs_zero_delay": distribution(drift[d]),
                               "different_entry_prices": sum(x != 0 for x in drift[d]),
                               "wait_ns_after_order_arrival": distribution(wait[d])} for d in DELAYS],
        "totals": [{"hold_minutes": h, "delay_ms": d, **c} for (h, d), c in sorted(totals.items())],
        "by_side": [{"hold_minutes": h, "delay_ms": d, "side": "long" if s == 1 else "short", **c}
                    for (h, d, s), c in sorted(by_side.items())],
        "by_bracket": [{"hold_minutes": h, "delay_ms": d, "target_points": tp, "stop_points": sl, **c}
                       for (h, d, tp, sl), c in sorted(by_bracket.items())],
    }


def report(result: dict) -> str:
    source, data = result["source"], result["diagnostics"]
    short, long = [c for c in data["totals"] if c["delay_ms"] == 0]
    delayed = data["entry_diagnostics"][-1]
    lines = [
        "# NQ transaction replay and one-minute execution audit",
        "",
        f"**A one-minute bar can misclassify the exit.** With no added delay and a 30-minute cap, "
        f"both levels were reached in the first exit minute for {short['penetration_bar_collisions']} probes. "
        f"The transaction sequence put the target first in {short['bar_stop_tick_target']} of those cases. "
        f"A 500 ms delay changed the entry price for {delayed['different_entry_prices']} of {data['signal_minutes']} minutes.",
        "",
        "These are overlapping probes on a single development day. They measure execution assumptions. "
        "They cannot establish a strategy’s win rate, profit factor, drawdown or forward edge.",
        "",
        "## Design",
        "",
        f"On {DAY}, test both sides at every minute from 09:30 through 15:29 ET. "
        "Each holding-period and delay combination has 360 minutes × 2 directions × 4 targets (13, 20, 50, 100 points) × 3 stops "
        f"(20, 40, 80 points) = {short['probes']:,} probes. No position or spacing filter applies.",
        "",
        *[text + "\n" for text in result["assumptions"]],
        "## Entry delay",
        "",
        "The baseline takes the first available transaction at or after the scheduled minute. "
        "The move is the absolute difference from this baseline, counted once per minute across both directions. "
        "Wait measures the additional time from simulated order arrival to the first available print. "
        "Percentiles use the nearest-rank method.",
        "",
        "| Delay (ms) | Changed prices / minutes | P50 move (ticks) | P95 move (ticks) | P50 wait (ms) | P95 wait (ms) |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for row in data["entry_diagnostics"]:
        moves, wait = row["absolute_move_ticks_vs_zero_delay"], row["wait_ns_after_order_arrival"]
        lines.append(f"| {row['delay_ms']} | {row['different_entry_prices']}/{moves['n']} | {moves['p50']} | "
                     f"{moves['p95']} | {wait['p50']/1e6:.2f} | {wait['p95']/1e6:.2f} |")
    lines += [
        "",
        "## Exit ordering and price sensitivity",
        "",
        "The main comparison requires one tick of target penetration in both models. "
        "A collision means both levels qualified within the first exit minute. The OHLC model assigns every collision to the stop. "
        "Different stop prices count cases where both models stopped out but the transaction crossed the stop at a different price.",
        "",
        "| Cap (min) | Delay (ms) | Collisions | Target first in collision | Different stop prices | Exit reason changed vs 0 ms | Net positive status changed vs 0 ms |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for c in data["totals"]:
        lines.append(f"| {c['hold_minutes']} | {c['delay_ms']} | {c['penetration_bar_collisions']} | "
                     f"{c['bar_stop_tick_target']} | {c['bar_stop_and_tick_stop_different_fills']} | "
                     f"{c['exit_reason_changed_vs_zero_delay']} | {c['net_positive_status_changed_vs_zero_delay']} |")
    lines += [
        "",
        "## Target touch and deadline sensitivity",
        "",
        "The last two columns count touch-only target fills that became stops or timed exits when penetration was required. "
        "The prior close comparison uses the last print before the deadline, with identical slippage.",
        "",
        "| Cap (min) | Delay (ms) | Targets | Stops | Timed | Timed price differs from prior close | Touch → stop | Touch → timed |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for c in data["totals"]:
        lines.append(f"| {c['hold_minutes']} | {c['delay_ms']} | {c['tick_targets']} | {c['tick_stops']} | "
                     f"{c['timed_exits']} | {c['timed_price_differs_from_previous_close']} | "
                     f"{c['touch_target_then_penetration_stop']} | {c['touch_target_then_penetration_timeout']} |")
    lines += [
        "",
        f"For {data['clipped_60_minute_signals']} of the 360 entry minutes, the 60-minute horizon ends early at 16:00 ET. "
        f"With no added delay, {long['timed_at_session_boundary']} timed exits used the first print "
        f"{data['first_transaction_after_1600_wait_ns']/1000:.3f} microseconds after that boundary. "
        "This relies on continued futures trading past the RTH window.",
        "",
        "## Source and reproduction",
        "",
        f"The [NQU6 source]({source['dataset']}) contains {source['transactions']:,} transactions for one contract. "
        f"Reaggregation matched all {source['ohlcv_minutes_reconciled']:,} supplied minute bars on OHLC and volume. "
        f"Of {data['rth_transactions']:,} RTH transactions, {data['rth_tied_to_previous_timestamp']:,} shared "
        "their timestamp with the previous RTH transaction. Exchange time and source order resolve ties. "
        "Transaction prices alone cannot establish queue priority, actual available size, latency or broker fills. "
        "The source terms restrict redistribution. Keep the inputs local.",
        "",
        "Run from the repository root with the prepared CSVs and manifest.",
        "",
        "```sh",
        "python -B -m unittest discover -s research -p 'test_tick_execution_audit.py'",
        "python -B research/tick_execution_audit.py --data-dir ../nq-public-research/mbo_0824",
        "```",
        "",
        "The [JSON](../research/tick_execution_audit.json) stores input and runner hashes, plus breakdowns by side and bracket. "
        "For subsequent signals, pass an ordered `Tape` of UTC event nanoseconds and integer NQ ticks to "
        "[`Window`](../research/tick_execution_audit.py). Call `tick_fill` with a fixed deadline, side, target and stop. "
        "The calling portfolio must enforce session eligibility, position state, cooldowns and contract changes.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA, help="Prepared NQU6 CSV and manifest directory")
    args = parser.parse_args()
    tape, source = load_inputs(args.data_dir)
    result = {
        "scope": "One development session of overlapping diagnostic probes. No portfolio results.",
        "session_et": DAY.isoformat(),
        "source": source,
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "assumptions": [
            "Use the first transaction at or after the signal plus the stated entry delay. Order prints by UTC event "
            "nanoseconds then source row. Brackets activate after the entry print. Rebuild the first minute using only "
            "the eligible suffix, excluding prices before a delayed entry.",
            "One NQ contract uses $20 per point and $5 per 0.25-point tick. Market entries, stops and timed exits incur "
            "two adverse ticks. Charge $2.50 per side. Targets and stops are measured from the slipped entry. "
            "The main limit model fills at the target only after one tick of penetration. The sensitivity permits a touch.",
            "The tick stop uses the first crossing price. Minute OHLC uses the worse of the stop and the minute open. "
            "Both then incur stop slippage. The OHLC comparison uses stop first on same-minute ties.",
            "The 30- and 60-minute caps run from the scheduled signal, ending no later than 16:00 ET. "
            "Cancel the bracket at the deadline and exit on the first print at or after it. Only entry latency varies. "
            "Net positive means above zero after all costs, with scratches counted as nonpositive.",
        ],
        "diagnostics": audit(tape),
    }
    OUTPUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    HANDOFF.write_text(report(result), encoding="utf-8")
    print(f"Wrote {OUTPUT.name} and {HANDOFF.name}")


if __name__ == "__main__":
    main()
