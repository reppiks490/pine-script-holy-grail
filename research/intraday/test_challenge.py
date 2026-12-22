"""Independent chronology and accounting checks for the intraday discovery screen.

Run directly with this folder on the import path. Only the final test uses real
prices, limited to the discovery sample. Synthetic orders do not rank strategies.
"""
from __future__ import annotations

import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import data
import engine
import features
import numpy as np
import search

ET = ZoneInfo("America/New_York")


def tape(size=4000):
    """Deterministic integer-tick prices and a next-bar time for every eligible signal."""
    start = datetime(2025, 6, 10, 0, tzinfo=ET)
    t = int(start.timestamp()) // 60 + np.arange(size, dtype=np.int64)
    day = data.day_number("2025-06-10") + np.arange(size, dtype=np.int32) // 1440
    minute = np.arange(size, dtype=np.int32) % 1440
    rng = np.random.default_rng(8675309)
    close = 64000 + np.cumsum(rng.integers(-21, 22, size))
    op = np.r_[64000, close[:-1]] + rng.integers(-3, 4, size)
    high = np.maximum(op, close) + rng.integers(0, 11, size)
    low = np.minimum(op, close) - rng.integers(0, 11, size)
    q = np.column_stack((op, high, low, close)).astype(np.int32)
    return data.Sample("fixture", Path("synthetic"), day[0], day[-1], t, q,
                       rng.uniform(1, 100, size), day, minute)


def scalar_fill(s, bar, side, policy, deadline, slip=2, penetration=1):
    """Measure all prices as signed distances from a zero entry, so either side is long."""
    reward, loss, hold, mode = map(int, policy)
    reward *= 4
    floor = -loss * 4
    first = bar + 1
    entry = int(s.q[first, 0]) + side * slip
    expiry = s.t[first] + hold
    scheduled = None
    missed = False
    for j in range(first, len(s.t)):
        missed |= s.t[j] - s.t[j-1] > 1
        op, high, low, close = [(int(p) - entry) * side for p in s.q[j]]
        bottom, top = sorted((high, low))
        stop_order = engine.PROTECT if floor > 0 else engine.STOP
        tie = 0
        # A resting bracket precedes a queued market exit at a gapped open.
        if op <= floor:
            result, reason = op - slip, stop_order
        elif op >= reward + penetration:
            result, reason = reward, engine.TARGET
        elif scheduled or s.t[j] >= min(expiry, deadline):
            reason = scheduled or (engine.DEADLINE if s.t[j] >= deadline else engine.TIMED)
            result = op - slip
        elif bottom <= floor:
            result, reason = floor - slip, stop_order
            tie = int(top >= reward + penetration)
        elif top >= reward + penetration:
            result, reason = reward, engine.TARGET
        else:
            if min(deadline, expiry) <= s.t[j] + 1:
                scheduled = engine.DEADLINE if deadline <= expiry else engine.TIMED
            elif mode == 1 and close >= reward / 2:
                floor = 4
            elif mode in (2, 3) and s.core[j, mode - 2] * side < 0:
                scheduled = engine.TREND
            continue
        return (j, entry + side * result, entry, reason, tie, int(missed))
    return (len(s.t) - 1, int(s.q[-1, 3]) - side * slip, entry, engine.UNRESOLVED, 0, int(missed))


def scalar_orders(s, masks, rule):
    """Scan one candidate at a time without bit packing or a cached order stream."""
    orders = []
    last = {}
    used = set()
    for p, i in enumerate(s.idx):
        enabled = [bit for bit in (1, 2) if all(masks[k, p] & bit for k in rule[:-1])]
        if len(enabled) != 1:
            continue
        day = s.days[p]
        if (day, s.slot[p]) in used:
            continue
        entry = s.t[i + 1]
        if day in last and (rule[-1] == 1440 or entry - last[day] < rule[-1]):
            continue
        orders.append((p + 1) * (1 if enabled[0] == 1 else -1))
        used.add((day, s.slot[p]))
        last[day] = entry
    return orders


def scalar_metrics(s, orders, policy):
    """Account in integer NQ ticks including the one-tick round trip fee."""
    pnl = []
    week = [0] * s.nweek
    blocks = [0] * 4
    sums = [0] * 4
    previous = -1
    invalid = 0
    for code in orders:
        p = abs(code) - 1
        side = 1 if code > 0 else -1
        i = s.idx[p]
        j, end, start, why, _, _ = scalar_fill(s, i, side, policy, s.cut[p])
        invalid += int(why == engine.UNRESOLVED or previous > i)
        previous = j
        pnl.append(side * (end - start) - 1)
        if s.wk[p] >= 0:
            week[s.wk[p]] += 1
        block = 4 * (s.days[p] - s.first) // (s.last - s.first + 1)
        blocks[block] += 1
        sums[block] += pnl[-1]
    equity = np.cumsum([0, *pnl])
    return [
        sum(x > 0 for x in pnl), sum(x for x in pnl if x > 0), -sum(x for x in pnl if x < 0),
        max(np.maximum.accumulate(equity) - equity), sum(n >= 3 for n in week), min(week),
        sum(x * x for x in pnl), invalid, *sums, min(blocks), len(pnl)
    ]


class CausalChallenge(unittest.TestCase):
    def test_all_masks_prefix_invariance_and_news_boundary(self):
        s = tape()
        b = features.Bank(s)
        # Truncate in the middle of an unfinished 20-minute bucket.
        n = 1440 + 597
        part = data.Sample("short", s.path, s.first, s.last, s.t[:n], s.q[:n],
                           s.volume[:n], s.day[:n], s.minute[:n])
        shorter = features.Bank(part)
        self.assertEqual(b.names, shorter.names)
        np.testing.assert_array_equal(s.idx[:len(part.idx)], part.idx)
        np.testing.assert_array_equal(b.masks[:, :len(part.idx)], shorter.masks)
        for key, (directions, levels) in part.tf.items():
            np.testing.assert_array_equal(s.tf[key][0][:n], directions)
            np.testing.assert_allclose(s.tf[key][1][:n], levels, equal_nan=True)
        # June 11 CPI, 08:30 ET. The 20-minute exclusion ends at 08:50.
        for minute, after, outside in [(510, True, False), (529, True, False),
                                       (530, True, True), (690, False, True)]:
            p = np.flatnonzero(s.idx == 1440 + minute)[0]
            self.assertEqual(b.masks[b.lookup["After release"], p], 3 * after)
            self.assertEqual(b.masks[b.lookup["Outside news"], p], 3 * outside)
            self.assertEqual(b.masks[b.lookup["Scheduled day"], p], 3)
        self.assertFalse(np.any(b.masks[b.groupnames["event"]] == 3))

    def test_known_ha_and_regular_lines_only_after_bucket_roll(self):
        # Hand calculations with one-period ATR and a unit multiplier. The large
        # gaps make HA's recursive open differ from both the real high and low.
        buckets = [[100,120,90,110], [155,165,145,160], [60,70,55,60], [80,90,75,85]]
        q = np.repeat(np.array(buckets, np.int32), 3, axis=0)
        for ha, expected in [(False,[135,100,167.5]), (True,[135,75,194.0625])]:
            trend, level = engine.context(np.arange(len(q),dtype=np.int64),q,3,1,1.,ha)
            np.testing.assert_array_equal(trend, np.repeat([0,-1,1,-1],3))
            np.testing.assert_allclose(level, np.repeat([np.nan,*expected],3), equal_nan=True)

    def test_frozen_session_levels(self):
        # Friday cash, Sunday evening, Monday's 08:29, 08:30, 09:29, cash and IB.
        d = np.array([1, 3, 4, 4, 4, 4, 4, 4], np.int32)
        m = np.array([959, 1080, 509, 510, 569, 570, 599, 600], np.int32)
        prices = np.array([100, 200, 190, 300, 350, 400, 450, 800], float)
        q = np.column_stack([prices, prices + 1, prices - 1, prices])
        ranges = features.frozen_ranges(q, np.ones(len(d)), d, m)
        for first, end, index, expected in [
            (0, 4, 3, [200, 201, 189, 190]), (7, 9, 5, [300, 350]),
            (9, 13, 7, [400, 451, 399, 450]),
        ]:
            self.assertTrue(np.isnan(ranges[first:end, index-1]).all())
            np.testing.assert_array_equal(ranges[first:end, index], expected)
            np.testing.assert_array_equal(ranges[first:end, -1], expected)
        np.testing.assert_array_equal(ranges[4:7, -1], [101, 99, 100])
        self.assertAlmostEqual(ranges[13, -1], prices[1:].mean())

    def test_full_and_partial_bit_words(self):
        rng = np.random.default_rng(127)
        # Exercise bit 63, all-zero words, ambiguous masks, and padded tail bits.
        for length in [63, 64, 65, 129, 255]:
            pos = np.arange(length, dtype=np.int32)
            day = pos // 9
            slot = (1 + (pos % 9) // 3).astype(np.int8)
            # Three candidate times per slot, all with a consecutive next minute.
            ix = day*1440 + np.take(np.array([120, 510, 810], np.int32), slot-1) + (pos % 3)*46
            t = np.arange(ix[-1]+2, dtype=np.int64)
            s = SimpleNamespace(t=t, idx=ix, days=day, slot=slot)
            masks = rng.integers(0, 4, (7, length), np.uint8)
            masks[0] = 3
            masks[1] = 0
            masks[1, min(length - 1, 63)] = 2
            masks[1, -1] = 1
            cfg = np.array([[1, 0, 0, 240], [2, 3, 0, 240], [4, 0, 5, 1440],
                            [0, 0, 0, 240], [6, 0, 0, 240]], np.int32)
            bits = search.pack(SimpleNamespace(names=range(len(masks)), masks=masks))
            orders, counts = search.select(t, s.idx, s.days, s.slot, bits, cfg, length)
            for k, rule in enumerate(cfg):
                expected = scalar_orders(s, masks, rule)
                np.testing.assert_array_equal(orders[k, :counts[k]], expected)
                np.testing.assert_array_equal(engine.choose(t, s.idx, s.days, s.slot, masks,
                                                            rule[:-1], rule[-1]), expected)

    def test_cooldown_cannot_anticipate_missing_minutes(self):
        # At the second bar close a fill would be one minute too early. A future
        # missing minute must not retroactively make the signal eligible.
        masks = np.array([[3, 3], [1, 2]], np.uint8)
        bits = search.pack(SimpleNamespace(masks=masks, names=range(2)))
        for final_time in (240, 241):
            times = np.array([0, 1, 239, final_time], np.int64)
            args = (times, np.array([0, 2], np.int32), np.array([4, 4], np.int32),
                    np.array([1, 2], np.int8))
            rule = np.array([[1, 0, 240]], np.int32)
            result, count = search.select(*args, bits, rule, 2)
            self.assertEqual(list(result[0, :count[0]]), [1])
            self.assertEqual(list(engine.choose(*args, masks, rule[0,:-1], 240)), [1])

    def test_weekly_cap_resets_monday_and_keeps_order(self):
        monday = data.day_number("2025-01-06")
        days = monday + np.array([-3, -3, 0, 0, 1, 2, 3, 4, 7, 8], np.int32)
        stream = np.array([[1, -2, 3, 4, -5, 6, 7, -8, 9, -10]], np.int32)
        for size in (5, 10):
            out, counts = search.weekly_variants(stream, np.array([size],np.int32), days)
            expected = [1, -2, 3, 4, -5] if size==5 else [1, -2, 3, 4, -5, 6, 9, -10]
            self.assertEqual(list(out[0,:counts[0]]), expected)
            self.assertFalse(out[0, counts[0]:].any())

    def test_mirrored_protected_stop_at_gap_and_target_priority(self):
        s = tape(5)
        s.t[2:] += 3
        for side in (1, -1):
            for op, reason in [(-12, engine.PROTECT), (81, engine.TARGET), (80, engine.PROTECT)]:
                entry = 500 + side * 2
                # At the first close the position qualifies for protection.
                for j, bar in enumerate([(-2, 65, -18, 40), (op, 95, -50, 0)], start=1):
                    o, a, b, c = [entry + side * x for x in bar]
                    s.q[j] = [o, max(a,b), min(a,b), c]
                policy = [20, 40, 120, 1]
                result = engine.fill(s.q, s.t, s.core, 0, side, 80, 160, 120, 1, 2, 1, s.t[4])
                self.assertEqual(result, scalar_fill(s, 0, side, policy, s.t[4]))
                self.assertEqual(result[3], reason)
                self.assertEqual(result[-1], 1)
                self.assertEqual(result[4], int(op == 80))

    def test_screen_rejects_overlaps_and_unresolved(self):
        n = 160
        ix = 2 * np.arange(n,dtype=np.int32)
        days = 4 + 7*(ix//8) + np.arange(n,dtype=np.int32)%4
        orders = np.arange(1,n+1,dtype=np.int32)[None,:]
        end = np.tile(np.repeat(ix+1,2)[:,None], (1,len(search.EXITS)))
        end[0,0] = -1       # First entry unresolved in this exit policy.
        end[0,1] = ix[1]+1  # Still open at the next signal in this policy.
        end[0,2] = ix[1]    # Exited by the close that triggers the next entry.
        metrics = search.evaluate(orders,np.array([n],np.int32),ix,days,ix//8,40,
                                  4,4+364,np.full_like(end,51),end)
        np.testing.assert_array_equal(metrics[0,:3,7], [1,1,0])
        a = SimpleNamespace(first=4,last=4+364,nweek=40)
        _, gates = search.scores(metrics,a)
        np.testing.assert_array_equal(gates["strict"][0,:3], [False,False,True])

    def test_discovery_scalar_execution_and_aggregates(self):
        if not (data.BASE / data.WINDOWS["discovery"][0]).exists():
            self.skipTest("Discovery file unavailable")
        s = data.sample("discovery")
        # Preset sparse sample across the calendar. No outcomes inform sampling.
        self.assertFalse(np.any(np.isin(s.days, data.CLOSED_DATES)))
        self.assertTrue(np.all(s.t[s.idx+1] < s.cut))
        self.assertTrue(np.all(s.day[s.idx + 1] == s.days))
        self.assertTrue(np.all((s.wk < 0) | (s.wk < s.nweek)))
        # Omit every third week deliberately to exercise zero-trade weeks.
        selected = np.flatnonzero((s.mins == 510) & (s.wk%3 != 0))[::3]
        self.assertGreaterEqual(len(selected), 40)
        tiny = SimpleNamespace(**vars(s))
        for field in ("idx", "days", "slot", "cut", "wk"):
            setattr(tiny, field, getattr(s, field)[selected])
        n = len(selected)
        policies = search.EXITS
        net, exits = search.exit_table(s.q, s.t, s.core, tiny.idx, tiny.cut, policies, 2, 1)
        for p, bar in enumerate(tiny.idx):
            for side in (1, -1):
                row = 2*p + int(side == -1)
                for k, policy in enumerate(policies):
                    j, end, start, why, _, _ = scalar_fill(s, bar, side, policy, tiny.cut[p])
                    self.assertEqual(exits[row, k], -1 if why == engine.UNRESOLVED else j)
                    self.assertEqual(net[row, k], (end - start) * side - 1)
        alternating = np.arange(1, n+1, dtype=np.int32)
        alternating[1::2] *= -1
        codes = np.stack([alternating, -alternating])
        records = search.evaluate(codes, np.array([n,n], np.int32), tiny.idx, tiny.days,
                                  tiny.wk, s.nweek, s.first, s.last, net, exits)
        expected = np.array([[scalar_metrics(tiny, row, policy) for policy in policies]
                             for row in codes], np.float32)
        np.testing.assert_array_equal(records, expected)
        np.testing.assert_array_equal(records[:, :, 5], 0)  # Empty weeks count.


if __name__ == "__main__":
    unittest.main()
