"""Fast chronological screening on the discovery period only.

Uses bitsets for causal eligibility, not result-dependent skipping. Independent
full replays of the selected rules must agree with the cached screening paths.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from data import BASE, sample
from engine import UNRESOLVED, choose, fill
from features import Bank
from numba import njit, prange

HERE = Path(__file__).resolve().parent
SEED = 22122026
# (target points, stop points, max holding minutes, management)
EXITS = np.array(
    [
        (13, 13, 30, 0),
        (13, 26, 60, 0),
        (13, 40, 120, 0),
        (13, 60, 180, 0),
        (13, 80, 180, 0),
        (13, 100, 180, 0),
        (16, 48, 120, 0),
        (20, 20, 60, 0),
        (20, 40, 120, 0),
        (20, 60, 180, 0),
        (20, 80, 180, 0),
        (20, 100, 180, 0),
        (25, 40, 120, 0),
        (25, 80, 180, 0),
        (30, 30, 120, 0),
        (30, 60, 180, 0),
        (30, 90, 180, 0),
        (40, 20, 120, 0),
        (40, 40, 180, 0),
        (40, 80, 180, 0),
        (50, 25, 120, 0),
        (50, 50, 180, 0),
        (50, 80, 180, 0),
        (75, 30, 180, 0),
        (75, 50, 180, 0),
        (100, 50, 240, 0),
        (150, 50, 240, 0),
        (20, 40, 120, 1),
        (40, 40, 180, 1),
        (75, 50, 180, 1),
        (100, 50, 240, 1),
        (50, 40, 180, 2),
        (100, 50, 240, 2),
        (150, 50, 240, 3),
        (75, 40, 240, 3),
        (25, 60, 180, 3),
    ],
    np.int32,
)


def configs(b, n):
    """Include the complete single event × clock × cadence grid, then sample interactions."""
    rng = np.random.default_rng(SEED)
    groups = [b.groupnames[g] for g in b.groups]
    basic = [
        [ev, clk] + [0] * (len(groups) - 2) + [cool]
        for ev in groups[0]
        for clk in groups[1]
        for cool in (240, 1440)
    ]
    pieces = [np.array(basic, dtype=np.int32)]
    for depth in range(5):
        k = (n + 4) // 5
        z = np.zeros((k, len(groups) + 1), np.int32)
        z[:, 0] = rng.choice(groups[0], k)
        z[:, 1] = rng.choice(groups[1], k)
        z[:, -1] = rng.choice([240, 1440], k)
        # Different depths. Give the HTF family a greater probability, never require it.
        priorities = rng.random((k, len(groups) - 2))
        priorities[:, 1] *= 0.48
        active = np.argsort(np.argsort(priorities, axis=1), axis=1) < (depth + 1)
        for j in range(2, len(groups)):
            z[:, j] = np.where(active[:, j - 2], rng.choice(groups[j], k), 0)
        pieces.append(z)
    return np.unique(np.concatenate(pieces), axis=0)


def pack(b):
    w = ((b.masks.shape[1] + 63) // 64) * 64
    out = np.zeros((len(b.names), 2, w // 64), np.uint64)
    for i in range(2):
        bits = np.packbits((b.masks & (1 << i)) != 0, axis=1, bitorder="little")
        if bits.shape[1] % 8:
            bits = np.pad(bits, ((0, 0), (0, 8 - bits.shape[1] % 8)))
        out[:, i] = bits.view("<u8")
    return out


@njit(cache=True)
def trailing_zeros(x):
    n = 0
    for d in (32, 16, 8, 4, 2, 1):
        if x & ((np.uint64(1) << np.uint64(d)) - np.uint64(1)) == 0:
            n += d
            x = x >> np.uint64(d)
    return n


@njit(cache=True, parallel=True)
def select(t, ix, days, slots, bits, rules, cap):
    out = np.zeros((len(rules), cap), np.int32)
    counts = np.zeros(len(rules), np.int32)
    for r in prange(len(rules)):
        row = rules[r]
        cool = row[-1]
        last_day = -1
        last_slot = -1
        last_fill = -(10**12)
        count = 0
        for word in range(bits.shape[2]):
            a = bits[row[0], 0, word] & bits[row[1], 0, word]
            b = bits[row[0], 1, word] & bits[row[1], 1, word]
            if (a | b) == 0:
                continue
            for j in range(2, len(row) - 1):
                k = row[j]
                if k:
                    a = a & bits[k, 0, word]
                    b = b & bits[k, 1, word]
                    if (a | b) == 0:
                        break
            union = a ^ b
            while union != 0:
                offset = trailing_zeros(union)
                p = word * 64 + offset
                union = union & (union - np.uint64(1))
                if days[p] == last_day and (
                    slots[p] == last_slot or cool == 1440 or t[ix[p]] + 1 - last_fill < cool
                ):
                    continue
                out[r, count] = (p + 1) if a & (np.uint64(1) << np.uint64(offset)) else -(p + 1)
                count += 1
                last_day = days[p]
                last_slot = slots[p]
                last_fill = t[ix[p] + 1]
        counts[r] = count
    return out, counts


@njit(cache=True)
def weekly_variants(orders, counts, days):
    """Take at most four positions per Monday-based ET week, without forcing trades."""
    out = np.zeros_like(orders)
    nout = np.zeros_like(counts)
    for r in range(len(counts)):
        n = 0
        week = -1
        current = 0
        for j in range(counts[r]):
            code = orders[r, j]
            p = abs(code) - 1
            w = (days[p] + 3) // 7
            if w != week:
                current = 0
                week = w
            if current < 4:
                out[r, n] = code
                n += 1
                current += 1
        nout[r] = n
    return out, nout


@njit(cache=True, parallel=True)
def exit_table(q, t, trend, ix, cut, policies, slip, pen):
    m = len(ix)
    pnl = np.empty((m * 2, len(policies)), np.int32)
    ended = np.empty_like(pnl)
    for p in prange(m):
        for z in range(2):
            side = 1 - 2 * z
            for k in range(len(policies)):
                tp, sl, hold, mode = policies[k]
                j, x, y, why, collision, gap = fill(
                    q, t, trend, ix[p], side, 4 * tp, 4 * sl, hold, mode, slip, pen, cut[p]
                )
                pnl[2 * p + z, k] = (x - y) * side - 1  # NQ $5 round-trip equals 1 tick
                ended[2 * p + z, k] = j if why != UNRESOLVED else -1
    return pnl, ended


@njit(cache=True, parallel=True)
def evaluate(orders, counts, idx, day, wk, nweeks, first, last, pnl, ended):
    # Return per-entry schedule and exit policy aggregates, not a fitted prediction.
    exits = pnl.shape[1]
    out = np.zeros((len(counts), exits, 14), np.float32)
    for r in prange(len(counts)):
        n = counts[r]
        if n < 40:
            continue
        weeks = np.zeros(nweeks, np.int32)
        blocks = np.zeros(4, np.int32)
        sums = np.zeros((4, exits))
        wins = np.zeros(exits)
        profit = np.zeros(exits)
        losses = np.zeros(exits)
        peak = np.zeros(exits)
        drawdown = np.zeros(exits)
        squares = np.zeros(exits)
        invalid = np.zeros(exits)
        prev_end = np.full(exits, -1, np.int32)
        for z in range(n):
            code = orders[r, z]
            p = abs(code) - 1
            row = 2 * p + (1 if code < 0 else 0)
            if wk[p] >= 0:
                weeks[wk[p]] += 1
            block = min(3, (day[p] - first) * 4 // (last - first + 1))
            blocks[block] += 1
            for k in range(exits):
                x = pnl[row, k]
                if ended[row, k] < 0 or prev_end[k] > idx[p]:
                    invalid[k] += 1
                prev_end[k] = ended[row, k]
                if x > 0:
                    wins[k] += 1.0
                profit[k] += max(x, 0)
                losses[k] += max(-x, 0)
                sums[block, k] += x
                squares[k] += x * x
                net = profit[k] - losses[k]
                peak[k] = max(peak[k], net)
                drawdown[k] = max(drawdown[k], peak[k] - net)
        enough = np.sum(weeks >= 3)
        worst = np.min(weeks)
        for k in range(exits):
            out[r, k, 0] = wins[k]
            out[r, k, 1] = profit[k]
            out[r, k, 2] = losses[k]
            out[r, k, 3] = drawdown[k]
            out[r, k, 4] = enough
            out[r, k, 5] = worst
            out[r, k, 6] = squares[k]
            out[r, k, 7] = invalid[k]
            out[r, k, 8:12] = sums[:, k]
            out[r, k, 12] = np.min(blocks)
            out[r, k, 13] = n
    return out


def scores(m, a):
    n = np.maximum(1.0, m[:, :, 13])
    w, g, l, dd, good, worst, sq, bad = [m[:, :, k] for k in range(8)]
    wr = w / n
    pf = g / np.maximum(1.0, l)
    net = g - l
    pace = n * 365.2425 / (a.last - a.first + 1)
    ratio = net / np.maximum(1.0, dd)
    se = np.sqrt(np.maximum(1.0, sq - net**2 / n))
    t = net / se
    minblock = m[:, :, 8:12].min(axis=2)
    pos = (m[:, :, 8:12] > 0).sum(axis=2)
    coverage = good / a.nweek
    count_ok = (pace >= 160) & (pace <= 200)
    eligible = (m[:, :, 13] >= 40) & (bad == 0)
    goal = eligible & (pf >= 2.1) & (wr >= 0.92) & (worst >= 3) & count_ok & (net > 0)
    base = eligible & (m[:, :, 12] >= 18) & (pace >= 145) & (pace <= 240) & (net > 0) & (l > 0)
    balanced = (
        t
        + 1.6 * wr
        + 0.55 * pos
        + 2.5 * coverage
        + 0.12 * np.minimum(8.0, ratio)
        + np.minimum(0.0, minblock / se)
    )
    return {
        "balanced": (balanced, base & count_ok),
        "joint": (balanced + 2 * wr, base & count_ok & (pf >= 2.1) & (wr >= 0.92)),
        "consistent": (balanced + 3 * wr, base & count_ok & (worst >= 3)),
        "controlled_stop": (
            balanced + wr,
            base & count_ok & (EXITS[:, 0] * 3 >= EXITS[:, 1]) & (wr >= 0.72),
        ),
        "higher_hit": (wr + 0.01 * t, base & count_ok & (EXITS[:, 0] >= 20) & (pf > 1.4)),
        "high_hit": (wr + 0.002 * t, base & count_ok & (pf > 1.1)),
        "weekly": (balanced + 0.3 * worst, eligible & (worst >= 3) & (net > 0) & (pace <= 330)),
        "stable": (minblock / se + 0.13 * t, base & count_ok),
        "trend": (balanced, base & count_ok & (EXITS[:, 3] >= 2)),
        "large_target": (balanced, base & count_ok & (EXITS[:, 0] >= 100)),
        "timed": (balanced, base & count_ok & (EXITS[:, 2] <= 60)),
        "payoff": (balanced, base & count_ok & (EXITS[:, 0] >= EXITS[:, 1])),
        "risk": (ratio + 0.2 * pos, base & count_ok),
        "unrestricted_hit": (wr + 0.0001 * pf, eligible & count_ok & (l > 0)),
    }, dict(
        minimum40=eligible,
        count_band=eligible & count_ok,
        high_hit=eligible & count_ok & (wr >= 0.92),
        earlier_tier=eligible & count_ok & (wr >= 0.85),
        high_pf=eligible & count_ok & (pf >= 2.1),
        both=eligible & count_ok & (wr >= 0.92) & (pf >= 2.1),
        weekly_band=eligible & count_ok & (worst >= 3),
        strict=goal,
        strict_no_count=eligible & (worst >= 3) & (pf >= 2.1) & (wr >= 0.92) & (net > 0),
    )


def predict_metrics(x):
    n = int(x[13])
    return dict(
        trades=n,
        wins=int(x[0]),
        win_pct=round(float(x[0]) * 100 / n, 3),
        net_usd=int(x[1] - x[2]) * 5,
        gross_positive_usd=int(x[1]) * 5,
        gross_negative_usd=-int(x[2]) * 5,
        pf=round(float(x[1] / x[2]), 5) if x[2] else None,
        closed_dd_usd=int(x[3]) * 5,
        weeks_3plus=int(x[4]),
        minimum_week=int(x[5]),
        four_block_net_usd=[int(v) * 5 for v in x[8:12]],
    )


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make_tables(a):
    return exit_table(a.q, a.t, a.core, a.idx, a.cut, EXITS, 2, 1)


def search(b, rules, table, batch=2048):
    import time

    a = b.sample
    bits = pack(b)
    cap = 3 * (a.last - a.first + 1)
    seen = set()
    candidates = {}
    boards = {}
    totals = {}
    nonempty = 0
    t0 = time.monotonic()
    for start in range(0, len(rules), batch):
        r = rules[start : start + batch]
        orders, counts = select(a.t, a.idx, a.days, a.slot, bits, r, cap)
        if start == 0:
            for j in range(0, len(r), max(1, len(r) // 24)):
                test = choose(a.t, a.idx, a.days, a.slot, b.masks, r[j, :-1], r[j, -1])
                np.testing.assert_array_equal(test, orders[j, : counts[j]])
        nonempty += int(np.sum(counts > 0))
        # No substitutions after the fourth trade. A weekly cap can be applied
        # before full exit replay because it drops only the tail of each week.
        capped, nc = weekly_variants(orders, counts, a.days)
        orders = np.stack([orders, capped], axis=1).reshape(2 * len(r), cap)
        counts = np.stack([counts, nc], axis=1).ravel()
        valid = np.flatnonzero(counts >= 40)
        if not len(valid):
            continue
        keys = {}
        for j in valid:
            key = hashlib.blake2b(orders[j, : counts[j]].tobytes(), digest_size=16).digest()
            if key not in seen:
                keys[j] = key
                seen.add(key)
        if not keys:
            continue
        fil = np.fromiter(keys.keys(), dtype=int)
        metrics = evaluate(
            orders[fil], counts[fil], a.idx, a.days, a.wk, a.nweek, a.first, a.last, *table
        )
        boards, gates = scores(metrics, a)
        for tag, check in gates.items():
            totals[tag] = totals.get(tag, 0) + int(check.sum())
        for tag, (sc, eligible) in boards.items():
            if not eligible.any():
                continue
            sc = np.where(eligible, sc, -np.inf)
            # One policy per stream per board. Keep enough per role for global de-duplication.
            top = np.argmax(sc, axis=1)
            values = sc[np.arange(len(top)), top]
            rows = np.argsort(-values, kind="stable")[:24]
            led = candidates.setdefault(tag, [])
            for i in rows:
                if not np.isfinite(values[i]):
                    break
                j = int(fil[i])
                k = int(top[i])
                rule = r[j // 2]
                led.append(
                    dict(
                        score=float(values[i]),
                        config_id=int(start + j // 2),
                        exit_id=k,
                        weekly_limit=(4 if j % 2 else 0),
                        features={g: b.names[rule[s]] for s, g in enumerate(b.groups) if rule[s]},
                        cooldown=int(rule[-1]),
                        exit=EXITS[k].tolist(),
                        stream=keys[j].hex(),
                        discovery=predict_metrics(metrics[i, k]),
                    )
                )
            led.sort(key=lambda x: (-x["score"], x["config_id"], x["weekly_limit"], x["exit_id"]))
            del led[24:]
        if start % (batch * 20) == 0:
            print(start, len(seen), round(time.monotonic() - t0, 1), flush=True)
    short = {}
    saved = set()
    for tag in boards:
        led = candidates.get(tag, [])
        for item in led:
            if item["stream"] not in saved:
                short[tag] = item
                saved.add(item["stream"])
                break
    return dict(
        distinct_signal_specs=len(rules),
        nonempty=nonempty,
        exit_policies=len(EXITS),
        weekly_limits=[0, 4],
        nominal_pairs=len(rules) * len(EXITS) * 2,
        unique_40plus_streams=len(seen),
        counts=totals,
        shortlist=short,
        board_leaders={k: v[0] for k, v in candidates.items() if v},
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=BASE)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--draws", type=int, default=1200000)
    args = p.parse_args()
    a = sample("discovery", args.data)
    b = Bank(a)
    rules = configs(b, args.draws)
    print(a.info(), len(rules), flush=True)
    result = search(b, rules, make_tables(a))
    result.update(
        seed=SEED,
        draws=args.draws,
        source=a.info(),
        files={
            x: digest(HERE / x)
            for x in [
                "engine.py",
                "data.py",
                "features.py",
                "search.py",
                "../macro_calendar/events.csv",
                "../macro_calendar/build.py",
                "../macro_calendar/evidence.csv",
            ]
        },
        rule_sha=hashlib.sha256(rules.tobytes()).hexdigest(),
        exit_columns=["target_pts", "stop_pts", "hold_minutes", "management_mode"],
        feature_counts={k: len(v) for k, v in b.groupnames.items()},
    )
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["counts"])
    for tag, item in result["shortlist"].items():
        print(tag, item["discovery"], flush=True)


if __name__ == "__main__":
    main()
