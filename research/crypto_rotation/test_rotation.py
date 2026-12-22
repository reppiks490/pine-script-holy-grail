"""Small generated cases only. No Binance archives or network required."""
import json
import unittest
from types import SimpleNamespace

try:
    import numpy as np
    from . import rotation as r
except ModuleNotFoundError as exc:
    if exc.name not in ('numpy', 'pandas'):
        raise
    raise unittest.SkipTest('Needs numpy and pandas from market_sources') from exc


class RotationTests(unittest.TestCase):
    def test_calendar_includes_full_weekends(self):
        for phase, days, weeks in [('screen', 639, 91), ('challenge', 447, 63)]:
            c = r.Calendar(phase)
            self.assertEqual(c.days, days)
            self.assertEqual(int(c.full.sum()), weeks)
            self.assertTrue(np.all(c.counts(np.arange(len(c.slots)))[c.full] == 21))
            self.assertTrue(np.all(np.diff(c.slots) == 480))
            self.assertTrue(np.all(c.slots // 240 == (c.slots + r.CAP) // 240))

    def test_features_invariant_to_changed_fill_and_later_closes(self):
        close = np.random.default_rng(1).uniform(90, 100, size=(13, 5000))
        slot = np.array([4500])
        before = r.rel_strength(close, slot, 2880)
        close[:, slot[0]:] = 1.
        for a, b in zip(before, r.rel_strength(close, slot, 2880)):
            np.testing.assert_array_equal(a, b)

    def test_quoting_units_do_not_choose_the_strongest(self):
        close = np.random.default_rng(5).uniform(50, 75, size=(13, 5000))
        slot = np.array([4500])
        before = r.rel_strength(close, slot, 60)
        close[6] *= 1e-3
        after = r.rel_strength(close, slot, 60)
        np.testing.assert_allclose(before[0], after[0])

    def test_rank_alphabetical_tie_and_hedge_sign(self):
        features = (np.array([[2.], [2.], [-3.]]), np.array([55.]), np.array([20.]),
                    np.array([[1.], [-1.], [-1.]]))
        for family, coin, side in [('trend', 4, -1), ('fade', 4, 1),
                                   ('index_leader', 2, 1), ('index_laggard', 4, 1),
                                   ('eth_leader', 4, -1), ('eth_laggard', 2, -1)]:
            choice = r.rotation(features, family)
            slots, coins, s = r.entries(choice, '00', 1.4, 'plain')
            self.assertEqual((slots[0], coins[0], s[0]), (0, coin, side))
            self.assertEqual(len(r.entries(choice, '08', 1.4, 'plain')[0]), 0)
        self.assertEqual(len(r.entries(r.rotation(features, 'fade'), '00', 2, 'recent')[0]), 0)

    def test_next_open_exit_can_lose_after_a_target_trigger(self):
        tape = SimpleNamespace(cal=SimpleNamespace(slots=np.array([5])),
                               o=np.full((1, 250), 100.), c=np.full((1, 250), 100.))
        tape.c[0, 5] = 103
        tape.o[0, 6] = 99
        selected = np.array([0]), np.array([0]), np.array([1])
        bracket, out = next(r.execution(tape, selected, r.Costs(), [(100, 100)]))
        self.assertEqual(out[0][0], 6)
        self.assertEqual(out[1][0], 1)
        self.assertLess(out[2][0], -110)
        r.checked_marks(tape, selected, out, bracket, r.Costs())

    def test_flat_price_round_trip_fees_and_delay(self):
        tape = SimpleNamespace(cal=SimpleNamespace(slots=np.array([5, 485])),
                               o=np.full((1, 750), 100.), c=np.full((1, 750), 100.))
        orders = np.array([0, 1]), np.array([0, 0]), np.array([1, -1])
        for costs, avg in [(r.Costs(), -14.), (r.CASES['late_stress'], -22.)]:
            bracket, out = next(r.execution(tape, orders, costs, [(75, 75)]))
            self.assertEqual(out[0].tolist(), [230, 710])
            self.assertAlmostEqual(out[2].mean(), avg, places=4)
            r.checked_marks(tape, orders, out, bracket, costs)


class RotationEvidence(unittest.TestCase):
    def test_challenge_keeps_the_freeze_and_closes_every_position(self):
        raw = r.FILES['screen'].read_bytes()
        screen = json.loads(raw)
        later = json.loads(r.FILES['challenge'].read_bytes())
        self.assertEqual(later['screen_sha256'], r.digest(raw))
        self.assertEqual(screen['runner_sha256'], r.digest((r.HERE / 'rotation.py').read_bytes()))
        self.assertEqual(screen['runner_sha256'], later['runner_sha256'])
        self.assertEqual(later['primary'], screen['frozen']['primary'])
        for report in (screen, later):
            self.assertEqual([row['rule'] for row in report['replays']],
                             [row['rule'] for row in screen['frozen']['finalists']])
            for row in report['replays']:
                base = row['cases']['base']
                coins = base['by_asset'].values()
                self.assertEqual(sum(c['trades'] for c in coins), base['trades'])
                self.assertAlmostEqual(sum(c['net_usdt'] for c in coins), base['net_usdt'])
                self.assertEqual(sum(base['weekly']['counts_including_partials']), base['trades'])
                for case in row['cases'].values():
                    self.assertEqual(case['trades'], base['trades'])
                    self.assertGreater(case['minimum_gap_minutes'], 240)
                    self.assertEqual(case['trades'], case['target_trigger'] +
                                     case['stop_trigger'] + case['capped'])
