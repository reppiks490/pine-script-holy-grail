"""Directional masks. A long bit is 1, a short bit is 2, both disqualify a trigger."""

import numpy as np
import pandas as pd
from engine import st
from numba import njit


def lag(x, n=1):
    y = np.empty(len(x), dtype=float)
    y[:n] = np.nan
    y[n:] = x[:-n]
    return y


def rolling(x, n, op):
    return getattr(pd.Series(x).rolling(n), op)().to_numpy()


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


@njit(cache=True)
def frozen_ranges(q, volume, day, minute):
    """Rolling ETH session ranges and VWAP. Never read a future value from the group."""
    out = np.full((16, len(q)), np.nan)
    session = -1
    prev_h = prev_l = prev_c = np.nan
    rth_h = rth_l = rth_c = np.nan
    ov_o = ov_h = ov_l = ov_c = pre_o = pre_c = am_o = am_h = am_l = am_c = np.nan
    av = sv = 0.0
    for i in range(len(q)):
        m = minute[i]
        d = day[i] + int(m >= 1080)
        if d != session:
            if np.isfinite(rth_c):
                prev_h, prev_l, prev_c = rth_h, rth_l, rth_c
            ov_o = ov_h = ov_l = ov_c = pre_o = pre_c = am_o = am_h = am_l = am_c = np.nan
            rth_h = rth_l = rth_c = np.nan
            av = sv = 0.0
            session = d
        o, h, l, c = q[i]
        av += (h + l + c) / 3 * volume[i]
        sv += volume[i]
        if m >= 1080 or m < 510:
            if np.isnan(ov_o):
                ov_o, ov_h, ov_l = o, h, l
            ov_h = max(ov_h, h)
            ov_l = min(ov_l, l)
            ov_c = c
        if 510 <= m < 570:
            if np.isnan(pre_o):
                pre_o = o
            pre_c = c
        if 570 <= m < 960:
            if np.isnan(rth_h):
                rth_h, rth_l = h, l
            rth_h = max(rth_h, h)
            rth_l = min(rth_l, l)
            rth_c = c
            if m < 600:
                if np.isnan(am_o):
                    am_o, am_h, am_l = o, h, l
                am_h = max(am_h, h)
                am_l = min(am_l, l)
                am_c = c
        if 510 <= m < 1080:
            out[0, i], out[1, i], out[2, i], out[3, i] = ov_o, ov_h, ov_l, ov_c
        out[4, i], out[5, i], out[6, i] = prev_h, prev_l, prev_c
        if 570 <= m < 1080:
            out[7, i], out[8, i] = pre_o, pre_c
        if 600 <= m < 1080:
            out[9, i], out[10, i], out[11, i], out[12, i] = am_o, am_h, am_l, am_c
        out[13, i] = av / sv if sv > 0 else np.nan
        out[14, i], out[15, i] = rth_h, rth_l
    return out


class Bank:
    groups = (
        "event",
        "clock",
        "phase",
        "trend",
        "bias",
        "strength",
        "regime",
        "location",
        "quality",
    )

    def __init__(self, a, subset=None):
        self.sample = a
        self.names = ["Any"]
        self.groupnames = {g: [] for g in self.groups}
        self._masks = [np.full(len(a.idx), 3, dtype=np.uint8)]
        self.subset = subset
        self.build(a)
        self.masks = np.stack(self._masks)
        del self._masks
        self.lookup = {k: i for i, k in enumerate(self.names)}
        assert len(self.lookup) == len(self.names)

    def add(self, g, label, long, short=None):
        if self.subset is not None and label not in self.subset:
            return
        if short is None:
            short = long
        idx = self.sample.idx
        a = long[idx].astype(np.uint8) + short[idx].astype(np.uint8) * 2
        if g == "event":
            a[a == 3] = 0
        self.groupnames[g].append(len(self.names))
        self.names.append(label)
        self._masks.append(a)

    def build(self, a):
        q = a.q.astype(float)
        o, h, l, c = q.T
        v = a.volume
        m = a.minute
        add = self.add
        pc = lag(c)
        ph = lag(h)
        pl = lag(l)
        up = c > o
        dn = c < o
        body = c - o
        atr = st(q, 14, 3.0)[2]
        rng = np.maximum(1.0, h - l)
        strength = (c - l) / rng
        uw = (h - np.maximum(o, c)) / rng
        lw = (np.minimum(o, c) - l) / rng
        roll20 = rolling(v, 20, "mean")
        rv = v / np.maximum(1.0, roll20)
        (
            ov_o,
            ov_h,
            ov_l,
            ov_c,
            prh,
            prl,
            prc,
            pre_o,
            pre_c,
            am_o,
            am_h,
            am_l,
            am_c,
            vwap,
            _rth_h,
            _rth_l,
        ) = frozen_ranges(q, v, a.day, m)
        # Entry technologies include trend, pullback, exhaustion, sweep and confirmed pivots.
        add("event", "First body", up, dn)
        add("event", "Body fade", dn, up)
        add(
            "event",
            "Engulf",
            up & (pc < lag(o)) & (o <= pc) & (c >= lag(o)),
            dn & (pc > lag(o)) & (o >= pc) & (c <= lag(o)),
        )
        add("event", "Wick 50", lw >= 0.5, uw >= 0.5)
        add("event", "Impulse", body > atr, -body > atr)
        add("event", "Impulse fade", -body > atr, body > atr)
        add(
            "event",
            "Inside break",
            (c > ph) & (ph <= lag(h, 2)) & (pl >= lag(l, 2)),
            (c < pl) & (ph <= lag(h, 2)) & (pl >= lag(l, 2)),
        )
        for n in (2, 3, 5, 8, 13, 20, 30, 60, 120):
            top = rolling(ph, n, "max")
            bot = rolling(pl, n, "min")
            add("event", f"Break {n}", c > top, c < bot)
            add("event", f"Fade break {n}", c < bot, c > top)
            add("event", f"Sweep {n}", (l < bot) & (c > bot), (h > top) & (c < top))
            add("event", f"Rejection {n}", (l < bot) & up & (c > bot), (h > top) & dn & (c < top))
            add("event", f"First test {n}", l < bot, h > top)
            add("event", f"Volume break {n}", (c > top) & (rv > 1.4), (c < bot) & (rv > 1.4))
            if n <= 8:
                # Pivot is known on the final right-hand bar only. Ties to its right fail.
                hi = (lag(h, n) >= lag(rolling(h, n, "max"), n + 1)) & (
                    lag(h, n) > rolling(h, n, "max")
                )
                lo = (lag(l, n) <= lag(rolling(l, n, "min"), n + 1)) & (
                    lag(l, n) < rolling(l, n, "min")
                )
                add("event", f"Pivot {n}", lo, hi)
                add("event", f"Pivot break {n}", hi, lo)
        for n in (3, 5, 8):
            stretch_dn = rolling((c < pc).astype(float), n, "sum") == n
            stretch_up = rolling((c > pc).astype(float), n, "sum") == n
            add("event", f"Run {n}", stretch_up, stretch_dn)
            add("event", f"Run fade {n}", stretch_dn, stretch_up)
            add("event", f"Exhaustion {n}", (lag(stretch_dn) > 0) & up, (lag(stretch_up) > 0) & dn)
        for n in (5, 9, 13, 21, 34, 55, 100, 200):
            ref = ema(c, n)
            add(
                "event",
                f"Reclaim EMA {n}",
                (pc <= lag(ref)) & (c > ref),
                (pc >= lag(ref)) & (c < ref),
            )
            add(
                "event",
                f"Pullback EMA {n}",
                (l <= ref) & (c > ref) & up,
                (h >= ref) & (c < ref) & dn,
            )
            add("strength", f"Side EMA {n}", c > ref, c < ref)
            add("strength", f"Against EMA {n}", c < ref, c > ref)
        for n, f in ((5, 1.5), (7, 2.0), (10, 2.5), (10, 3.0), (14, 3.5), (20, 4.0)):
            dr, line, _ = st(q, n, f)
            prev = lag(dr)
            tag = f"{n}x{f:g}"
            add("event", "Flip " + tag, (dr == 1) & (prev == -1), (dr == -1) & (prev == 1))
            add("event", "Fade flip " + tag, (dr == -1) & (prev == 1), (dr == 1) & (prev == -1))
            add(
                "event",
                "Bounce " + tag,
                (l <= line + atr * 0.35) & (dr == 1) & up,
                (h >= line - atr * 0.35) & (dr == -1) & dn,
            )
            add("strength", "ST " + tag, dr > 0, dr < 0)
        for tag, ref in (
            ("VWAP", vwap),
            ("OV mid", (ov_h + ov_l) * 0.5),
            ("Cash close", prc),
            ("IB mid", (am_h + am_l) * 0.5),
            ("OV close", ov_c),
            ("ETH open", ov_o),
        ):
            add("event", "Cross " + tag, (pc <= lag(ref)) & (c > ref), (pc >= lag(ref)) & (c < ref))
            add("event", "Reject " + tag, (l <= ref) & (c > ref) & up, (h >= ref) & (c < ref) & dn)
            add("location", "Above " + tag, c > ref, c < ref)
            add("location", "Below " + tag, c < ref, c > ref)
        for tag, hi, lo in (("OV", ov_h, ov_l), ("Prior", prh, prl), ("IB", am_h, am_l)):
            width = hi - lo
            rel = (c - lo) / np.where(width > 0, width, np.nan)
            add("event", "Edge reject " + tag, (l < lo) & (c > lo), (h > hi) & (c < hi))
            add("event", "Edge break " + tag, (pc <= hi) & (c > hi), (pc >= lo) & (c < lo))
            for parts in (4, 8, 16):
                step = np.where(width > 0, width / parts, np.nan)
                # Levels are identified from the preceding close against a known range.
                lower = lo + np.floor((pc - lo) / step) * step
                upper = lower + step
                add(
                    "event",
                    f"Grid {tag} {parts}",
                    (l <= lower) & (c > lower),
                    (h >= upper) & (c < upper),
                )
                add("event", f"Grid run {tag} {parts}", c > upper, c < lower)
            add("location", "Lower 3/8 " + tag, rel <= 0.375, rel >= 0.625)
            add("location", "Upper 3/8 " + tag, rel >= 0.625, rel <= 0.375)
            add("location", "Inner " + tag, (rel > 0.375) & (rel < 0.625))
            add("location", "Outside " + tag, rel >= 1, rel <= 0)
            add("location", "Fade outside " + tag, rel <= 0, rel >= 1)
        for tf in (5, 10, 15, 20, 30, 60, 120):
            for ha in (False, True):
                for n, f in ((7, 2.0), (10, 3.0), (14, 3.5)):
                    tag = f"{tf}m {'HA' if ha else 'real'} {n}x{f:g}"
                    dr, line = a.higher(tf, n, f, ha)
                    add("trend", tag, dr == 1, dr == -1)
                    if tf in (10, 20, 60):
                        add("trend", "Fade " + tag, dr == -1, dr == 1)
                    if n == 10:
                        add(
                            "event",
                            "HTF turn " + tag,
                            (dr == 1) & (lag(dr) == -1),
                            (dr == -1) & (lag(dr) == 1),
                        )
                        add(
                            "event",
                            "HTF retest " + tag,
                            (dr == 1) & (l < line + atr * 0.5) & up,
                            (dr == -1) & (h > line - atr * 0.5) & dn,
                        )
        for n, f in ((7, 2.0), (10, 3.0), (14, 3.5)):
            aa = a.higher(10, n, f, True)[0]
            bb = a.higher(20, n, f, True)[0]
            cc = a.higher(60, n, f, False)[0]
            tag = f" {n}x{f:g}"
            add("trend", "HA pair" + tag, (aa == 1) & (bb == 1), (aa == -1) & (bb == -1))
            add(
                "trend",
                "Triple" + tag,
                (aa == 1) & (bb == 1) & (cc == 1),
                (aa == -1) & (bb == -1) & (cc == -1),
            )
            add("trend", "HA split 20" + tag, (aa == -1) & (bb == 1), (aa == 1) & (bb == -1))
            add("trend", "HA split 10" + tag, (aa == 1) & (bb == -1), (aa == -1) & (bb == 1))
        for tag, b in (
            ("OV", ov_c - ov_o),
            ("Drive", pre_c - pre_o),
            ("IB", am_c - am_o),
            ("Gap", pre_c - prc),
            ("Gap830", ov_c - prc),
            ("ETH", c - ov_o),
            ("Prev5", c - lag(c, 5)),
            ("Prev30", c - lag(c, 30)),
            ("Prev60", c - lag(c, 60)),
        ):
            add("bias", tag + " trend", b > 0, b < 0)
            add("bias", tag + " fade", b < 0, b > 0)
        add(
            "bias", "OV and drive", (ov_c > ov_o) & (pre_c > pre_o), (ov_c < ov_o) & (pre_c < pre_o)
        )
        add(
            "bias",
            "Drive reverses OV",
            (ov_c < ov_o) & (pre_c > pre_o),
            (ov_c > ov_o) & (pre_c < pre_o),
        )
        add(
            "bias",
            "OV end quartile",
            ov_c > ov_l + 0.75 * (ov_h - ov_l),
            ov_c < ov_l + 0.25 * (ov_h - ov_l),
        )
        add("bias", "OV above prior", ov_c > prh, ov_c < prl)
        for label, test in (
            ("High volume", rv > 1.2),
            ("Climax volume", rv > 1.8),
            ("Quiet volume", rv < 0.85),
            ("Wide", rng > atr * 1.25),
            ("Narrow", rng < atr * 0.8),
            ("Active ATR", atr >= 40),
            ("Slow ATR", atr < 40),
            ("Quiet ATR", atr < 24),
            ("Very active ATR", atr >= 60),
            ("Expanding", atr > rolling(atr, 50, "mean")),
            ("Contracting", atr < rolling(atr, 50, "mean")),
            ("Wide overnight", ov_h - ov_l >= 600),
            ("Narrow overnight", ov_h - ov_l < 600),
        ):
            add("regime", label, test)
        for tag, yes, no in (
            ("Body", up, dn),
            ("Opposite", dn, up),
            ("Strong", strength > 0.7, strength < 0.3),
            ("Wick", lw > 0.25, uw > 0.25),
            ("Tail", lw > 0.4, uw > 0.4),
            ("Expansion", body > atr * 0.5, body < -atr * 0.5),
            ("Long", m >= 0, m < 0),
            ("Short", m < 0, m >= 0),
            ("New close", c > pc, c < pc),
        ):
            add("quality", tag, yes, no)
        for start, end in (
            (120, 470),
            (120, 240),
            (180, 360),
            (240, 470),
            (360, 470),
            (510, 570),
            (510, 600),
            (510, 750),
            (570, 585),
            (570, 600),
            (570, 615),
            (570, 630),
            (570, 660),
            (570, 690),
            (570, 750),
            (585, 630),
            (585, 690),
            (600, 690),
            (600, 750),
            (630, 750),
            (660, 750),
            (810, 930),
            (840, 930),
            (900, 930),
            (570, 930),
            (120, 930),
        ):
            add("clock", f"Min {start}-{end}", (m >= start) & (m < end))
        for n, w in ((15, 5), (30, 10), (60, 15)):
            for k in range(0, n, w):
                add("phase", f"Phase {n} {k} {w}", (m % n >= k) & (m % n < k + w))
        add("phase", "Fives", m % 5 == 4)
        add("phase", "09 14", ((m + 1) % 15 == 0) | ((m + 1) % 15 == 10))
        # One-minute rendering of quarters of a 90m cycle. An inferred timing hypothesis.
        quarter = (m - 540) % 90
        for offset in (0, 22, 45, 67):
            delta = (quarter - offset + 45) % 90 - 45
            add("phase", f"90m partial {offset}", np.abs(delta) <= 5)
        beat = np.isin(quarter, [0, 22, 45, 67])
        add("phase", "22m30 anchors", beat)
        add(
            "phase",
            "22m30 windows",
            np.isin(quarter, [j + k for j in (0, 22, 45, 67) for k in range(5)]),
        )
        add(
            "phase",
            "22m30 prior",
            np.isin(quarter, [(j - k) % 90 for j in (0, 22, 45, 67) for k in range(1, 6)]),
        )
        self.macro(a)

    def macro(self, a):
        import sys

        from data import ROOT

        sys.path.insert(0, str(ROOT))
        from research.macro_calendar.build import release_times

        all_times = release_times("gate")
        ts = a.t
        values = np.array(sorted(int(t.timestamp()) // 60 for _, t in all_times))
        distance = ts - values[np.maximum(0, np.searchsorted(values, ts, side="right") - 1)]
        ahead = values[np.minimum(len(values) - 1, np.searchsorted(values, ts, side="left"))] - ts
        days = np.array(
            [
                int(
                    (np.datetime64(t.date()) - np.datetime64("1970-01-01")) / np.timedelta64(1, "D")
                )
                for _, t in all_times
            ]
        )
        self.add("regime", "After release", (distance >= 0) & (distance < 180))
        self.add("regime", "Quiet calendar", ~np.isin(a.day, days))
        self.add("regime", "Scheduled day", np.isin(a.day, days))
        self.add(
            "regime",
            "Outside news",
            ~(((distance >= 0) & (distance < 20)) | ((ahead >= 0) & (ahead <= 30))),
        )
