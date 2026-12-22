"""No private tapes needed. Run with the repository's unittest discovery command."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

try:
    import numpy as np
    from . import pairs as p
except ModuleNotFoundError as exc:
    if exc.name not in ('numpy', 'pandas'):
        raise
    raise unittest.SkipTest('Pair fixtures need numpy and pandas from market_sources') from exc


class TestPairTape(unittest.TestCase):
    def test_windows_and_holidays(self):
        for year, dates, minutes, count in (
            (2022, ['2022-01-10', '2022-11-11'], 84330, 44),
            (2026, ['2026-01-12', '2026-08-07'], 57210, 30),
        ):
            days, lengths, weeks = p.calendar(year)
            self.assertEqual(list(days[[0, -1]].strftime('%Y-%m-%d')), dates)
            self.assertEqual(sum(lengths), minutes)
            self.assertEqual(len(set(weeks)), count)

    def test_filter_timestamp_before_prices_and_stop(self):
        header = b'time,open,high,low,close,volume,symbol\n'
        valid = b'120,50,51,49,50,3,F\n180,50,51,49,50,3,F\n'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'fixture.csv'
            path.write_bytes(header + b'60,invalid\n' + valid + b'invalid\n')
            table, digest = p.read_selected(path, [120, 180])
            self.assertEqual(digest, sha256(header + valid).hexdigest())
            self.assertEqual(table.time.tolist(), [120, 180])
            with self.assertRaises(ValueError):
                p.read_selected(path, [120, 150, 180])

    def test_lock_identifies_runner_and_finalists(self):
        lock = json.loads(p.LOCK.read_bytes())
        challenge = json.loads(p.REPORT.read_bytes())
        self.assertEqual(p.digest(p.SOURCE.read_bytes()), lock['source_sha256'])
        self.assertEqual(lock['source_sha256'], challenge['source_sha256'])
        self.assertEqual(p.digest(p.LOCK.read_bytes()), challenge['frozen_sha256'])
        self.assertEqual(challenge['primary'], lock['primary'])
        self.assertEqual(lock['primary'], max(lock['screen']['choices'],
                                               key=lambda row: row['score'])['rule'])
        for data in [lock, challenge]:
            self.assertEqual([r['rule'] for r in data['replays']],
                             [r['rule'] for r in lock['screen']['choices']])
            for row in data['replays']:
                for result in row['cases'].values():
                    self.assertEqual(sum(result['weekly_counts']), result['trades'])
                    self.assertEqual(sum(result['exits'].values()), result['trades'])
                    self.assertEqual(result['wins'] + result['losses'] + result['scratch'],
                                     result['trades'])


class Fixture(dict):
    def __init__(self):
        super().__init__()
        self.lengths = np.array([390, 210])
        self.bounds = self.lengths[:, None]
        self.minute = np.arange(390)[None, :]
        for sym in ('es', 'nq'):
            for key in 'ohlcv':
                self[sym + key] = np.full((2, 390), 100.)
        self.dates = [0, 1]
        self.weeks = np.array([0, 1])
        self.nweeks = 2


class TestPairOrders(unittest.TestCase):
    def setUp(self):
        self.t = Fixture()
        self.side = np.zeros((2, 390), dtype='i1')
        self.side[0, 100] = 1

    def replay(self, case='base'):
        return p.evaluate(self.t, self.side, dict(tp=13, risk=20), p.CASES[case])

    def test_spacing_from_entry_fill(self):
        self.side[0, [339, 340, 341]] = -1
        self.side[1, 194] = 1
        self.assertEqual(p.entries(self.side)[1].tolist(), [101, 341, 195])
        b = self.replay()
        self.assertEqual(b['min_same_day_gap_min'], 240)
        self.assertEqual(b['net_usd'], -75)  # 3 x (4 slipped ticks and $5 fees)

    def test_stop_first_and_known_open(self):
        self.t['nqh'][0, 101], self.t['nql'][0, 101] = 115, 75
        b = self.replay()
        self.assertEqual(b['exits'], {'tie_stop': 1})
        self.assertEqual(b['net_usd'], -415)
        self.assertEqual(b['best_case_ties_net_usd'], 255)
        self.t['nqh'][0, 101], self.t['nql'][0, 101] = 100, 100
        self.t['nqo'][0, 102], self.t['nqh'][0, 102], self.t['nql'][0, 102] = 115, 115, 75
        self.assertEqual(self.replay()['exits'], {'target_open': 1})

    def test_short_stop_gap_and_limit_verification(self):
        self.side[0, 100] = -1
        self.t['nql'][0, 101] = 86.50
        self.t['nqo'][0, 102] = self.t['nqh'][0, 102] = 125
        self.assertEqual(self.replay()['net_usd'], 255)
        stress = self.replay('through_one_tick')
        self.assertEqual(stress['exits'], {'stop_open': 1})
        self.assertEqual(stress['net_usd'], -525)

    def test_expiry_and_early_flatten_at_scheduled_open(self):
        self.side[1, 194] = 1
        self.t['nqo'][0, 146] = self.t['nqh'][0, 146] = 102
        self.t['nqo'][1, 205] = self.t['nqh'][1, 205] = 103
        b = self.replay()
        self.assertEqual(b['exits'], {'time': 2})
        self.assertEqual(b['net_usd'], 50)

    def test_sole_sweep_uses_prior_range_and_current_close(self):
        self.t['esc'][0] += np.arange(390) % 2
        self.t['esh'][0] += 1
        self.t['esl'][0, 230] -= .25
        self.t['esc'][0, 230] += .25
        spec = {'family': 'es_sweep', 'k': 8, 'threshold': .1,
                'gate': 'afternoon', 'filter': 'plain'}
        signals = p.Signals(self.t).frozen(spec)
        self.assertEqual(signals[0, 230], 1)
        self.t['esl'][0, 231:] = 90
        np.testing.assert_array_equal(p.Signals(self.t).frozen(spec)[:, :231],
                                      signals[:, :231])
        self.t['nql'][0, 230] -= .25
        self.assertEqual(p.Signals(self.t).frozen(spec)[0, 230], 0)
