"""Unaccelerated portfolio replay and statistical audit after the strategy freeze."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from data import BASE, WINDOWS, sample
from engine import DEADLINE, LABELS, PROTECT, STOP, TARGET, TIMED, TREND, UNRESOLVED
from features import Bank

HERE = Path(__file__).resolve().parent
START = 100_000.0
FEE = 2.5


@dataclass
class Position:
    signal: int
    entry: int
    exit: int
    side: int
    price: int
    out: int
    reason: int
    gap: bool
    collision: bool
    cutoff: int

    def net(self, point):
        return self.side * (self.out - self.price) * point / 4 - 2 * FEE


def run_one(a, bar, d, policy, slip, pen, deadline, delay=0):
    """Direct per-bar execution. Entry is the next observed open plus adverse ticks."""
    tp, sl, hold, mode = policy
    t = a.t
    j = bar + 1 + delay
    if j >= len(t):
        raise ValueError("end of file before entry")
    entry = int(a.q[j, 0]) + d * slip
    stop = entry - d * sl * 4
    limit = entry + d * tp * 4
    pending = None
    protected = False
    collision = False
    gap = bool(t[j] != t[bar] + 1 + delay)
    for k in range(j, len(t)):
        o, h, l, c = map(int, a.q[k])
        if k > j and t[k] - t[k - 1] != 1:
            gap = True
        if o <= stop if d > 0 else o >= stop:
            px, reason = o - d * slip, PROTECT if protected else STOP
            break
        if o >= limit + pen if d > 0 else o <= limit - pen:
            px, reason = limit, TARGET
            break
        if pending or t[k] >= deadline or t[k] >= t[j] + hold:
            px = o - d * slip
            reason = pending or (DEADLINE if t[k] >= deadline else TIMED)
            break
        stop_hit = l <= stop if d > 0 else h >= stop
        target_hit = h >= limit + pen if d > 0 else l <= limit - pen
        if stop_hit:
            collision = target_hit
            px, reason = stop - d * slip, PROTECT if protected else STOP
            break
        if target_hit:
            px, reason = limit, TARGET
            break
        if t[k] + 1 >= deadline:
            pending = DEADLINE
        elif t[k] + 1 >= t[j] + hold:
            pending = TIMED
        elif mode == 1 and (c - entry) * d >= 2 * tp:
            stop = entry + d * 4
            protected = True
        elif mode in (2, 3) and a.core[k, mode - 2] == -d:
            pending = TREND
    else:
        px, reason = int(a.q[-1, 3]) - d * slip, UNRESOLVED
    return Position(
        int(bar),
        int(j),
        int(k),
        int(d),
        int(entry),
        int(px),
        int(reason),
        bool(gap),
        bool(collision),
        int(deadline),
    )


def run(b, cfg, slip=2, pen=1, delay=0, return_codes=False):
    """Reconstruct the signal stream and advance a single position in timestamp order."""
    a = b.sample
    masks = [b.masks[b.lookup[key]] for key in cfg["features"].values()]
    decisions = np.bitwise_and.reduce(masks, axis=0)
    opportunities = np.flatnonzero((decisions == 1) | (decisions == 2))
    trades = []
    codes = []
    filled = Counter()
    last_slot = None
    for p in opportunities:
        i = int(a.idx[p])
        now = a.t[i] + 1
        day = a.day[i]
        slot = (day, a.slot[p])
        w = (day + 3) // 7
        if last_slot == slot:
            continue
        if cfg.get("weekly_limit", 0) and filled[w] >= cfg["weekly_limit"]:
            continue
        if trades:
            last = trades[-1]
            if last.exit > i:
                continue
            if a.day[last.entry] == day and (
                cfg["cooldown"] == 1440 or now - a.t[last.entry] < cfg["cooldown"]
            ):
                continue
        s = 1 if decisions[p] == 1 else -1
        trade = run_one(a, i, s, cfg["exit"], slip, pen, int(a.cut[p]), delay)
        trades.append(trade)
        codes.append((int(p) + 1) * s)
        last_slot = slot
        filled[w] += 1
    if return_codes:
        return trades, np.asarray(codes, dtype=np.int32)
    return trades


def wilson(w, n):
    if not n:
        return None
    z = 1.95996398454
    adj = 1 + z * z / n
    p = w / n
    m = (p + z * z / (2 * n)) / adj
    r = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / adj
    return [round(x * 100, 2) for x in (m - r, m + r)]


def rr(x, n=3):
    return round(float(x), n) if x is not None and math.isfinite(x) else None


def describe_net(x):
    vals = np.asarray(x, dtype=float)
    n = len(vals)
    w = vals[vals > 0]
    l = vals[vals < 0]
    streak = 0
    longest = 0
    for v in x:
        streak = streak + 1 if v < 0 else 0
        longest = max(longest, streak)
    return dict(
        trades=n,
        wins=len(w),
        win_pct=rr(100 * len(w) / n if n else None),
        wilson95_pct=wilson(len(w), n),
        scratches=int(np.sum(vals == 0)),
        net_usd=rr(vals.sum()),
        positive_usd=rr(w.sum()),
        negative_usd=rr(l.sum()),
        pf=rr(w.sum() / -l.sum() if len(l) else None, 5),
        expectancy=rr(vals.mean() if n else None),
        avg_win=rr(w.mean() if len(w) else None),
        avg_loss=rr(l.mean() if len(l) else None),
        payoff=rr(w.mean() / -l.mean() if len(w) and len(l) else None),
        worst=rr(min(vals) if n else None),
        tail5_mean=rr(np.sort(vals)[: max(1, math.ceil(n * 0.05))].mean() if n else None),
        longest_loss_run=longest,
    )


def drawdown(pnl):
    eq = START + np.r_[0.0, np.cumsum(pnl, dtype=float)]
    high = np.maximum.accumulate(eq)
    dd = high - eq
    return dict(usd=rr(max(dd)), pct=rr(max(dd / high) * 100))


def by_week(a, trades, point):
    counts = np.zeros(a.nweek, dtype=int)
    wins = np.zeros_like(counts)
    gains = np.zeros(a.nweek)
    losses = np.zeros(a.nweek)
    for x in trades:
        wk = (a.day[x.exit] - a.first_mon) // 7
        if 0 <= wk < a.nweek:
            r = x.net(point)
            counts[wk] += 1
            wins[wk] += int(r > 0)
            gains[wk] += max(0, r)
            losses[wk] += max(0, -r)
    block = None
    if len(counts) > 1 and counts.sum():
        # Keep all trades in each sampled week together. No independent trade assumption.
        r = np.random.default_rng(2212).integers(0, len(counts), size=(4000, len(counts)))
        n = counts[r].sum(axis=1)
        g = gains[r].sum(axis=1)
        l = losses[r].sum(axis=1)

        def ci(v):
            return [rr(x, 3) for x in np.quantile(v, [0.025, 0.975])] if len(v) else None

        block = dict(
            win_pct=ci(100 * wins[r].sum(axis=1)[n > 0] / n[n > 0]),
            net=ci(g - l),
            pf_finite=ci(g[l > 0] / l[l > 0]),
            no_loss_draws=int(np.sum(l == 0)),
        )
    return dict(
        full=int(a.nweek),
        counts=counts.tolist(),
        min=int(min(counts)) if a.nweek else None,
        at_least_3=int(np.sum(counts >= 3)),
        at_least_3_wins=int(np.sum(wins >= 3)),
        flat=int(np.sum(counts == 0)),
        at_least_2=int(np.sum(counts >= 2)),
        excluded_partial_trades=int(len(trades) - sum(counts)),
        weekly_bootstrap95=block,
    )


def summarize(a, trades, point=20.0):
    net = [x.net(point) for x in trades]
    out = describe_net(net)
    days = np.arange(a.first, a.last + 1)
    sessions = list(days[(days + 3) % 7 < 5])
    daily = {d: 0.0 for d in sessions}
    marks = [START]
    equity = START
    entry_dist = []
    exit_dist = []
    same_day = []
    closed = []
    h = hashlib.sha256()
    for k, x in enumerate(trades):
        start, end = x.entry, x.exit
        if k:
            prior = trades[k - 1]
            if a.day[prior.entry] == a.day[start]:
                same_day.append(int(a.t[start] - a.t[prior.entry]))
            if prior.exit > start:
                raise AssertionError("overlapping positions")
        item = net[k]
        daily[a.day[end]] = daily.get(a.day[end], 0.0) + item
        if end > start:
            marks.extend(equity - FEE + (a.q[start:end, 3] - x.price) * x.side * point / 4)
        equity += item
        closed.append(equity)
        marks.append(equity)
        h.update(
            f"{a.t[x.signal]},{a.t[start]},{x.side},{x.price},{a.t[end]},{x.out},{x.reason}\n".encode()
        )
        # Ex post only. Do not feed centered windows into signal formation.
        for bucket, i, side, px in (
            (entry_dist, start, x.side, x.price),
            (exit_dist, end, -x.side, x.out),
        ):
            left, right = np.searchsorted(a.t, [a.t[i] - 5, a.t[i] + 6])
            clip = a.q[left:right]
            extreme = int(np.min(clip[:, 2]) if side > 0 else np.max(clip[:, 1]))
            bucket.append(int((px - extreme) * side))
    d = np.array([daily[x] for x in sorted(daily)], dtype=float)
    before = START + np.cumsum(d) - d
    ret = d / before if np.min(before) > 0 else np.zeros_like(before)
    std = ret.std(ddof=1) if len(ret) > 1 else 0.0
    down = np.sqrt(np.mean(np.minimum(0, ret) ** 2))
    marked = drawdown(np.diff(marks))
    elapsed = a.last - a.first + 1
    cagr = (equity / START) ** (365.2425 / elapsed) - 1 if equity > 0 else None
    halves = []
    middle = (a.first + a.last + 1) // 2
    for z in (False, True):
        seg = [v for x, v in zip(trades, net) if (a.day[x.entry] >= middle) == z]
        halves.append(describe_net(seg))
    out.update(
        annualized_trades=rr(len(trades) * 365.2425 / elapsed, 2),
        closed_dd=drawdown(net),
        daily_dd=drawdown(d),
        minute_dd=marked,
        minute_dd_points=rr(marked["usd"] / point),
        sharpe=rr(ret.mean() / std * np.sqrt(252) if std else None),
        sortino=rr(ret.mean() / down * np.sqrt(252) if down else None),
        calmar=rr(100 * cagr / marked["pct"] if cagr is not None and marked["pct"] else None),
        cagr_pct=rr(cagr * 100 if cagr is not None else None),
        worst_weekday=rr(d.min()),
        weeks=by_week(a, trades, point),
        halves=halves,
        ledger_sha256=h.hexdigest(),
        bracket_reasons=dict(Counter(LABELS[x.reason] for x in trades)),
        same_day_min_gap=min(same_day, default=None),
        same_day_pairs=len(same_day),
        gap_orders=sum(x.gap for x in trades),
        ambiguous=sum(x.collision for x in trades),
        past_deadline=sum(int(a.t[x.exit] > x.cutoff) for x in trades),
        crossing_date=sum(
            int(a.day[x.entry] != a.day[x.signal] or a.day[x.entry] != a.day[x.exit])
            for x in trades
        ),
        unresolved=sum(x.reason == UNRESOLVED for x in trades),
        net_losses_over_13pts=sum(int(-v > point * 13) for v in net),
        winners_net_13pts=sum(v >= point * 13 for v in net),
        winners_price_13pts=sum((x.out - x.price) * x.side >= 52 for x in trades),
        entry_dist_ticks_median_5min=rr(np.median(entry_dist) if entry_dist else None, 1),
        exit_dist_ticks_median_5min=rr(np.median(exit_dist) if exit_dist else None, 1),
        exact_entry_extreme=sum(v == 0 for v in entry_dist),
        exact_exit_extreme=sum(v == 0 for v in exit_dist),
    )
    return out


def verify_selection(a, b, tag, cfg, trades, codes, m):
    expected = cfg["discovery"]
    if hashlib.blake2b(codes.tobytes(), digest_size=16).hexdigest() != cfg["stream"]:
        raise ValueError(f"{tag} selected entry stream differs")
    ref = {
        "trades": m["trades"],
        "wins": m["wins"],
        "net_usd": m["net_usd"],
        "closed_dd_usd": m["closed_dd"]["usd"],
        "weeks_3plus": m["weeks"]["at_least_3"],
        "minimum_week": m["weeks"]["min"],
    }
    for key, v in ref.items():
        if v != expected[key]:
            raise ValueError(f"{tag} {key} {v} vs {expected[key]}")
    if m["unresolved"]:
        raise ValueError(f"{tag} unresolved order")


def analyze(a, short):
    features = set(k for r in short.values() for k in r["features"].values())
    b = Bank(a, features)
    point = 2 if a.name == "micro" else 20
    rows = {}
    for tag, cfg in short.items():
        results = {}
        for label, slip, delay in [("base", 2, 0), ("stress", 4, 0), ("delay_one_bar", 2, 1)]:
            trades, codes = run(b, cfg, slip=slip, delay=delay, return_codes=True)
            m = summarize(a, trades, point)
            if label == "base" and a.name == "discovery":
                verify_selection(a, b, tag, cfg, trades, codes, m)
            results[label] = m
        rows[tag] = results
        m = results["base"]
        print(
            a.name,
            tag,
            m["wins"],
            m["trades"],
            m["win_pct"],
            m["pf"],
            m["net_usd"],
            m["minute_dd"]["usd"],
            m["weeks"]["at_least_3"],
            results["stress"]["net_usd"],
            flush=True,
        )
    return dict(info=a.info(), results=rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--data", type=Path, default=BASE)
    p.add_argument("--window", choices=list(WINDOWS), required=True)
    args = p.parse_args()
    conf = json.loads(args.config.read_text())
    for key, value in conf["files"].items():
        if hashlib.sha256((HERE / key).read_bytes()).hexdigest() != value:
            raise ValueError(f"code changed since selection {key}")
    result = analyze(sample(args.window, args.data), conf["shortlist"])
    result["freeze_sha256"] = hashlib.sha256(args.config.read_bytes()).hexdigest()
    result["replay_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
