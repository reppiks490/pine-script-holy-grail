"""Small adversarial fixtures. All market prices in the matching kernel are ticks."""

from unittest import TestCase, main

import engine as e
import numpy as np


class FillTests(TestCase):
    def replay(
        self, bars, side=1, target=52, stop=80, hold=30, mode=0, slip=2, pen=1, minutes=None
    ):
        q = np.asarray([[400, 400, 400, 400]] + bars, dtype=np.int32)
        t = np.arange(len(q), dtype=np.int64) if minutes is None else np.array(minutes, np.int64)
        trend = np.ones((len(q), 2), np.int8)
        return e.fill(q, t, trend, 0, side, target, stop, hold, mode, slip, pen, 770)

    def test_signal_is_not_a_fill_and_target_needs_penetration(self):
        x = self.replay([[415, 469, 399, 455], [455, 470, 441, 451]])
        self.assertEqual(x[:4], (2, 469, 417, e.TARGET))

    def test_mirror_short_and_collision(self):
        x = self.replay([[400, 480, 340, 390]], side=-1)
        self.assertEqual(x[:5], (1, 480, 398, e.STOP, 1))
        y = self.replay([[400, 460, 320, 390]])
        self.assertEqual(y[:5], (1, 320, 402, e.STOP, 1))

    def test_gap_through_stop_is_charged_at_worse_open(self):
        x = self.replay([[400, 440, 389, 425], [295, 460, 290, 439]])
        self.assertEqual(x[:4], (2, 293, 402, e.STOP))

    def test_exit_on_next_open_cannot_read_its_later_extremes(self):
        x = self.replay([[400, 447, 380, 410], [408, 600, 250, 300]], hold=1)
        self.assertEqual(x[:4], (2, 406, 402, e.TIMED))

    def test_hole_does_not_eliminate_delayed_entry(self):
        x = self.replay([[445, 506, 420, 473]], minutes=[0, 3])
        self.assertEqual(x[:4], (1, 499, 447, e.TARGET))
        self.assertTrue(x[5])

    def test_unfinished_position_remains_visible(self):
        x = self.replay([[400, 415, 375, 395]])
        self.assertEqual(x[3], e.UNRESOLVED)

    def test_protection_activates_on_next_bar(self):
        x = self.replay([[400, 440, 355, 432], [433, 441, 395, 415]], mode=1)
        self.assertEqual(x[:4], (2, 404, 402, e.PROTECT))

    def test_trend_reversal_at_close_waits_until_next_open(self):
        x = self.replay([[400, 415, 370, 391], [392, 470, 341, 460]], side=-1, mode=2)
        self.assertEqual(x[:4], (2, 394, 398, e.TREND))

    def test_three_hour_later_signal_does_not_sneak_through(self):
        # Each mask is two bits, 1 long, 2 short, 3 neutral.
        t = np.array([0, 1, 180, 181, 239, 240, 252, 253, 1440, 1441], np.int64)
        idx = np.array([0, 2, 4, 6, 8], np.int32)
        d = np.array([1, 1, 1, 1, 2], np.int32)
        slot = np.array([1, 2, 2, 2, 1], np.int8)
        masks = np.array([[1, 1, 1, 2, 1], [3, 3, 3, 3, 3]], np.uint8)
        rules = np.array([0, 1], np.int32)
        ix = e.choose(t, idx, d, slot, masks, rules, 240)
        self.assertEqual(list(ix), [1, -4, 5])

    def test_confirmed_ha_is_prefix_invariant(self):
        steps = np.arange(201, dtype=np.int64)
        q = np.tile(np.array([400.0, 420.0, 380.0, 410.0]), (201, 1))
        first = e.context(steps, q, 10, 3, 2.0, True)
        q[179:] += 300
        next_ = e.context(steps, q, 10, 3, 2.0, True)
        for a, b in zip(first, next_):
            np.testing.assert_allclose(a[:180], b[:180], equal_nan=True)
        self.assertNotEqual(first[1][180], next_[1][180])
        self.assertFalse(np.any(np.isfinite(first[1][:30])))


if __name__ == "__main__":
    main()
