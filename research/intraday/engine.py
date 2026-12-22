"""Causal minute engine. All execution prices are integer ticks, t is UTC minutes."""

from __future__ import annotations

import numpy as np
from numba import njit

UNRESOLVED, TARGET, STOP, TIMED, PROTECT, TREND, DEADLINE = range(7)
LABELS = ("unresolved", "target", "stop", "time", "protected stop", "trend", "session")


@njit(cache=True)
def fill(q, t, trend, signal, side, tp, risk, hold, mode, slip, pen, cutoff):
    """Per-unit bracket from the next available open. Report late or missing bars.
    mode 0 fixed, 1 close-confirmed protection, 2/3 confirmed 10/20m exit.
    Gap stop/limit orders still work immediately before a pending market exit.
    """
    k = signal + 1
    if k >= len(t):
        return signal, 0, 0, UNRESOLVED, 0, 1
    entry = int(q[k, 0]) + side * slip
    stop = entry - side * risk
    target = entry + side * tp
    expiry = t[k] + hold
    reason = STOP
    pending = 0
    gap = 0
    for j in range(k, len(t)):
        if t[j] != t[j - 1] + 1:
            gap = 1
        op = int(q[j, 0])
        # Favorable and adverse extrema for this position
        hi = int(q[j, 1]) if side == 1 else int(q[j, 2])
        lo = int(q[j, 2]) if side == 1 else int(q[j, 1])
        if side * (op - stop) <= 0:
            return j, op - side * slip, entry, reason, 0, gap
        if side * (op - target) >= pen:
            return j, target, entry, TARGET, 0, gap
        if pending != 0 or t[j] >= cutoff or t[j] >= expiry:
            why = pending if pending else (DEADLINE if t[j] >= cutoff else TIMED)
            return j, op - side * slip, entry, why, 0, gap
        stop_hit = side * (lo - stop) <= 0
        target_hit = side * (hi - target) >= pen
        if stop_hit:
            return j, stop - side * slip, entry, reason, int(target_hit), gap
        if target_hit:
            return j, target, entry, TARGET, 0, gap
        # Signal conditions evaluated at the close. New orders take effect on j+1.
        if t[j] + 1 >= cutoff:
            pending = DEADLINE
        elif t[j] + 1 >= expiry:
            pending = TIMED
        elif mode == 1 and side * (int(q[j, 3]) - entry) * 2 >= tp:
            stop = entry + side * 4
            reason = PROTECT
        elif mode >= 2 and trend[j, mode - 2] == -side:
            pending = TREND
    return len(t) - 1, int(q[-1, 3]) - side * slip, entry, UNRESOLVED, 0, gap


@njit(cache=True)
def st(q, n, f):
    """Wilder ATR and Supertrend, +1 is up (the reverse of TradingView's sign)."""
    size = len(q)
    line = np.full(size, np.nan)
    direction = np.zeros(size, np.int8)
    atr = np.full(size, np.nan)
    upper = lower = total = 0.0
    for i in range(size):
        h, l, c = q[i, 1], q[i, 2], q[i, 3]
        prev = q[i - 1, 3] if i else c
        tr = max(h - l, abs(h - prev), abs(l - prev))
        if i < n:
            total += tr
            if i < n - 1:
                continue
            a = total / n
        else:
            a = (atr[i - 1] * (n - 1) + tr) / n
        atr[i] = a
        up = (h + l) / 2 + f * a
        dn = (h + l) / 2 - f * a
        if i == n - 1:
            upper, lower = up, dn
            sign = -1
        else:
            upper = up if up < upper or prev > upper else upper
            lower = dn if dn > lower or prev < lower else lower
            sign = (-1 if c < lower else 1) if direction[i - 1] == 1 else (1 if c > upper else -1)
        direction[i] = sign
        line[i] = lower if sign == 1 else upper
    return direction, line, atr


@njit(cache=True)
def context(t, q, tf, n, f, ha):
    """Use only the prior completed exchange-clock bucket, equivalent to [1] at its successor."""
    m = len(t)
    buckets = np.empty((m, 4), np.float64)
    labels = np.empty(m, np.int32)
    count = 0
    prev = -1
    for i in range(m):
        key = t[i] // tf
        if i == 0 or key != prev:
            buckets[count, 0] = q[i, 0]
            buckets[count, 1] = q[i, 1]
            buckets[count, 2] = q[i, 2]
            count += 1
            prev = key
        labels[i] = count - 2
        k = count - 1
        buckets[k, 1] = max(buckets[k, 1], q[i, 1])
        buckets[k, 2] = min(buckets[k, 2], q[i, 2])
        buckets[k, 3] = q[i, 3]
    if ha:
        for k in range(count):
            o, h, l, c = buckets[k]
            x = (o + c) / 2 if k == 0 else (buckets[k - 1, 0] + buckets[k - 1, 3]) / 2
            y = (o + h + l + c) / 4
            buckets[k, 0] = x
            buckets[k, 1] = max(h, x, y)
            buckets[k, 2] = min(l, x, y)
            buckets[k, 3] = y
    s, r, _ = st(buckets[:count], n, f)
    signs = np.zeros(m, np.int8)
    lines = np.full(m, np.nan)
    for i in range(m):
        j = labels[i]
        if j >= 0:
            signs[i], lines[i] = s[j], r[j]
    return signs, lines


@njit(cache=True)
def choose(t, idx, day, slot, masks, rules, cool):
    """Single chart-position opportunities encoded as signed one-based indices.
    Day mode uses cool=1440. Intraday mode still caps one entry per trading block.
    """
    result = np.empty(len(idx), np.int32)
    n = 0
    last_day = -1
    last_slot = -1
    last_fill = -(10**12)
    for p in range(len(idx)):
        if day[p] == last_day and (
            slot[p] == last_slot or cool == 1440 or t[idx[p]] + 1 - last_fill < cool
        ):
            continue
        mask = 3
        for k in rules:
            mask = mask & masks[k, p]
            if mask == 0:
                break
        if mask != 1 and mask != 2:
            continue
        result[n] = (p + 1) if mask == 1 else -(p + 1)
        n += 1
        last_day = day[p]
        last_slot = slot[p]
        last_fill = t[idx[p] + 1]
    return result[:n]
