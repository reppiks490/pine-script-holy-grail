"""Synchronized one-position USD-M rotation. Use the two existing archive manifests.

The 'screen' and 'challenge' stages read disjoint scored periods. Both stages
start with one month of past data for the first cross-sectional comparison.
"""
import argparse
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from itertools import groupby, product
import json
from pathlib import Path

import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
MANIFESTS = [HERE.parent / f'binance_um_crypto_{suffix}archive_manifest_20261222.json'
             for suffix in ('', 'expansion_')]
SYMBOLS = tuple(s + 'USDT' for s in (
    'BTC', 'ETH', 'ADA', 'AVAX', 'BCH', 'BNB', 'DOGE', 'DOT', 'LINK', 'LTC', 'SOL', 'TRX', 'XRP'))
# First date is warmup, next four partition the scored range into three folds.
PERIODS = {
    'screen': ('2023-12-01', '2024-01-01', '2024-08-01', '2025-03-01', '2025-10-01'),
    'challenge': ('2025-09-01', '2025-10-01', '2026-04-01', '2026-10-01', '2026-12-22'),
}
FILES = {phase: HERE / f'2026-12-22_{phase}.json' for phase in PERIODS}
FAMILIES = ('trend', 'fade', 'index_leader', 'index_laggard', 'eth_leader', 'eth_laggard')
LOOKBACKS = (60, 240, 720, 1440, 2880)
WINDOWS = ('all', '00', '08', '16')
FILTERS = ('plain', 'bench_agree', 'recent')
LEVELS = (.8, 1.4, 2., 3.)
BRACKETS = ((75, 75), (150, 100), (250, 150), (400, 200))  # bps
NOTIONAL, CAPITAL = 10_000, 100_000
BPS, MINUTE = 10000, 60000
SLOT, AFTER, CAP = 480, 5, 225
ET = 'America/New_York'


@dataclass(frozen=True)
class Costs:
    fee: float = 5
    slip: float = 2
    delay: int = 0
    funding: float = 0  # Extra adverse round-trip stress in bps.


CASES = {'base': Costs(), 'four_bps': Costs(slip=4),
         'late_stress': Costs(fee=6, slip=4, delay=1, funding=2)}


def digest(data):
    return sha256(data).hexdigest()


def manifest_keys():
    keys = {}
    for path in MANIFESTS:
        for row in json.loads(path.read_bytes())['archives']:
            key = row['symbol'], row['period']
            if key in keys or row['actual_sha256'] != row['official_sha256']:
                raise ValueError(key)
            keys[key] = row
    return keys


def archive_data(row, cache):
    path = Path(row['local_archive'])
    if cache:
        path = cache / path.relative_to('/tmp')
    raw = path.read_bytes()
    if digest(raw) != row['official_sha256']:
        raise ValueError(path.name)
    df = pd.read_csv(BytesIO(raw), compression='zip',
                     usecols=['open_time', 'open', 'high', 'low', 'close'])
    o, h, l, c = df[['open', 'high', 'low', 'close']].to_numpy().T
    if ((np.minimum(o, c) < l).any() or (np.maximum(o, c) > h).any() or
            (l <= 0).any() or not np.isfinite(df.to_numpy()).all()):
        raise ValueError(f'Invalid OHLC in {path.name}')
    return df.open_time.to_numpy(), o, c


class Calendar:
    def __init__(self, phase):
        self.dates = pd.DatetimeIndex(PERIODS[phase], tz='UTC')
        warm, start, _, _, end = self.dates
        self.days = (end - start).days
        self.skip = int((start - warm).total_seconds() / 60)
        self.size = self.days * 1440 + self.skip
        self.slots = np.arange(self.skip + AFTER, self.size, SLOT)
        self.folds = [(d - start).days for d in self.dates[1:]]
        # Use complete ET calendar weeks for the research frequency gate.
        # Include all intersecting partial weeks with their actual counts.
        dates = pd.date_range((start.tz_convert(ET) - pd.Timedelta(days=8)).normalize(),
                              (end.tz_convert(ET) + pd.Timedelta(days=8)).normalize(),
                              freq='W-MON')
        overlaps = (dates[:-1] < end) & (dates[1:] > start)
        self.weeks = dates[:-1][overlaps]
        self.full = ((dates[:-1] >= start) & (dates[1:] <= end))[overlaps]
        self.week_opens = ((self.weeks - warm).total_seconds() / 60).to_numpy().astype(int)
        # None of the three trading windows spans an ET midnight.
        self.week = np.searchsorted(self.week_opens, self.slots, side='right') - 1
        if np.any(self.week != np.searchsorted(self.week_opens, self.slots + CAP,
                                              side='right') - 1):
            raise ValueError('Check ET date alignment')

    def counts(self, selected):
        return np.bincount(self.week[selected], minlength=len(self.weeks))

    def frequency(self, selected):
        counts = self.counts(selected)
        full = counts[self.full]
        return dict(annualized=len(selected) * 365 / self.days,
                    full_weeks=len(full), under_three=int((full < 3).sum()),
                    zero=int((full == 0).sum()), minimum=int(full.min()),
                    counts_including_partials=counts.tolist())


class Tape:
    def __init__(self, phase, cache):
        self.cal = cal = Calendar(phase)
        warm, start, _, _, end = cal.dates
        rows = manifest_keys()
        shape = (len(SYMBOLS), cal.size)
        self.o, self.c = np.empty(shape), np.empty(shape)
        stamps = int(warm.timestamp()) * 1000 + np.arange(cal.size) * MINUTE
        checksums = []
        for a, sym in enumerate(SYMBOLS):
            index = 0
            for symbol, period in sorted(rows):
                if symbol != sym or not warm <= pd.Timestamp(period, tz='UTC') < end:
                    continue
                row = rows[symbol, period]
                ts, opens, closes = archive_data(row, cache)
                next_index = index + len(ts)
                if not np.array_equal(stamps[index:next_index], ts):
                    raise ValueError(f'Gap or wrong dates in {symbol} {period}')
                self.o[a, index:next_index] = opens
                self.c[a, index:next_index] = closes
                index = next_index
                checksums.append([sym, period, row['official_sha256']])
            if index != cal.size:
                raise ValueError(f'Incomplete {sym}')
            print(sym, index - cal.skip, flush=True)
        self.metadata = {
            'symbols': SYMBOLS, 'warm_from': str(warm.date()),
            'utc_folds_exclusive_end': PERIODS[phase][1:],
            'scored_days': cal.days, 'scored_minutes_per_symbol': cal.size - cal.skip,
            'passed_archive_hashes': len(checksums),
            'ordered_symbol_period_hashes_sha256': digest(json.dumps(checksums).encode()),
            'manifest_sha256': {p.name: digest(p.read_bytes()) for p in MANIFESTS},
            'week_mondays_et': cal.weeks.strftime('%Y-%m-%d').tolist(),
            'partial_weeks_et': cal.weeks[~cal.full].strftime('%Y-%m-%d').tolist(),
        }


def rel_strength(closes, slots, k):
    """Use pre-move volatility. References never compete with the 11 alts."""
    last = slots - 1
    past = last - k
    if past.min() < 1440:
        raise ValueError('insufficient warmup')
    r = BPS * (closes[:, last] / closes[:, past] - 1)
    # Hourly returns over the 24 hours *preceding* the measurement period.
    history = closes[:, past[:, None] - 60 * np.arange(25)]
    hourly = BPS * (history[:, :, :-1] / history[:, :, 1:] - 1)
    excess = hourly[2:] - hourly[:2].mean(axis=0)
    scale = np.maximum(20, np.sqrt(np.mean(excess ** 2, axis=2)))
    index = r[:2].mean(axis=0)
    z = (r[2:] - index) / (scale * np.sqrt(k / 60))
    recent = closes[2:, last] / closes[2:, last - 15] - 1
    return z, r[0], r[1], recent


def rotation(features, family):
    z, btc, eth, recent = features
    if family in ('trend', 'fade'):
        rank = np.abs(z)
    else:
        bench = np.sign(btc + eth if family.startswith('index') else eth - btc)
        # Largest residual with the specified sign, not necessarily positive.
        rank = z * bench * (1 if family.endswith('leader') else -1)
    idx = np.arange(z.shape[1])
    pick = rank.argmax(axis=0)  # stable tie break by fixed alphabetic order
    if family in ('trend', 'fade'):
        direction = np.sign(z[pick, idx]) * (1 if family == 'trend' else -1)
    else:
        direction = bench
    conditions = {'plain': np.ones(len(idx), dtype=bool), 'bench_agree': btc * eth > 0,
                  'recent': recent[pick, idx] * direction > 0}
    return pick + 2, direction.astype(int), rank[pick, idx], conditions


def entries(chosen, gate, threshold, condition):
    coin, s, strength, allowed = chosen
    eligible = allowed[condition] & (strength >= threshold) & (s != 0)
    if gate != 'all':
        eligible &= np.arange(len(s)) % 3 == int(gate) // 8
    slot = np.flatnonzero(eligible)
    return slot, coin[slot], s[slot]


def execution(tape, entered, cost, brackets):
    """Market next-open exits only. Stop and target are close thresholds."""
    slots, coins, s = entered
    start = tape.cal.slots[slots] + cost.delay
    fill = tape.o[coins, start] * (1 + s * cost.slip / BPS)
    horizon = CAP - cost.delay
    prices = tape.c[coins[:, None], start[:, None] + np.arange(horizon)]
    moves = (prices / fill[:, None] - 1) * s[:, None] * BPS
    for goal, risk in brackets:
        threshold = (moves >= goal) | (moves <= -risk)
        hit = threshold.any(axis=1)
        j = threshold.argmax(axis=1)
        offset = np.where(hit, j + 1, horizon)
        close = start + offset
        why = np.where(hit, np.sign(moves[np.arange(len(slots)), j]), 0)
        out = tape.o[coins, close] * (1 - s * cost.slip / BPS)
        gross = s * (out / fill - 1) * NOTIONAL
        fees = cost.fee / BPS * NOTIONAL * (1 + out / fill)
        net = gross - fees - cost.funding * NOTIONAL / BPS
        yield (goal, risk), (close, why, net, fill, fees, gross)


def fingerprint(*cols):
    return digest(np.column_stack(cols).astype('<i8').tobytes())


def profit_factor(pnl):
    negative = -pnl[pnl < 0].sum()
    return float(pnl[pnl > 0].sum() / negative) if negative else None


def score(cal, slot, pnl):
    """Require enough entries in all three folds. Reward stability and frequency."""
    n = len(slot)
    daily = np.bincount(slot // 3, weights=pnl, minlength=cal.days)
    folds = [daily[a:b] for a, b in zip(cal.folds, cal.folds[1:])]
    counts = np.diff(np.searchsorted(slot, np.array(cal.folds) * 3))
    if counts.min() < 50:
        return None
    ratios = [np.sqrt(365) * x.mean() / max(.01, x.std()) for x in folds]
    annual = n * 365 / cal.days
    return float(min(ratios) + .5 * np.mean(ratios)
                 - (cal.counts(slot)[cal.full] < 3).mean()
                 - max(160 - annual, annual - 200, 0) / 150)


def screen(tape):
    cal = tape.cal
    best, paths, ledgers = {}, set(), set()
    stats = {}
    for k in LOOKBACKS:
        feat = rel_strength(tape.c, cal.slots, k)
        for family in FAMILIES:
            chosen = rotation(feat, family)
            stats.setdefault(family, dict(portfolios=0, eligible=0, positive=0,
                                          floor=0, annual_and_floor=0, pf_at_least_2_1=0,
                                          accuracy_at_least_85=0, joint=0))
            count = stats[family]
            # No overlap: each position lasts at most 225 minutes, and all
            # eligible slots are at least 480 minutes apart. Replay all slots.
            universe = (np.arange(len(cal.slots)), chosen[0], chosen[1])
            results = dict(execution(tape, universe, CASES['base'], BRACKETS))
            for gate, level, condition in product(WINDOWS, LEVELS, FILTERS):
                selected = entries(chosen, gate, level, condition)
                slots = selected[0]
                paths.add(fingerprint(*selected))
                annual = len(slots) * 365 / cal.days
                floor = bool((cal.counts(slots)[cal.full] >= 3).all())
                for bracket, (close, _, gains, *_) in results.items():
                    pnl = gains[slots]
                    ledgers.add(fingerprint(*selected, close[slots]))
                    count['portfolios'] += 1
                    rank = score(cal, slots, pnl)
                    if rank is None:
                        continue
                    count['eligible'] += 1
                    count['positive'] += int(pnl.sum() > 0)
                    count['floor'] += int(floor)
                    rate = float((pnl > 0).mean())
                    band = 160 <= annual <= 200
                    pf_ok = (profit_factor(pnl) or 0) >= 2.1
                    count['annual_and_floor'] += int(floor and band)
                    count['pf_at_least_2_1'] += int(pf_ok)
                    count['accuracy_at_least_85'] += int(rate >= .85)
                    count['joint'] += int(floor and band and pf_ok and rate >= .92)
                    if family not in best or rank > best[family]['score']:
                        rule = dict(family=family, k=k, gate=gate, level=level,
                                    condition=condition, bracket=bracket)
                        best[family] = dict(rule=rule, score=rank)
        print(k, 'minutes screened', flush=True)
    if set(best) != set(FAMILIES):
        raise ValueError('No eligible rule in a family')
    return dict(counts=stats, distinct_signed_entries=len(paths), distinct_ledgers=len(ledgers),
                finalists=list(best.values()), primary=max(best.values(), key=lambda x: x['score'])['rule'])


def wilson(w, n):
    if not n:
        return None
    p, z = w / n, 1.959963984540054
    h = z * np.sqrt(p * (1 - p) / n + z*z / (4*n*n))
    return [float(100 * (p + z*z / (2*n) + sign * h) / (1 + z*z/n)) for sign in (-1, 1)]


def summary(pnl):
    n, w, loss = len(pnl), int((pnl > 0).sum()), int((pnl < 0).sum())
    up = pnl[pnl > 0].mean() if w else None
    down = pnl[pnl < 0].mean() if loss else None
    return dict(trades=n, wins=w, losses=loss, scratch=n-w-loss, pf=profit_factor(pnl),
                win_pct=w * 100 / n if n else None, wilson95_pct=wilson(w, n),
                net_usdt=pnl.sum(), avg_win=up, avg_loss=down,
                payoff=up / -down if w and loss else None,
                expectancy_bps=pnl.mean() * BPS / NOTIONAL if n else None)


def dd(pnl_marks):
    equity = CAPITAL + np.r_[0, pnl_marks]
    peaks = np.maximum.accumulate(equity)
    return dict(usdt=(peaks-equity).max(), pct=(100*(peaks-equity)/peaks).max())


def risk(pnl, daily, marks):
    balance = CAPITAL + np.r_[0, daily.cumsum()[:-1]]
    r = daily / balance
    sd, downside = r.std(), np.sqrt(np.mean(np.minimum(r, 0)**2))
    daily_dd = dd(daily.cumsum())
    growth = (1 + daily.sum()/CAPITAL) ** (365/len(daily)) - 1
    return dict(realized_dd=dd(pnl.cumsum()), daily_dd=daily_dd,
                minute_close_and_fill_dd=dd(marks),
                sharpe_365=r.mean() * np.sqrt(365)/sd if sd else None,
                sortino_365=r.mean() * np.sqrt(365)/downside if downside else None,
                calmar_365=100 * growth/daily_dd['pct'] if daily_dd['pct'] else None,
                max_loss_streak=max((sum(1 for _ in g)
                                     for loss, g in groupby(pnl < 0) if loss), default=0),
                worst_trade=pnl.min() if len(pnl) else None, worst_day=daily.min(),
                worst_5pct_mean=np.sort(pnl)[:int(np.ceil(len(pnl)*.05))].mean()
                if len(pnl) else None)


def checked_marks(tape, entered, output, bracket, cost):
    """Replay selected orders individually, independently of the cached screen."""
    slots, coins, sides = entered
    close, why, gains, fills, _, _ = output
    if len(slots) > 1 and np.any(np.diff(tape.cal.slots[slots]) <= 240):
        raise AssertionError('portfolio cooldown violation')
    goal, stop = bracket
    balance = 0.
    paths = []
    for row, (slot, asset, side) in enumerate(zip(slots, coins, sides)):
        scheduled = tape.cal.slots[slot]
        t = scheduled + cost.delay
        cap = scheduled + CAP
        entry = tape.o[asset, t] * (1 + side * cost.slip / BPS)
        # Confirm all inputs through this close before submitting at next open.
        reason = 0
        for j in range(t, cap):
            bps = (tape.c[asset, j] / entry - 1) * side * BPS
            if bps >= goal or bps <= -stop:
                reason = 1 if bps >= goal else -1
                break
        exit_min = j + 1
        price = tape.o[asset, exit_min] * (1 - side * cost.slip / BPS)
        units = NOTIONAL / entry
        pnl = (price - entry) * side * units - (entry+price) * units * cost.fee / BPS
        pnl -= NOTIONAL * cost.funding / BPS
        if (exit_min != close[row] or reason != why[row] or entry != fills[row] or
                abs(pnl - gains[row]) > 1e-7 or t // 240 != exit_min // 240):
            raise AssertionError('check order timing, costs or standard funding boundaries')
        paths.append(balance + side * (tape.c[asset, t:exit_min] - entry) * units
                     - NOTIONAL * cost.fee / BPS)
        balance += gains[row]
        paths.append([balance])
    return np.concatenate(paths) if paths else []


def evaluate(tape, rule, selected, cost, detail):
    cal = tape.cal
    slots, coins, sides = selected
    bracket = rule['bracket']
    _, out = next(execution(tape, selected, cost, [bracket]))
    close, why, pnl, _, fees, gross = out
    marks = checked_marks(tape, selected, out, bracket, cost)
    daily = np.bincount(slots // 3, weights=pnl, minlength=cal.days)
    cases = [summary(pnl[(slots >= a*3) & (slots < b*3)])
             for a, b in zip(cal.folds, cal.folds[1:])]
    record = dict(**summary(pnl), folds=cases, risk=risk(pnl, daily, marks),
                  gross_after_slippage_usdt=gross.sum(), fees_usdt=fees.sum(),
                  funding_proxy_usdt=len(slots)*cost.funding*NOTIONAL/BPS,
                  minimum_gap_minutes=int(np.diff(cal.slots[slots]).min())
                  if len(slots) > 1 else None,
                  long_trades=int((sides > 0).sum()), target_trigger=int((why > 0).sum()),
                  stop_trigger=int((why < 0).sum()), capped=int((why == 0).sum()),
                  ledger_sha256=fingerprint(*selected, close, np.rint(pnl * 1e6)))
    if detail:
        record['weekly'] = cal.frequency(slots)
        record['by_asset'] = {}
        for a in range(2, len(SYMBOLS)):
            keep = coins == a
            p = pnl[keep]
            m = summary(p)
            m['weeks'] = cal.frequency(slots[keep])
            m['realized_dd'] = dd(p.cumsum())
            m['fold_wins_trades'] = []
            for left, right in zip(cal.folds, cal.folds[1:]):
                piece = pnl[keep & (slots >= left*3) & (slots < right*3)]
                m['fold_wins_trades'].append([int((piece > 0).sum()), len(piece)])
            record['by_asset'][SYMBOLS[a]] = m
        # Static diagnostics. Deleting trades does not rerank other assets.
        record['net_without_top_contributor_usdt'] = pnl.sum() - max(
            x['net_usdt'] for x in record['by_asset'].values())
        record['net_without_best_week_usdt'] = pnl.sum() - np.bincount(
            cal.week[slots], weights=pnl, minlength=len(cal.weeks)).max()
    return record


def replay(tape, lock):
    rows = []
    for candidate in lock['finalists']:
        rule = candidate['rule']
        feat = rel_strength(tape.c, tape.cal.slots, rule['k'])
        selected = entries(rotation(feat, rule['family']), rule['gate'], rule['level'],
                           rule['condition'])
        cases = {key: evaluate(tape, rule, selected, cost, key == 'base')
                 for key, cost in CASES.items()}
        # Counterfactual benchmark portfolios at the very same signal times.
        slots, coins, direction = selected
        for a in (0, 1):
            control = slots, np.full_like(coins, a), direction
            cases[SYMBOLS[a]] = evaluate(tape, rule, control, CASES['base'], False)
        rows.append({'rule': rule, 'cases': cases})
    return rows


def write(path, obj):
    content = json.dumps(obj, indent=2, allow_nan=False) + '\n'
    if path.exists():
        if path.read_text() != content:
            raise ValueError(f'Refusing to replace different results in {path.name}')
    else:
        path.write_text(content)
    print(path.name, digest(content.encode()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=PERIODS)
    parser.add_argument('--cache', type=Path, help='Alternate parent for both /tmp cache folders')
    args = parser.parse_args()
    version = digest(Path(__file__).read_bytes())
    if args.phase == 'screen':
        tape = Tape('screen', args.cache)
        locked = screen(tape)
        write(FILES['screen'], dict(runner_sha256=version, sample=tape.metadata,
                                    frozen=locked, replays=replay(tape, locked)))
    else:
        raw = FILES['screen'].read_bytes()
        previous = json.loads(raw)
        if previous['runner_sha256'] != version:
            raise ValueError('The runner differs from the frozen screen')
        locked = previous['frozen']
        tape = Tape('challenge', args.cache)
        write(FILES['challenge'], dict(runner_sha256=version, screen_sha256=digest(raw),
                                       sample=tape.metadata, primary=locked['primary'],
                                       replays=replay(tape, locked)))


if __name__ == '__main__':
    main()
