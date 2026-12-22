"""Read-only comparison of the frozen Free candidate with a causal Mobius zone gate.

Output is written beside this runner in the Pine repository. The source
research runner and candidate are imported/read only.
"""
from __future__ import annotations
import hashlib
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path('/workspace')
RESEARCH = ROOT / 'pine-script-holy-grail' / 'research'
sys.path.insert(0, str(RESEARCH))
import icarus_1m_st_mtf_grid as grid
import nq_1m_supertrend_ride_research as rr

CANDIDATE = ROOT / 'pine-script-holy-grail' / 'pine' / 'icarus_free_1m_supertrend_candidate.pine'
TAPE = ROOT / 'user_nq_chart_exports' / 'NQ1!_1_3.csv'
HA20 = ROOT / 'user_nq_chart_exports' / 'NQ1!_9.csv'
ST60 = ROOT / 'user_nq_chart_exports' / 'NQ1!_60.csv'
OUT = Path(__file__).with_name('nq_1m_mobius_zone_gate_followup_2026-12-22.json')
PROFILE = {
    'st_length': 14, 'st_factor': 3.5, 'htf_gate': (20,),
    'target_points': 20.0, 'max_initial_risk_points': 80.0,
    'cooldown_minutes': 360, 'entry': 'next 1m open',
    'session': 'RTH entries and RTH daily flatten',
    'slippage_ticks_per_fill': 2, 'commission_per_side_usd': 2.5,
    'point_value_usd': 20.0,
}


def pine_round_tick(v: float, tick: float = 0.25) -> float:
    # Pine math.round rounds half steps away from zero; positive NQ price levels
    # dominate this tape, and this form also handles any negative value safely.
    x = v / tick
    return (int(x + 0.5) if x >= 0 else -int(-x + 0.5)) * tick


def mobius_zone_states(bars: list[rr.Bar]) -> tuple[list[dict], list[dict]]:
    """Return before-bar and after-bar state snapshots for pasted Mobius defaults."""
    n = len(bars)
    tr = [0.0] * n
    for i, b in enumerate(bars):
        if i == 0:
            tr[i] = b.h - b.l
        else:
            prev = bars[i-1].c
            tr[i] = max(b.h-b.l, abs(b.h-prev), abs(b.l-prev))
    before: list[dict] = []
    after: list[dict] = []
    sup_high = sup_atr = sup_stop = None
    dem_low = dem_atr = dem_stop = None
    previous_zone_atr = None
    for i, b in enumerate(bars):
        current_atr = (pine_round_tick(sum(tr[i-4:i+1]) / 5.0) if i >= 4 else None)
        before.append({
            'supply_high': sup_high, 'supply_stop': sup_stop,
            'demand_low': dem_low, 'demand_stop': dem_stop,
            'zone_atr': previous_zone_atr,
        })
        if i >= 5 and current_atr is not None:
            higher_highs = sum(bars[j].h > bars[j-1].h for j in range(i-4, i+1)) >= 5
            higher_lows = sum(bars[j].l > bars[j-1].l for j in range(i-4, i+1)) >= 4
            lower_lows = sum(bars[j].l < bars[j-1].l for j in range(i-4, i+1)) >= 5
            lower_highs = sum(bars[j].h < bars[j-1].h for j in range(i-4, i+1)) >= 4
            if higher_highs and higher_lows:
                sup_high = b.h
                sup_atr = current_atr
                sup_stop = pine_round_tick(max(bars[i-1].l, sup_high - sup_atr * 0.7))
            elif sup_high is not None and b.h > sup_high:
                sup_high = b.h
                sup_stop = pine_round_tick(max(bars[i-1].l, sup_high - sup_atr * 0.7))
            if lower_lows and lower_highs:
                dem_low = b.l
                dem_atr = current_atr
                dem_stop = pine_round_tick(min(bars[i-1].h, dem_low + dem_atr * 0.7))
            elif dem_low is not None and b.l < dem_low:
                dem_low = b.l
                dem_stop = pine_round_tick(min(bars[i-1].h, dem_low + dem_atr * 0.7))
        after.append({
            'supply_high': sup_high, 'supply_stop': sup_stop,
            'demand_low': dem_low, 'demand_stop': dem_stop,
            'zone_atr': current_atr,
        })
        previous_zone_atr = current_atr
    return before, after


def zone_pass(direction: int, close: float, state: dict, tol_mult: float = 0.25) -> bool:
    atr = state['zone_atr']
    if atr is None:
        return False
    tol = atr * tol_mult
    if direction > 0:
        lo, hi = state['demand_low'], state['demand_stop']
        return lo is not None and hi is not None and lo - tol <= close <= hi + tol
    lo, hi = state['supply_stop'], state['supply_high']
    return lo is not None and hi is not None and lo - tol <= close <= hi + tol


def iso_week_key(ts: int) -> str:
    dt = rr.et_datetime(ts)
    iso = dt.isocalendar()
    return f'{iso.year}-W{iso.week:02d}'


def summarize(trades: list[rr.Trade], days: list[date]) -> dict:
    met = rr.metrics(trades, None, None, days)
    weekly = defaultdict(lambda: {'trades': 0, 'wins': 0, 'net_usd': 0.0})
    for t in trades:
        k = iso_week_key(t.entry_ts)
        weekly[k]['trades'] += 1
        weekly[k]['wins'] += int(t.pnl > 0)
        weekly[k]['net_usd'] += t.pnl
    met['weekly_by_entry_iso_week_et'] = {k: {**v, 'net_usd': round(v['net_usd'], 2)} for k,v in sorted(weekly.items())}
    return met


def tagged(signals: dict[int, rr.Signal], raw: list[rr.Bar], states: list[dict]) -> tuple[dict[int, rr.Signal], dict[str, int]]:
    by_ts = {b.ts: (i,b) for i,b in enumerate(raw)}
    out = {}
    counts = {'all_flip_signals': len(signals), 'baseline_20m_gate_signals': 0,
              'zone_pass_after_confirmation_update': 0, 'zone_pass_previous_bar_snapshot': 0,
              'baseline_20m_plus_confirmation_zone': 0,
              'baseline_20m_plus_previous_zone': 0}
    for ts, sig in signals.items():
        i, bar = by_ts[ts]
        pass20 = rr.gate_pass(sig, (20,))
        anchor = bar.l if sig.direction > 0 else bar.h
        pass_now = zone_pass(sig.direction, anchor, states[1][i])
        pass_prev = zone_pass(sig.direction, anchor, states[0][i])
        counts['baseline_20m_gate_signals'] += int(pass20)
        counts['zone_pass_after_confirmation_update'] += int(pass_now)
        counts['zone_pass_previous_bar_snapshot'] += int(pass_prev)
        counts['baseline_20m_plus_confirmation_zone'] += int(pass20 and pass_now)
        counts['baseline_20m_plus_previous_zone'] += int(pass20 and pass_prev)
        # Sentinel gate preserves all flips for exits while blocking new entries
        # on a zone failure, matching the Pine strategy's entry-only filter.
        out[ts] = rr.Signal(ts, sig.direction, sig.st_line,
                            sig.htf + ((-9876, sig.direction if pass_now else 0),))
    return out, counts


def with_previous_gate(signals: dict[int, rr.Signal], raw: list[rr.Bar], states: list[dict]) -> dict[int, rr.Signal]:
    by_ts = {b.ts: (i,b) for i,b in enumerate(raw)}
    out = {}
    for ts, sig in signals.items():
        i, b = by_ts[ts]
        anchor = b.l if sig.direction > 0 else b.h
        passed = zone_pass(sig.direction, anchor, states[0][i])
        out[ts] = rr.Signal(ts, sig.direction, sig.st_line,
                            sig.htf + ((-9876, sig.direction if passed else 0),))
    return out



def qualifying_events(raw: list[rr.Bar], signals: dict[int, rr.Signal], states: tuple[list[dict], list[dict]]) -> list[dict]:
    by_ts = {b.ts: (i, b) for i, b in enumerate(raw)}
    events = []
    for ts, sig in signals.items():
        i, b = by_ts[ts]
        anchor = b.l if sig.direction > 0 else b.h
        now = zone_pass(sig.direction, anchor, states[1][i])
        prev = zone_pass(sig.direction, anchor, states[0][i])
        if not (rr.gate_pass(sig, (20,)) and (now or prev)):
            continue
        local = rr.et_datetime(ts)
        close_minute = (13 * 60 if local.date().isoformat() == '2026-09-07' else 16 * 60)
        close_hour, close_min = divmod(close_minute, 60)
        close_dt = local.replace(hour=close_hour, minute=close_min, second=0, microsecond=0)
        signal_close = rr.et_datetime(ts + 60)
        rth_open = local.replace(hour=9, minute=30, second=0, microsecond=0)
        next_open_entry_window = (local.weekday() < 5 and signal_close >= rth_open and
                                  signal_close < close_dt.replace(minute=close_dt.minute) - __import__('datetime').timedelta(minutes=1))
        events.append({
            'signal_time_et': local.isoformat(),
            'next_open_entry_time_et': signal_close.isoformat(),
            'side': 'long' if sig.direction > 0 else 'short',
            'signal_bar_low': b.l, 'signal_bar_high': b.h,
            'zone_anchor_price': anchor,
            'confirmed_20m_ha_direction': dict(sig.htf).get(20),
            'confirmation_update_zone_pass': now,
            'previous_bar_zone_snapshot_pass': prev,
            'candidate_next_open_entry_window': next_open_entry_window,
            'confirmation_zone_state': states[1][i],
            'previous_bar_zone_state': states[0][i],
        })
    return events

def main() -> None:
    raw, source = rr.load_bars(TAPE)
    ha20, info20 = rr.load_bars(HA20)
    st60, info60 = rr.load_bars(ST60)
    _, days = rr.rth_calendar(raw)
    signals, context = grid.build_signals(raw, ha20, st60, PROFILE['st_length'], PROFILE['st_factor'])
    states = mobius_zone_states(raw)
    tagged_now, counts = tagged(signals, raw, states)
    tagged_prev = with_previous_gate(signals, raw, states)
    base = rr.simulate(raw, signals, context, PROFILE['target_points'], PROFILE['max_initial_risk_points'], PROFILE['htf_gate'],
                       slippage_ticks=PROFILE['slippage_ticks_per_fill'], point_value=PROFILE['point_value_usd'],
                       commission_per_side=PROFILE['commission_per_side_usd'], cooldown_minutes=PROFILE['cooldown_minutes'])
    now = rr.simulate(raw, tagged_now, context, PROFILE['target_points'], PROFILE['max_initial_risk_points'], PROFILE['htf_gate'] + (-9876,),
                      slippage_ticks=PROFILE['slippage_ticks_per_fill'], point_value=PROFILE['point_value_usd'],
                      commission_per_side=PROFILE['commission_per_side_usd'], cooldown_minutes=PROFILE['cooldown_minutes'])
    prev = rr.simulate(raw, tagged_prev, context, PROFILE['target_points'], PROFILE['max_initial_risk_points'], PROFILE['htf_gate'] + (-9876,),
                       slippage_ticks=PROFILE['slippage_ticks_per_fill'], point_value=PROFILE['point_value_usd'],
                       commission_per_side=PROFILE['commission_per_side_usd'], cooldown_minutes=PROFILE['cooldown_minutes'])
    baseline = summarize(base, days)
    events = qualifying_events(raw, signals, states)
    def compact_trades(items):
        return [{'entry_time_et': rr.et_datetime(t.entry_ts).isoformat(),
                 'side': 'long' if t.direction > 0 else 'short', 'pnl_usd': t.pnl,
                 'exit_time_et': rr.et_datetime(t.exit_ts).isoformat(), 'exit_reason': t.exit_reason}
                for t in items]
    if baseline['trades'] != 16 or baseline['wins'] != 15:
        raise AssertionError(f'Frozen baseline replay changed: {baseline}')
    output = {
        'status': 'same_sample_exploratory_filter_comparison_not_validation',
        'profile': PROFILE,
        'candidate': {'path': str(CANDIDATE), 'sha256': hashlib.sha256(CANDIDATE.read_bytes()).hexdigest()},
        'research_runner': {'path': str(Path(grid.__file__).resolve()), 'sha256': hashlib.sha256(Path(grid.__file__).read_bytes()).hexdigest()},
        'execution_engine': {'path': str(Path(rr.__file__).resolve()), 'sha256': hashlib.sha256(Path(rr.__file__).read_bytes()).hexdigest()},
        'tape': source, 'native_20m_ha': info20, 'native_60m_standard': info60,
        'zone_gate_definition': {
            'mobius_defaults': {'trend_period': 5.0, 'risk_multiplier': 0.7, 'zone_proximity_multiplier': 0.25},
            'zone_atr': 'rounded 5-bar SMA of true range, as in pasted Mobius script (not Wilder ATR)',
            'anchor': 'standard-OHLC low on a long flip and high on a short flip, both from the confirmed 1m signal bar; this mirrors the pasted Mobius pivot-low/pivot-high price anchor as closely as the candidate signal allows',
            'long': 'signal-bar low in [latest demand low - 0.25*zoneATR, latest demand stop + 0.25*zoneATR]',
            'short': 'signal-bar high in [latest supply stop - 0.25*zoneATR, latest supply high + 0.25*zoneATR]',
            'confirmation_snapshot': 'update Mobius zones with signal bar OHLC, then test close using that bar current rounded SMA-TR; this is causal and matches pasted source update-before-signal order',
            'previous_bar_snapshot': 'test close with all zone boundaries and rounded SMA-TR state frozen at the preceding 1m bar close; causal timing control',
            'entry_only_filter': 'all Supertrend flips remain in the signal stream so opposite flips still exit positions; zone condition gates only flat entries and reversals, like the Pine candidate gate',
        },
        'signal_diagnostics': counts,
        'qualified_signal_events_including_timing_sensitivity': events,
        'results': {
            'baseline_frozen_candidate_20m_HA': baseline,
            'confirmation_bar_updated_zone_gate': summarize(now, days),
            'previous_bar_zone_snapshot_gate': summarize(prev, days),
            'trade_ledgers': {'baseline': compact_trades(base),
                              'confirmation_bar_updated_zone_gate': compact_trades(now),
                              'previous_bar_zone_snapshot_gate': compact_trades(prev)},
        },
        'limitations': [
            'The tape covers only 16 RTH dates; the selected profile and this gate comparison use the same already-screened sample, so these are not independent out-of-sample estimates.',
            'This is the existing Python OHLC replay ledger, not TradingView strategy-emulator or live-fill validation.',
            'The zone filter maps the Mobius pivot-price test to the Supertrend signal-bar close because the frozen candidate has no pivot event; this explicit proxy is a research definition, not Pine parity.',
            'Mobius pivot tie handling is irrelevant to this zone-only transfer; however the source zone math and execution use OHLC and cannot prove intrabar order, queue priority, or exact fill prices.',
            "The current candidate early-close schedule, confirmed-HTF merge, and 1m Supertrend history must still be validated against TradingView; replay uses exported native 20m HA and 60m standard series plus the existing runner alignment.",
        ],
    }
    OUT.write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({
        'out': str(OUT), 'candidate_sha256': output['candidate']['sha256'],
        'profile': PROFILE, 'signals': counts,
        'metrics': {k: {f: output['results'][k][f] for f in ('trades','wins','win_rate_pct','profit_factor','net_usd','max_trade_close_drawdown_usd','weekly_by_entry_iso_week_et')}
                    for k in ('baseline_frozen_candidate_20m_HA','confirmation_bar_updated_zone_gate','previous_bar_zone_snapshot_gate')},
        'qualified_signal_events': events,
    }, indent=2))

if __name__ == '__main__':
    main()
