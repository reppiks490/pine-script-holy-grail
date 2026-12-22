"""Standalone, cash-session NQ signals from synchronized regular NQ and ES minutes.

No CLI date overrides. Use 'screen' on 2022, then 'challenge' on 2026.
Data preparation and provenance: ../market_sources/README.md.
"""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
from itertools import groupby, product
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
LOCK = HERE / '2026-12-22_frozen.json'
REPORT = HERE / '2026-12-22_challenge.json'
SOURCE = Path(__file__)
ET = 'America/New_York'
WINDOWS = {
    2022: ('paired22', '2022-01-10', '2022-11-11', '2022-04-15',
           '01-17 02-21 05-30 06-20 07-04 09-05'),
    2026: ('replay26/seconds', '2026-01-12', '2026-08-07', '2026-04-03',
           '01-19 02-16 05-25 06-19 07-03'),
}
# Distances in NQ points from slipped entry. Only market/stop orders slip.
BRACKETS = [(13, 20), (13, 52), (20, 20), (20, 30), (30, 20),
            (45, 30), (60, 40), (100, 50), (150, 75)]
CASES = {'base': (2, 0, 0), 'through_one_tick': (2, 1, 0),
         'four_ticks': (4, 0, 0), 'four_ticks_through_delay': (4, 1, 1)}
HOLD, GAP, FEE, USD, TICK, CAPITAL = 45, 240, 2.50, 20, .25, 100000
LOOKBACKS = (3, 8, 15, 30)
# Time of normal next-open fill in minutes from 09:30 ET, inclusive.
GATES = {'morning': (30, 149), 'all': (30, 374), 'afternoon': (210, 374)}
FILTERS = ('plain', 'candle', 'volume', 'reversal')
FAMILIES = ('relative', 'volatility', 'regression', 'es_leads', 'nq_sweep', 'es_sweep')


def digest(raw):
    return sha256(raw).hexdigest()


def calendar(year):
    _, start, end, good_friday, short = WINDOWS[year]
    business = pd.bdate_range(start, end, tz=ET)
    dates = business[business.strftime('%Y-%m-%d') != good_friday]
    lengths = np.where(dates.strftime('%m-%d').isin(short.split()), 210, 390)
    weeks = ((dates.tz_localize(None) - pd.Timestamp(start)).days // 7).to_numpy()
    return dates, lengths, weeks


def read_selected(path, expected):
    """Hash exactly the header plus selected records, filtering Unix *time* first.

    The source build emits increasing UTC minute opens. Never decode prices
    outside the fixed selection. Stop at the final in-window minute.
    """
    wanted = set(expected)
    last = int(expected[-1])
    selected = BytesIO()
    with path.open('rb') as stream:
        selected.write(stream.readline())
        for line in stream:
            stamp = int(line.partition(b',')[0])
            if stamp in wanted:
                selected.write(line)
            if stamp >= last:
                break
    checksum = digest(selected.getvalue())
    selected.seek(0)
    frame = pd.read_csv(selected)
    if not np.array_equal(frame.time, expected):
        missing = sorted(wanted - set(frame.time))
        raise ValueError(f'{path.name}: missing {len(missing)} or disordered, '
                         f'{pd.to_datetime(missing[:4], unit="s", utc=True)}')
    o, h, l, c = frame[['open', 'high', 'low', 'close']].to_numpy().T
    if ((frame.volume <= 0).any() or not np.isfinite(frame.volume).all() or
            (np.minimum(o, c) < l).any() or (np.maximum(o, c) > h).any() or
            not all(np.all((x % TICK) == 0) for x in (o, h, l, c))):
        raise ValueError(f'check OHLCV {path.name}')
    return frame, checksum


class Tape:
    def __init__(self, root, year):
        folder, start, end, good_friday, _ = WINDOWS[year]
        self.dates, self.lengths, self.weeks = calendar(year)
        self.nweeks = int(self.weeks[-1] + 1)
        self.bounds = self.lengths[:, None]
        self.minute = np.arange(390)[None, :]
        valid = self.minute < self.bounds
        stamps = (self.dates + pd.Timedelta(hours=9, minutes=30)).as_unit('s').asi8
        expected = (stamps[:, None] + self.minute * 60)[valid]
        self.meta = dict(folder=folder, et=[start, end], scheduled_weeks=self.nweeks,
                         sessions=len(self.dates), regular_sessions=int(sum(self.lengths == 390)),
                         scheduled_no_rth=good_friday, common_minutes=len(expected),
                         half_two_from=self.dates[self.weeks == self.nweeks // 2][0].date().isoformat(),
                         shortened=list(self.dates[self.lengths < 390].strftime('%Y-%m-%d')))
        self.data = {}
        symbols = []
        for sym in ('nq', 'es'):
            df, checksum = read_selected(root / folder / f'{sym}_1m.csv', expected)
            changes = df[df.symbol != df.symbol.shift()]
            contracts = pd.to_datetime(changes.time, unit='s', utc=True).dt.tz_convert(ET)
            if not ((contracts.dt.hour == 9) & (contracts.dt.minute == 30)).all():
                raise ValueError('RTH contract change')
            self.meta[sym] = dict(selected_csv_sha256=checksum, symbols_from=dict(zip(
                contracts.dt.strftime('%Y-%m-%d'), changes.symbol)))
            symbols.append(df.symbol.str[2:].to_numpy())
            for key in ('open', 'high', 'low', 'close', 'volume'):
                a = np.full(valid.shape, np.nan)
                a[valid] = df[key]
                self.data[sym + key[0]] = a
        if year == 2022:
            mismatch = np.zeros_like(valid)
            mismatch[valid] = symbols[0] != symbols[1]
            self.meta['different_expiries'] = list(
                self.dates[mismatch.any(axis=1)].strftime('%Y-%m-%d'))

    def __getitem__(self, key):
        return self.data[key]


def lag(x, n=1):
    out = np.full_like(x, np.nan)
    out[:, n:] = x[:, :-n]
    return out


def rolling(x, n, method):
    return getattr(pd.DataFrame(x.T).rolling(n), method)().to_numpy().T


class Signals:
    """Features use completed RTH bars only. All array rows restart at 09:30."""
    def __init__(self, tape):
        self.tape = tape
        nq, es = tape['nqc'], tape['esc']
        self.dn, self.de = nq - lag(nq), es - lag(es)
        self.vn = rolling(self.dn, 30, 'var')
        self.ve = rolling(self.de, 30, 'var')
        self.cov = (rolling(self.dn * self.de, 30, 'mean')
                    - rolling(self.dn, 30, 'mean') * rolling(self.de, 30, 'mean')) * 30 / 29
        self.volume = tape['nqv'] > lag(rolling(tape['nqv'], 15, 'mean'))
        high, low = tape['nqh'], tape['nql']
        self.candle = (2 * nq - low - high) / np.maximum(high - low, TICK)
        self.reversal = np.where(nq > lag(high), 1, np.where(nq < lag(low), -1, 0))

    def features(self, family, k):
        """Return bullish and bearish strengths. Higher values are stronger."""
        t = self.tape
        nq, es = t['nqc'], t['esc']
        dn, de = nq - lag(nq, k), es - lag(es, k)
        if family == 'relative':
            # Basis points of index return difference over k minutes.
            diff = 10000 * (dn / lag(nq, k) - de / lag(es, k))
            return -diff, diff
        if family.endswith('_sweep'):
            primary, secondary, var = (('es', 'nq', self.ve) if family == 'es_sweep'
                                       else ('nq', 'es', self.vn))
            strength = []
            for extreme, field, direction in (('min', 'l', 1), ('max', 'h', -1)):
                a, b = t[primary + field], t[secondary + field]
                pa, pb = lag(rolling(a, k, extreme)), lag(rolling(b, k, extreme))
                inside = (t[primary + 'c'] - pa) * direction > 0
                unconfirmed = (b - pb) * direction >= 0
                size = (pa - a) * direction / np.sqrt(lag(var))
                strength.append(np.where(inside & unconfirmed, size, 0))
            return tuple(strength)
        vn, ve = lag(self.vn, k), lag(self.ve, k)
        zn, ze = dn / np.sqrt(k * vn), de / np.sqrt(k * ve)
        if family == 'es_leads':
            return np.where(zn <= .4 * ze, ze, 0), np.where(zn >= .4 * ze, -ze, 0)
        if family == 'volatility':
            return ze - zn, zn - ze
        if family == 'regression':
            cov = lag(self.cov, k)
            beta = cov / ve
            residual_var = vn - beta * cov
            z = (dn - beta * de) / np.sqrt(k * np.where(residual_var > 0, residual_var, np.nan))
            return -z, z
        raise ValueError(family)

    def variants(self, family, k, frozen=None):
        levels = {
            'relative': (2, 5, 10, 15), 'volatility': (.3, .6, .9, 1.2),
            'regression': (.5, 1, 1.5, 2), 'es_leads': (.5, .8, 1.2, 1.6),
            'nq_sweep': (.1, .35, .7, 1), 'es_sweep': (.1, .35, .7, 1),
        }
        with np.errstate(divide='ignore', invalid='ignore'):
            buy, sell = self.features(family, k)
        for h in levels[family]:
            if frozen and h != frozen['threshold']:
                continue
            long, short = np.isfinite(buy) & (buy >= h), np.isfinite(sell) & (sell >= h)
            raw = long.astype('i1') - short.astype('i1')  # Cancel two-sided bars.
            for condition in FILTERS:
                if frozen and condition != frozen['filter']:
                    continue
                if condition == 'candle':
                    gated = raw * ((raw * self.candle) >= .30)
                elif condition == 'volume':
                    gated = raw * self.volume
                elif condition == 'reversal':
                    gated = raw * (raw == self.reversal)
                else:
                    gated = raw
                for gate, (first, last) in GATES.items():
                    if frozen and gate != frozen['gate']:
                        continue
                    fill = self.tape.minute + 1
                    times = ((fill >= first) & (fill <= last) &
                             (fill <= self.tape.bounds - 16))
                    spec = dict(family=family, k=k, threshold=h, filter=condition, gate=gate)
                    yield spec, gated * times

    def frozen(self, rule):
        return next(self.variants(rule['family'], rule['k'], rule))[1]


def entries(side, delay=0):
    """At most two entries a day. No overlap since HOLD < GAP."""
    first = (side != 0).argmax(axis=1)
    remaining = (side != 0) & (np.arange(side.shape[1]) >= first[:, None] + GAP)
    second = remaining.argmax(axis=1)
    days = np.repeat(np.arange(len(first)), 2)
    bars = np.column_stack((first, second)).ravel()
    ok = np.column_stack((side.any(axis=1), remaining.any(axis=1))).ravel()
    d, i = days[ok], bars[ok]
    return d, i + 1 + delay, side[d, i]


def fast_replay(tape, entered, costs, brackets=BRACKETS):
    """Reprice the whole bracket path for each order, with a 45-minute time cap."""
    slip, through, _ = costs
    d, i, sign = entered
    # 15:55/12:55 is a scheduled market exit, not a last observed close.
    cap = np.minimum(tape.lengths[d] - 5, i + HOLD)
    entry = tape['nqo'][d, i] + sign * slip * TICK
    scan = i[:, None] + np.arange(HOLD)
    active = scan < cap[:, None]
    grid = (d[:, None], np.minimum(scan, cap[:, None]))
    up, down = tape['nqh'][grid], tape['nql'][grid]
    high = (np.where(sign[:, None] > 0, up, down) - entry[:, None]) * sign[:, None]
    low = (np.where(sign[:, None] > 0, down, up) - entry[:, None]) * sign[:, None]
    for tp, risk in brackets:
        stops = active & (low <= -risk)
        targets = active & (high >= tp + through * TICK)
        hits = stops | targets
        where = hits.argmax(axis=1)
        j = np.where(hits.any(axis=1), i + where, cap)
        idx = (np.arange(len(i)), where)
        is_stop, is_tp = stops[idx], targets[idx]
        start = sign * (tape['nqo'][d, j] - entry)
        ties = is_stop & is_tp & (start > -risk) & (start < tp + through * TICK)
        is_stop &= start < tp + through * TICK
        gain = np.where(is_stop, np.minimum(-risk, start) - slip * TICK,
                        np.where(is_tp, tp, start - slip * TICK))
        yield tp, risk, j, gain * USD - 2 * FEE, int(ties.sum())


def wilson(wins, n):
    if not n:
        return None
    z = 1.959963984540054
    p = wins / n
    mid = p + z ** 2 / (2 * n)
    delta = z * (p * (1 - p) / n + z ** 2 / (4 * n ** 2)) ** .5
    return [100 * (mid + s * delta) / (1 + z ** 2 / n) for s in (-1, 1)]


def summary(pnl):
    n = len(pnl)
    w, l = int(sum(pnl > 0)), int(sum(pnl < 0))
    up, down = float(pnl[pnl > 0].sum()), float(-pnl[pnl < 0].sum())
    return dict(trades=n, wins=w, losses=l, scratch=n - w - l,
                win_pct=100 * w / n if n else None, wilson95_pct=wilson(w, n),
                pf=up / down if down else None, net_usd=up - down,
                expectancy_usd=(up - down) / n if n else None,
                avg_win_usd=up / w if w else None, avg_loss_usd=-down / l if l else None,
                payoff=(up / w) / (down / l) if w and l else None)


def screen_score(tape, days, pnl, weekly):
    """Favor positive PF across both halves, payoff, coverage and usable counts.

    One predeclared score per family, no 2026 observations. The search is
    exploratory. The separate acceptance criteria are not this score.
    """
    splits = tape.weeks[days] < tape.nweeks // 2
    halves = [pnl[splits], pnl[~splits]]
    if min(map(len, halves)) < 55:
        return -1e6
    pf = [a[a > 0].sum() / max(1, -a[a < 0].sum()) for a in halves]
    n = len(days) * 52 / tape.nweeks
    band = max(160 - n, n - 200, 0)
    return (min(pf) + .25 * sum(pf) + .5 * (pnl > 0).mean()
            - .5 * (weekly < 3).mean() - band / 250)


def fingerprint(*cols):
    return digest(np.column_stack(cols).astype('<i8').tobytes())


def screen(tape):
    signals = Signals(tape)
    choices = []
    distinct, portfolios = set(), set()
    totals = Counter()
    for family in FAMILIES:
        best, winner = -float('inf'), None
        counts = Counter()
        for k in LOOKBACKS:
            for spec, side in signals.variants(family, k):
                entered = entries(side)
                d, i, sign = entered
                distinct.add(fingerprint(d, i, sign))
                weekly = np.bincount(tape.weeks[d], minlength=tape.nweeks)
                floor = weekly.min() >= 3
                in_band = 160 <= len(d) * 52 / tape.nweeks <= 200
                for tp, risk, j, pnl, ties in fast_replay(tape, entered, CASES['base']):
                    portfolios.add(fingerprint(d, i, sign, j, pnl / 5))
                    pf_pass = pnl[pnl > 0].sum() >= -2.1 * pnl[pnl < 0].sum() > 0
                    acc = (pnl > 0).mean() if len(d) else 0
                    counts['rows'] += 1
                    counts['floor'] += int(floor)
                    counts['floor_and_band'] += int(floor and in_band)
                    counts['pf_ge_2_1_at_least_136_trades'] += int(pf_pass and len(d) >= 136)
                    counts['wins_ge_85pct_at_least_136_trades'] += int(acc >= .85 and len(d) >= 136)
                    counts['wins_ge_92pct_at_least_136_trades'] += int(acc >= .92 and len(d) >= 136)
                    counts['joint_point_gates'] += int(floor and in_band and pf_pass and acc >= .92)
                    score = screen_score(tape, d, pnl, weekly)
                    if score > best:
                        best = score
                        winner = {**spec, 'tp': tp, 'risk': risk}
        if best <= -1e6:
            raise ValueError(f'No eligible {family}')
        choices.append({'rule': winner, 'score': best, 'counts': dict(counts)})
        totals.update(counts)
        print(family, winner, round(best, 4), flush=True)
    return dict(counts=dict(totals), signal_variants=len(FAMILIES) * len(LOOKBACKS) * 4 *
                len(FILTERS) * len(GATES), distinct_signed_entries=len(distinct),
                distinct_position_ledgers=len(portfolios), choices=choices)
def replay_order(tape, d, i, s, rule, costs, marks, balance):
    """One whole NQ contract. Return realized P&L and exit diagnostics."""
    slip, through, _ = costs
    slipped = slip * TICK
    tp, risk = rule['tp'], rule['risk']
    threshold = tp + through * TICK
    fill = tape['nqo'][d, i] + s * slipped
    cap = min(i + HOLD, int(tape.lengths[d] - 5))
    for j in range(i, cap + 1):
        opening = s * (tape['nqo'][d, j] - fill)
        if j == cap:
            gross, why = opening - slipped, 'time'
            break
        if opening >= threshold:
            gross, why = tp, 'target_open'
            break
        if opening <= -risk:
            gross, why = opening - slipped, 'stop_open'
            break
        a = s * (tape['nqh'][d, j] - fill)
        b = s * (tape['nql'][d, j] - fill)
        if min(a, b) <= -risk:
            gross, why = -risk - slipped, 'tie_stop' if max(a, b) >= threshold else 'stop'
            break
        if max(a, b) >= threshold:
            gross, why = tp, 'target'
            break
        # Only mark positions still open at this minute close.
        marks.append(balance + s * (tape['nqc'][d, j] - fill) * USD - FEE)
    return j, gross * USD - FEE * 2, why


def drawdown(pnl):
    equity = CAPITAL + np.r_[0, np.asarray(pnl)]
    peaks = np.maximum.accumulate(equity)
    dd = peaks - equity
    return dict(usd=float(dd.max()), points=float(dd.max() / USD),
                pct=float((100 * dd / peaks).max()))


def risk_stats(pnl, marks, daily):
    previous = CAPITAL + np.r_[0, daily.cumsum()[:-1]]
    r = daily / previous
    sigma = r.std()
    downside = np.sqrt(np.mean(np.minimum(0, r) ** 2))
    dd = drawdown(daily.cumsum())
    growth = (1 + daily.sum() / CAPITAL) ** (252 / len(r)) - 1
    return dict(trade_dd=drawdown(pnl.cumsum()), minute_close_realized_dd=drawdown(marks),
                session_dd=dd, sharpe_252=r.mean() * 252**.5 / sigma if sigma else None,
                sortino_252=r.mean() * 252**.5 / downside if downside else None,
                calmar_252=growth * 100 / dd['pct'] if dd['pct'] else None,
                longest_loss_streak=max((sum(1 for _ in g) for b, g in groupby(pnl < 0)
                                         if b), default=0),
                worst_trade_usd=float(pnl.min()) if len(pnl) else None,
                worst_day_usd=float(daily.min()),
                worst_5pct_mean_usd=float(np.sort(pnl)[:int(np.ceil(.05 * len(pnl)))].mean())
                if len(pnl) else None)


def evaluate(tape, side, rule, costs):
    slip, _, delay = costs
    marks, trades, spacing = [], [], []
    reasons = Counter()
    balance = 0
    for d, row in enumerate(side):
        previous = None
        for idx in np.flatnonzero(row):
            i, s = int(idx) + 1 + delay, int(row[idx])
            if previous is not None:
                if i - previous < GAP:
                    continue
                spacing.append(i - previous)
            j, realized, why = replay_order(tape, d, i, s, rule, costs, marks, balance)
            trades.append((d, i, s, j, realized))
            reasons[why] += 1
            balance += realized
            marks.append(balance)
            previous = i
    # Independently check every signed entry, exit, collision and P&L.
    enter = entries(side, delay)
    brackets = [(rule['tp'], rule['risk'])]
    _, _, exits, gains, ties = next(fast_replay(tape, enter, costs, brackets))
    vec = np.column_stack((*enter, exits, gains))
    if not np.array_equal(vec, np.array(trades).reshape(-1, 5)) or ties != reasons['tie_stop']:
        raise AssertionError('screen disagrees with full order replay')
    d, i, s = enter
    daily = np.bincount(d, weights=gains, minlength=len(tape.dates))
    weekly = np.bincount(tape.weeks[d], minlength=tape.nweeks)
    earlier = tape.weeks[d] < tape.nweeks // 2
    return {
        **summary(gains),
        'earlier': summary(gains[earlier]), 'later': summary(gains[~earlier]),
        'raw_in_window': int(np.count_nonzero(side)), 'longs': int(sum(s > 0)),
        'min_same_day_gap_min': min(spacing, default=None),
        'same_day_pairs': len(spacing), 'exits': dict(reasons),
        'best_case_ties_net_usd': balance + ties * (sum(brackets[0]) + slip * TICK) * USD,
        'weekly_counts': weekly.tolist(), 'zero_weeks': int(sum(weekly == 0)),
        'weeks_under_three': int(sum(weekly < 3)), 'min_week': int(weekly.min()),
        'annualized_trades': len(gains) * 52 / tape.nweeks,
        'ledger_sha256': fingerprint(d, i, s, exits, gains / 5),
        **risk_stats(gains, marks, daily),
    }


def replay(tape, frozen):
    signals = Signals(tape)
    cases = []
    for choice in frozen['choices']:
        spec = choice['rule']
        side = signals.frozen(spec)
        cases.append({'rule': spec, 'cases': {
            label: evaluate(tape, side, spec, costs) for label, costs in CASES.items()
        }})
    return cases


def write(path, data):
    raw = json.dumps(data, indent=2, allow_nan=False) + '\n'
    if path.exists() and path.read_text() != raw:
        raise FileExistsError(f'Refusing to overwrite {path.name} with different results')
    if not path.exists():
        path.write_text(raw)
    print(path.name, digest(raw.encode()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=('screen', 'challenge'))
    p.add_argument('--data-dir', type=Path, required=True)
    args = p.parse_args()
    version = digest(SOURCE.read_bytes())
    if args.phase == 'screen':
        tape = Tape(args.data_dir, 2022)
        frozen = screen(tape)
        primary = max(frozen['choices'], key=lambda x: x['score'])['rule']
        write(LOCK, dict(source_sha256=version, sample=tape.meta, primary=primary,
                         screen=frozen, replays=replay(tape, frozen)))
    else:
        lock = json.loads(LOCK.read_bytes())
        if lock['source_sha256'] != version:
            raise ValueError('Freeze runner changed')
        tape = Tape(args.data_dir, 2026)
        write(REPORT, dict(source_sha256=version, frozen_sha256=digest(LOCK.read_bytes()),
                           sample=tape.meta, primary=lock['primary'],
                           replays=replay(tape, lock['screen'])))


if __name__ == '__main__':
    main()
