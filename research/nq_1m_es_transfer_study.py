"""Frozen NQ-profile transfer replay on the archived ES1! 1m tape.

No parameters are searched or changed. Inputs are read directly from ZIP
members in memory; no raw market-data file is extracted or written.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import io
import json
import math
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

RESEARCH = Path('/workspace/pine-script-holy-grail/research')
sys.path.insert(0, str(RESEARCH))
import nq_1m_supertrend_ride_research as rr  # noqa: E402

ZIP_PATH = Path('/workspace/chart_types.zip')
MEMBERS = {
    'nq_1m': 'Csv files for different chart types/CME_MINI_DL_NQ1!, 1 3.csv',
    'nq_20m_ha': 'Csv files for different chart types/CME_MINI_DL_NQ1!, 9.csv',
    'nq_20m_standard': 'Csv files for different chart types/CME_MINI_DL_NQ1!, 20.csv',
    'es_1m': 'Csv files for different chart types/CME_MINI_DL_ES1!, 1.csv',
    'es_20m_ha': 'Csv files for different chart types/CME_MINI_DL_ES1!, 7.csv',
    'es_20m_standard': 'Csv files for different chart types/CME_MINI_DL_ES1!, 20.csv',
}
ATR_LENGTH = 14
FACTOR = 3.5
TARGET_POINTS = 20.0
RISK_CAP_POINTS = 80.0
COOLDOWN_MINUTES = 360
SLIPPAGE_TICKS_PER_MARKET_SIDE = 2
COMMISSION_PER_SIDE_USD = 2.50
ES_TICK_SIZE = 0.25
ES_POINT_VALUE_USD = 50.0
NQ_POINT_VALUE_USD = 20.0
START_EQUITY_USD = 100_000.0
SESSIONS_PER_YEAR = 252
OUTPUT = Path(__file__).resolve().with_name('nq_1m_es_transfer_study_2026-12-22.json')
PINE_PATH = Path('/workspace/pine-script-holy-grail/pine/icarus_free_1m_supertrend_candidate.pine')
SIMULATOR_PATH = RESEARCH / 'nq_1m_supertrend_ride_research.py'


def read_member(zf: zipfile.ZipFile, member: str) -> tuple[list[rr.Bar], dict[str, Any]]:
    digest = hashlib.sha256()
    with zf.open(member) as stream:
        while True:
            chunk = stream.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    bars: list[rr.Bar] = []
    with zf.open(member) as stream:
        reader = csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig', newline=''))
        required = {'time', 'open', 'high', 'low', 'close'}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f'{member}: missing OHLC columns')
        for row in reader:
            if not row:
                continue
            bars.append(rr.Bar(int(float(row['time'])), float(row['open']),
                               float(row['high']), float(row['low']), float(row['close'])))
    if not bars:
        raise ValueError(f'{member}: no bars')
    duplicate_ts = len(bars) - len({b.ts for b in bars})
    non_monotone = sum(bars[i].ts <= bars[i - 1].ts for i in range(1, len(bars)))
    ohlc_violations = sum(b.l > min(b.o, b.c) or b.h < max(b.o, b.c) or b.l > b.h for b in bars)
    off_tick = sum(abs(x / ES_TICK_SIZE - round(x / ES_TICK_SIZE)) > 1e-8
                   for b in bars for x in (b.o, b.h, b.l, b.c))
    gaps = [bars[i].ts - bars[i - 1].ts for i in range(1, len(bars))]
    from datetime import datetime, timezone
    first = datetime.fromtimestamp(bars[0].ts, timezone.utc)
    last = datetime.fromtimestamp(bars[-1].ts, timezone.utc)
    return bars, {
        'archive': str(ZIP_PATH), 'member': member, 'symbol_label': member.rsplit('/', 1)[-1].split(',')[0],
        'rows': len(bars), 'sha256_uncompressed_member': digest.hexdigest(),
        'first_utc': first.isoformat(), 'last_utc': last.isoformat(),
        'median_gap_seconds': sorted(gaps)[len(gaps) // 2] if gaps else None,
        'max_gap_seconds': max(gaps) if gaps else None,
        'duplicate_timestamps': duplicate_ts, 'non_monotone_timestamps': non_monotone,
        'ohlc_violations': ohlc_violations, 'off_es_tick_values': off_tick,
    }


def build(raw: list[rr.Bar], htf_ha: list[rr.Bar]) -> tuple[
        dict[int, rr.Signal], dict[int, tuple[int | None, float | None]], dict[str, int]]:
    d1, line1 = rr.supertrend(raw, ATR_LENGTH, FACTOR)
    d20, _ = rr.supertrend(htf_ha, ATR_LENGTH, FACTOR)
    # Current confirmed 20m HA state is available only after its bar ends.
    htf_ends = [bar.ts + 20 * 60 for bar in htf_ha]
    states: list[int | None] = []
    for bar in raw:
        index = bisect.bisect_right(htf_ends, bar.ts) - 1
        states.append(d20[index] if index >= 0 else None)
    signals: dict[int, rr.Signal] = {}
    context = {bar.ts: (d1[i], line1[i]) for i, bar in enumerate(raw)}
    for i in range(1, len(raw)):
        if d1[i] is None or d1[i - 1] is None or line1[i] is None or d1[i] == d1[i - 1]:
            continue
        signals[raw[i].ts] = rr.Signal(raw[i].ts, int(d1[i]), float(line1[i]), ((20, states[i]),))
    return signals, context, {
        '1m_ready_bars': sum(x is not None for x in d1),
        'confirmed_20m_ha_ready_at_1m_open_bars': sum(x is not None for x in states),
        'confirmed_1m_flip_signals': len(signals),
    }


def wilson_95(wins: int, n: int) -> list[float] | None:
    if n == 0:
        return None
    z = 1.959963984540054
    p = wins / n
    z2 = z * z
    den = 1 + z2 / n
    center = (p + z2 / (2 * n)) / den
    half = z * math.sqrt((p * (1 - p) + z2 / (4 * n)) / n) / den
    return [round(100 * (center - half), 2), round(100 * (center + half), 2)]


def summary(trades: list[rr.Trade], days: list[date], *, name: str) -> dict[str, Any]:
    wins = [t for t in trades if t.pnl > 0]
    losses = [t for t in trades if t.pnl < 0]
    eq = peak = trade_dd = 0.0
    for t in trades:
        eq += t.pnl
        peak = max(peak, eq)
        trade_dd = max(trade_dd, peak - eq)
    day_pnl = {d: 0.0 for d in days}
    for t in trades:
        entry_day = rr.et_datetime(t.entry_ts).date()
        if entry_day in day_pnl:
            day_pnl[entry_day] += t.pnl
    equity = START_EQUITY_USD
    equity_peak = START_EQUITY_USD
    daily_close_dd = 0.0
    returns = []
    for d in days:
        daily_return = day_pnl[d] / equity if equity > 0 else 0.0
        returns.append(daily_return)
        equity += day_pnl[d]
        equity_peak = max(equity_peak, equity)
        daily_close_dd = max(daily_close_dd, equity_peak - equity)
    mean = sum(returns) / len(returns) if returns else 0.0
    stdev = math.sqrt(sum((x - mean) ** 2 for x in returns) / (len(returns) - 1)) if len(returns) > 1 else 0.0
    downside_rms = math.sqrt(sum(min(x, 0.0) ** 2 for x in returns) / len(returns)) if returns else 0.0
    max_dd_pct = daily_close_dd / equity_peak if equity_peak else None
    cagr = ((equity / START_EQUITY_USD) ** (SESSIONS_PER_YEAR / len(days)) - 1
            if days and equity > 0 else None)
    weekly_counts: dict[str, int] = {}
    week_sessions: dict[str, int] = {}
    for d in days:
        iso = d.isocalendar()
        key = f'{iso.year}-W{iso.week:02d}'
        weekly_counts.setdefault(key, 0)
        week_sessions[key] = week_sessions.get(key, 0) + 1
    for t in trades:
        d = rr.et_datetime(t.entry_ts).date()
        iso = d.isocalendar()
        key = f'{iso.year}-W{iso.week:02d}'
        weekly_counts[key] = weekly_counts.get(key, 0) + 1
    per_day = Counter(rr.et_datetime(t.entry_ts).date().isoformat() for t in trades)
    gross_win = sum(t.pnl for t in wins)
    gross_loss = abs(sum(t.pnl for t in losses))
    selected = len(trades)
    return {
        'sample': name, 'observed_rth_sessions': len(days),
        'trades': selected, 'wins': len(wins), 'losses': len(losses),
        'win_rate_pct': round(100 * len(wins) / selected, 4) if selected else 0.0,
        'wilson_95_pct': wilson_95(len(wins), selected),
        'profit_factor': round(gross_win / gross_loss, 6) if gross_loss else None,
        'net_usd': round(sum(t.pnl for t in trades), 2),
        'expectancy_usd_per_trade': round(sum(t.pnl for t in trades) / selected, 2) if selected else 0.0,
        'max_trade_close_drawdown_usd': round(trade_dd, 2),
        'session_close_max_drawdown_usd': round(daily_close_dd, 2),
        'trades_per_session': round(selected / len(days), 4) if days else None,
        'trades_per_5_observed_sessions': round(selected * 5 / len(days), 4) if days else None,
        'entries_by_rth_day_et': dict(sorted(per_day.items())),
        'weekly_trade_counts': dict(sorted(weekly_counts.items())),
        'observed_rth_sessions_by_week': dict(sorted(week_sessions.items())),
        'weeks_with_3plus_trades': sum(n >= 3 for n in weekly_counts.values()),
        'observed_weeks': len(weekly_counts),
        'daily_return_sharpe_annualized_252': round(mean / stdev * math.sqrt(SESSIONS_PER_YEAR), 6) if stdev else None,
        'daily_return_sortino_annualized_252': round(mean / downside_rms * math.sqrt(SESSIONS_PER_YEAR), 6) if downside_rms else None,
        'daily_return_calmar_annualized_252': round(cagr / max_dd_pct, 6) if cagr is not None and max_dd_pct else None,
        'risk_ratio_basis': 'daily trade PnL booked to entry RTH session; zero-trade sessions included; 252-session annualization; session-close marks only',
        'exit_reasons': dict(sorted(Counter(t.exit_reason for t in trades).items())),
        'trade_rows': [
            {'side': 'long' if t.direction > 0 else 'short',
             'entry_et': rr.et_datetime(t.entry_ts).isoformat(),
             'exit_et': rr.et_datetime(t.exit_ts).isoformat(),
             'entry_price': t.entry_price, 'exit_price': t.exit_price,
             'exit_reason': t.exit_reason, 'net_usd': round(t.pnl, 2), 'win': t.pnl > 0}
            for t in trades
        ],
    }


def restricted_summary(trades: list[rr.Trade], days: list[date], start: date | None, end: date | None, name: str) -> dict[str, Any]:
    scoped_days = [d for d in days if (start is None or d >= start) and (end is None or d < end)]
    chosen = [t for t in trades if (start is None or rr.et_datetime(t.entry_ts).date() >= start)
              and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    return summary(chosen, scoped_days, name=name)


def ha_match(standard: list[rr.Bar], supplied_ha: list[rr.Bar]) -> dict[str, Any]:
    expected = rr.heikin_ashi_bars(standard)
    expected_by_ts = {b.ts: b for b in expected}
    compared = 0
    exact = 0
    max_abs = 0.0
    for b in supplied_ha:
        e = expected_by_ts.get(b.ts)
        if e is None:
            continue
        compared += 1
        diffs = [abs(x - y) for x, y in zip((b.o, b.h, b.l, b.c), (e.o, e.h, e.l, e.c))]
        if max(diffs) <= 1e-8:
            exact += 1
        max_abs = max(max_abs, *diffs)
    return {'common_timestamp_bars': compared, 'exact_ohlc_matches': exact,
            'max_abs_ohlc_difference_points': round(max_abs, 8),
            'validation': 'supplied HA series compared to causal HA transform of the same symbol standard 20m export'}


def main() -> None:
    with zipfile.ZipFile(ZIP_PATH) as zf:
        for member in MEMBERS.values():
            if member not in zf.namelist():
                raise FileNotFoundError(member)
        sources: dict[str, list[rr.Bar]] = {}
        metadata: dict[str, dict[str, Any]] = {}
        for name, member in MEMBERS.items():
            sources[name], metadata[name] = read_member(zf, member)
    signals: dict[str, dict[int, rr.Signal]] = {}
    contexts: dict[str, dict[int, tuple[int | None, float | None]]] = {}
    diagnostics: dict[str, dict[str, int]] = {}
    for symbol in ('nq', 'es'):
        signals[symbol], contexts[symbol], diagnostics[symbol] = build(sources[f'{symbol}_1m'], sources[f'{symbol}_20m_ha'])
    _, nq_days = rr.rth_calendar(sources['nq_1m'])
    _, es_days = rr.rth_calendar(sources['es_1m'])
    if len(es_days) <= 1:
        raise ValueError('ES has insufficient observed RTH sessions for the fixed 11/5 split')
    split_index = int(len(es_days) * 0.70)
    split_index = max(1, min(len(es_days) - 1, split_index))
    split_date = es_days[split_index]
    train_days, holdout_days = es_days[:split_index], es_days[split_index:]
    if len(train_days) != 11 or len(holdout_days) != 5:
        raise ValueError(f'expected the same 11/5 split, got {len(train_days)}/{len(holdout_days)}')
    if es_days != nq_days:
        raise ValueError(f'NQ/ES observed RTH dates differ: NQ={nq_days}, ES={es_days}')
    runs = {}
    settings = [
        ('es_unfiltered_1m_st_baseline', 'es', (), ES_POINT_VALUE_USD),
        ('es_frozen_20m_ha_candidate', 'es', (20,), ES_POINT_VALUE_USD),
        ('nq_frozen_20m_ha_reference', 'nq', (20,), NQ_POINT_VALUE_USD),
    ]
    for name, symbol, gates, point_value in settings:
        trades = rr.simulate(sources[f'{symbol}_1m'], signals[symbol], contexts[symbol],
                             TARGET_POINTS, RISK_CAP_POINTS, gates,
                             slippage_ticks=SLIPPAGE_TICKS_PER_MARKET_SIDE,
                             point_value=point_value,
                             commission_per_side=COMMISSION_PER_SIDE_USD,
                             cooldown_minutes=COOLDOWN_MINUTES)
        days = es_days if symbol == 'es' else nq_days
        runs[name] = {
            'symbol': symbol.upper(), 'htf_gate': 'confirmed 20m Heikin Ashi Supertrend direction' if gates else 'none',
            'fixed_settings': {'1m_supertrend_atr': ATR_LENGTH, 'supertrend_factor': FACTOR,
                               'target_points': TARGET_POINTS, 'max_initial_risk_points': RISK_CAP_POINTS,
                               'cooldown_minutes': COOLDOWN_MINUTES, 'gates': list(gates)},
            'costs': {'point_value_usd_per_point': point_value,
                      'tick_size_points': ES_TICK_SIZE,
                      'tick_value_usd': ES_TICK_SIZE * point_value,
                      'commission_usd_per_contract_per_side': COMMISSION_PER_SIDE_USD,
                      'adverse_slippage_ticks_per_market_or_stop_side': SLIPPAGE_TICKS_PER_MARKET_SIDE,
                      'target_limit_slippage_ticks': 0},
            'all': summary(trades, days, name='all_observed_sessions'),
            'train_11_sessions': restricted_summary(trades, days, days[0], split_date, 'first_11_sessions'),
            'holdout_5_sessions': restricted_summary(trades, days, split_date, None, 'last_5_sessions'),
        }
    result = {
        'status': 'fixed_no_tuning_cross_asset_transfer',
        'study_date_utc': '2026-12-22',
        'code_provenance': {
            'pine_candidate_path': str(PINE_PATH),
            'pine_candidate_sha256': hashlib.sha256(PINE_PATH.read_bytes()).hexdigest(),
            'replay_simulator_path': str(SIMULATOR_PATH),
            'replay_simulator_sha256': hashlib.sha256(SIMULATOR_PATH.read_bytes()).hexdigest(),
            'study_runner_path': str(Path(__file__).resolve()),
            'study_runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        },
        'archive_zip': {'path': str(ZIP_PATH), 'sha256': hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()},
        'profile_frozen_before_es_transfer': True,
        'frozen_profile': {'base_signal': 'confirmed standard 1m Supertrend flip',
                           'atr_length': ATR_LENGTH, 'factor': FACTOR,
                           'candidate_gate': 'confirmed 20m Heikin Ashi Supertrend direction agrees with 1m flip',
                           'target_points': TARGET_POINTS, 'initial_risk_cap_points': RISK_CAP_POINTS,
                           'entry_spacing_minutes': COOLDOWN_MINUTES,
                           'entry_window': 'weekday 09:30–16:00 ET RTH',
                           'position_policy': 'one open position; opposite flip closes next available RTH open and reverses only if gate/cooldown pass; close at final observed RTH bar',
                           '10m_and_60m_gates': 'not included; saved NQ candidate default is 20m HA only'},
        'cost_assumptions': {'ES_tick_size_points': ES_TICK_SIZE,
                             'ES_tick_value_usd': ES_TICK_SIZE * ES_POINT_VALUE_USD,
                             'ES_point_value_usd': ES_POINT_VALUE_USD,
                             'commission_usd_per_contract_per_side': COMMISSION_PER_SIDE_USD,
                             'adverse_slippage_ticks_on_entry_and_market_or_stop_exit': SLIPPAGE_TICKS_PER_MARKET_SIDE,
                             'target_limit_slippage_ticks': 0,
                             'note': 'Same $2.50/side commission and 2-tick adverse market/stop slippage assumptions as the NQ replay; ES economics use $50/point and $12.50/tick. These are model assumptions, not a broker quote.'},
        'execution_model': 'Existing local NQ research simulator: next available RTH open; fixed target limit; initial Supertrend stop capped at 80 points; stop trails only after completed 1m bars; stop-first if target and stop are both touched within one 1m OHLC bar; RTH session close flatten. Python OHLC model, not TradingView broker emulator.',
        'sources': metadata,
        'ha_source_validation': {'nq_native_20m_ha_vs_standard': ha_match(sources['nq_20m_standard'], sources['nq_20m_ha']),
                                 'es_native_20m_ha_vs_standard': ha_match(sources['es_20m_standard'], sources['es_20m_ha'])},
        'session_split': {'method': '70/30 chronological split by observed ES RTH dates, preserving NQ 11/5 split',
                          'same_dates_as_nq': es_days == nq_days,
                          'train_sessions': len(train_days), 'train_first_et': train_days[0].isoformat(),
                          'train_last_et': train_days[-1].isoformat(),
                          'holdout_sessions': len(holdout_days), 'holdout_first_et': holdout_days[0].isoformat(),
                          'holdout_last_et': holdout_days[-1].isoformat(),
                          'all_observed_sessions': [d.isoformat() for d in es_days]},
        'indicator_diagnostics': diagnostics,
        'runs': runs,
        'limitations': [
            'The dates are the same 16-session Sep 2026 sample already used in the NQ 14,400-setting development screen.',
            'Earlier research used ES 20m Heikin-Ashi direction as a cross-asset gate on NQ over this same sample (15 trades, 86.7% wins, PF 4.63, +$4,025, $760 trade-close DD). ES context has therefore been exposed to prior screening; this transfer is not an untouched asset holdout.',
            'The ES 1m input has no volume column, and the continuous ES1! contract/roll adjustment is not verified.',
            'Only 16 sessions and a 5-session later slice: annual frequency, long-run accuracy and risk ratios cannot be established.',
            'Sharpe/Sortino/Calmar are arithmetic annualizations from session-close trade PnL and are highly unstable on this small sample; drawdown omits floating intraday equity.',
            'The model assumes fixed ES point value, costs and 2-tick market/stop slippage; fills, queue priority, bid/ask spread and native TradingView execution have not been verified.',
        ],
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('wrote', OUTPUT)
    print('source dates:', result['session_split']['all_observed_sessions'])
    for name, run in runs.items():
        for scope in ('all', 'train_11_sessions', 'holdout_5_sessions'):
            m = run[scope]
            print(name, scope, m['trades'], m['wins'], f"{m['win_rate_pct']:.2f}%",
                  'PF', m['profit_factor'], 'net', m['net_usd'],
                  'tradeDD', m['max_trade_close_drawdown_usd'],
                  'dailyDD', m['session_close_max_drawdown_usd'],
                  'weekCounts', m['weekly_trade_counts'])


if __name__ == '__main__':
    main()
