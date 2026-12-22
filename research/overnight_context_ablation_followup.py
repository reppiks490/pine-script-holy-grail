"""Frozen four-cell overnight-context ablation for a 1m NQ candidate.

No parameters are searched or fitted. The candidate mechanics are fixed at
1m Supertrend(14, 3.5), confirmed 20m HA Supertrend(14, 3.5) direction gate,
TP 20 points, initial risk cap 80 points, 360 minute entry spacing, one NQ
contract, $2.50 per side and two adverse ticks on market orders. The matrix
changes only whether 1m signal state and 20m gate state are computed using
full exported ETH history or RTH-only bars. Orders execute against the same
regular 1m OHLC tape and are flattened at RTH close.

This is a small development-period ablation, not an independent holdout.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from typing import Any

ROOT = Path('/workspace')
sys.path.insert(0, str(ROOT))
import icarus_1m_st_mtf_grid as grid  # noqa: E402
import nq_1m_supertrend_ride_research as rr  # noqa: E402

RAW_PATH = ROOT / 'user_nq_chart_exports/NQ1!_1_3.csv'
HA20_PATH = ROOT / 'user_nq_chart_exports/NQ1!_9.csv'
OUT_JSON = ROOT / 'overnight_context_ablation_followup.json'
OUT_MD = ROOT / 'overnight_context_ablation_followup.md'
ET = ZoneInfo('America/New_York')
ST_LENGTH = 14
ST_FACTOR = 3.5
TARGET = 20.0
RISK = 80.0
COOLDOWN = 360
SLIPPAGE_TICKS = 2
POINT_VALUE = 20.0
COMMISSION_SIDE = 2.50
STARTING_EQUITY = 100_000.0
GATES = (20,)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dt_et(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(ET)


def is_rth(ts: int) -> bool:
    d = dt_et(ts)
    minute = d.hour * 60 + d.minute
    return d.weekday() < 5 and 570 <= minute < 960


def source_info(path: Path) -> dict[str, Any]:
    bars, _ = rr.load_bars(path)
    return {
        'path': str(path.resolve()),
        'sha256': sha(path),
        'rows': len(bars),
        'first_utc': datetime.fromtimestamp(bars[0].ts, timezone.utc).isoformat(),
        'last_utc': datetime.fromtimestamp(bars[-1].ts, timezone.utc).isoformat(),
        'median_gap_seconds': sorted([bars[i].ts-bars[i-1].ts for i in range(1,len(bars))])[max(0,(len(bars)-1)//2)] if len(bars)>1 else None,
    }


def aggregate_context(bars: list[rr.Bar], minutes: int, scope: str) -> tuple[list[rr.Bar], list[int], dict[str, Any]]:
    """Session-anchored HTF bars, retaining only bins with full minute coverage."""
    span = minutes * 60
    groups: dict[tuple[date, int], list[rr.Bar]] = defaultdict(list)
    bounds: dict[tuple[date, int], tuple[int, int]] = {}
    if scope == 'rth_only':
        selected = [b for b in bars if is_rth(b.ts)]
        observed_session_ends = {
            day: max(b.ts for b in selected if dt_et(b.ts).date() == day) + 60
            for day in {dt_et(b.ts).date() for b in selected}
        }
    elif scope == 'eth':
        selected = list(bars)
        observed_session_ends = {}
    else:
        raise ValueError(scope)
    for b in selected:
        local = dt_et(b.ts)
        minute = local.hour * 60 + local.minute
        if scope == 'rth_only':
            day = local.date()
            start = int(datetime.combine(day, time(9,30), ET).timestamp())
            # Keep a complete shortened final bar on exchange early-close days.
            end = observed_session_ends[day]
        else:
            # CME electronic session is anchored at 18:00 ET and has the
            # 17:00-18:00 maintenance break. Use the represented 1m rows as
            # the actual source bars; do not synthesize missing observations.
            if minute >= 1080:
                day = local.date() + timedelta(days=1)
                start = int(datetime.combine(local.date(), time(18,0), ET).timestamp())
                end = int(datetime.combine(day, time(17,0), ET).timestamp())
            elif minute < 1020:
                day = local.date()
                start = int(datetime.combine(day - timedelta(days=1), time(18,0), ET).timestamp())
                end = int(datetime.combine(day, time(17,0), ET).timestamp())
            else:
                continue
        idx = (b.ts - start) // span
        bin_start = start + idx * span
        bin_end = min(bin_start + span, end)
        key = (day, idx)
        groups[key].append(b)
        bounds[key] = (bin_start, bin_end)
    out: list[rr.Bar] = []
    ends: list[int] = []
    incomplete: list[dict[str, Any]] = []
    for key in sorted(groups, key=lambda k: bounds[k][0]):
        group = sorted(groups[key], key=lambda b: b.ts)
        start, end = bounds[key]
        expected = (end - start) // 60
        exact = len(group) == expected and all(b.ts == start + i * 60 for i,b in enumerate(group))
        if not exact:
            incomplete.append({'bin_start_et': datetime.fromtimestamp(start,timezone.utc).astimezone(ET).isoformat(),
                               'expected_minutes': expected, 'observed_minutes': len(group)})
            continue
        out.append(rr.Bar(start, group[0].o, max(b.h for b in group), min(b.l for b in group), group[-1].c))
        ends.append(end)
    return out, ends, {
        'scope': scope,
        'timeframe_minutes': minutes,
        'retained_complete_bins': len(out),
        'incomplete_bins_excluded': len(incomplete),
        'incomplete_bin_examples': incomplete[:12],
    }


def context_state_map(bars: list[rr.Bar], ends: list[int], directions: list[int|None], timestamps: list[int]) -> dict[int, int|None]:
    return {ts: (directions[i] if (i := bisect.bisect_right(ends, ts)-1) >= 0 else None) for ts in timestamps}


def full_eth_gate(native_ha20: list[rr.Bar], timestamps: list[int]) -> dict[int, int|None]:
    dirs, _ = rr.supertrend(native_ha20, ST_LENGTH, ST_FACTOR)
    ends = [b.ts + 20*60 for b in native_ha20]
    return context_state_map(native_ha20, ends, dirs, timestamps)


def rth_only_gate(raw: list[rr.Bar], timestamps: list[int]) -> tuple[dict[int, int|None], dict[str, Any]]:
    bars, ends, diag = aggregate_context(raw, 20, 'rth_only')
    ha = rr.heikin_ashi_bars(bars)
    dirs, _ = rr.supertrend(ha, ST_LENGTH, ST_FACTOR)
    return context_state_map(ha, ends, dirs, timestamps), {**diag, 'ha_source': 'causally transformed from complete RTH-only 20m standard OHLC bins'}


def build_signals(one_minute: list[rr.Bar], gate_by_ts: dict[int, int|None]) -> tuple[dict[int, rr.Signal], dict[int, tuple[int|None,float|None]], dict[str, Any]]:
    dirs, lines = rr.supertrend(one_minute, ST_LENGTH, ST_FACTOR)
    st_context = {b.ts: (dirs[i], lines[i]) for i,b in enumerate(one_minute)}
    signals: dict[int, rr.Signal] = {}
    for i in range(1, len(one_minute)):
        if dirs[i] is None or dirs[i-1] is None or lines[i] is None or dirs[i] == dirs[i-1]:
            continue
        b = one_minute[i]
        signals[b.ts] = rr.Signal(b.ts, int(dirs[i]), float(lines[i]), ((20, gate_by_ts.get(b.ts)),))
    return signals, st_context, {
        'one_minute_context_bars': len(one_minute),
        'one_minute_ready_bars': sum(x is not None for x in dirs),
        'one_minute_flip_count_total_context': len(signals),
        'one_minute_flip_count_rth': sum(is_rth(ts) for ts in signals),
        'rth_gate_qualified_flip_count': sum(is_rth(ts) and s.htf[0][1] == s.direction for ts,s in signals.items()),
    }


def metric(trades: list[rr.Trade], days: list[date], start: date|None, end: date|None) -> dict[str, Any]:
    selected = [t for t in trades if (start is None or rr.et_datetime(t.entry_ts).date() >= start) and (end is None or rr.et_datetime(t.entry_ts).date() < end)]
    active_days = [d for d in days if (start is None or d >= start) and (end is None or d < end)]
    base = rr.metrics(selected, None, None, active_days)
    daily: dict[date,float] = {d:0.0 for d in active_days}
    for t in selected:
        d = rr.et_datetime(t.entry_ts).date()
        if d in daily: daily[d] += t.pnl
    rets = [daily[d]/STARTING_EQUITY for d in active_days]
    mu = sum(rets)/len(rets) if rets else 0.0
    var = sum((x-mu)**2 for x in rets)/(len(rets)-1) if len(rets)>1 else 0.0
    sd = math.sqrt(var)
    downside = math.sqrt(sum(min(x,0.0)**2 for x in rets)/len(rets)) if rets else 0.0
    sharpe = mu/sd*math.sqrt(252) if sd else None
    sortino = mu/downside*math.sqrt(252) if downside else None
    total = sum(rets)
    ann = (1+total)**(252/len(rets))-1 if rets and 1+total > 0 else None
    calmar = ann/(base['max_trade_close_drawdown_usd']/STARTING_EQUITY) if ann is not None and base['max_trade_close_drawdown_usd']>0 else None
    base['daily_sharpe_252'] = sharpe
    base['daily_sortino_252'] = sortino
    base['daily_calmar_252'] = calmar
    base['ratio_basis'] = 'Daily PnL attributed to entry date / fixed $100,000; 252-session annualization; unstable on 5-16 sessions.'
    return base


def signal_comparison(full: dict[int, rr.Signal], other: dict[int, rr.Signal]) -> dict[str, Any]:
    f = {ts:s.direction for ts,s in full.items() if is_rth(ts)}
    o = {ts:s.direction for ts,s in other.items() if is_rth(ts)}
    union = set(f)|set(o)
    common = set(f)&set(o)
    return {
        'full_eth_1m_rth_flip_signals': len(f),
        'rth_only_1m_flip_signals': len(o),
        'same_timestamp_same_direction': sum(f[t] == o[t] for t in common),
        'same_timestamp_opposite_direction': sum(f[t] != o[t] for t in common),
        'full_eth_only_timestamps': len(set(f)-set(o)),
        'rth_only_only_timestamps': len(set(o)-set(f)),
        'union_timestamp_count': len(union),
        'signal_timestamp_jaccard': len(common)/len(union) if union else None,
    }


def trade_signature(trades: list[rr.Trade]) -> dict[tuple[int,int], rr.Trade]:
    return {(t.direction,t.entry_ts):t for t in trades}


def trade_diff(a: list[rr.Trade], b: list[rr.Trade]) -> dict[str, Any]:
    x,y=trade_signature(a),trade_signature(b)
    common=set(x)&set(y)
    return {
        'baseline_trade_count':len(a),
        'comparison_trade_count':len(b),
        'same_direction_entry_timestamp_count':len(common),
        'baseline_only_entries':len(set(x)-set(y)),
        'comparison_only_entries':len(set(y)-set(x)),
        'common_entry_pnl_changed_count':sum(abs(x[k].pnl-y[k].pnl)>1e-8 for k in common),
    }


def run() -> dict[str, Any]:
    raw, _ = rr.load_bars(RAW_PATH)
    native_ha20, _ = rr.load_bars(HA20_PATH)
    rth = [b for b in raw if is_rth(b.ts)]
    _, days = rr.rth_calendar(raw)
    split_i = max(1,min(len(days)-1,int(len(days)*0.70)))
    split_day=days[split_i]
    timestamps=[b.ts for b in raw]
    gate_eth=full_eth_gate(native_ha20,timestamps)
    gate_rth, rth_gate_diag = rth_only_gate(raw,timestamps)
    scenarios=(
        ('eth_1m__eth_20mHA',raw,gate_eth),
        ('rth_1m__eth_20mHA',rth,gate_eth),
        ('eth_1m__rth_20mHA',raw,gate_rth),
        ('rth_1m__rth_20mHA',rth,gate_rth),
    )
    results=[]; signal_sets={}; trade_sets={}
    for name, one_minute, gate in scenarios:
        signals, st_context, diagnostics=build_signals(one_minute,gate)
        trades=rr.simulate(raw,signals,st_context,TARGET,RISK,GATES,
            slippage_ticks=SLIPPAGE_TICKS,point_value=POINT_VALUE,
            commission_per_side=COMMISSION_SIDE,cooldown_minutes=COOLDOWN)
        signal_sets[name]=signals; trade_sets[name]=trades
        results.append({
            'variant':name,
            'context_definition':'eth uses every observed 1m record outside the 17:00-18:00 ET maintenance interval; rth uses weekdays 09:30-16:00 ET only',
            'diagnostics':diagnostics,
            'all':metric(trades,days,None,None),
            'train':metric(trades,days,days[0],split_day),
            'holdout':metric(trades,days,split_day,None),
            'trades_by_session':{d.isoformat():{'trades':sum(rr.et_datetime(t.entry_ts).date()==d for t in trades),'wins':sum(rr.et_datetime(t.entry_ts).date()==d and t.pnl>0 for t in trades),'net_usd':round(sum(t.pnl for t in trades if rr.et_datetime(t.entry_ts).date()==d),2)} for d in days},
            'trade_rows':[{'direction':'long' if t.direction>0 else 'short','entry_et':rr.et_datetime(t.entry_ts).isoformat(),'exit_et':rr.et_datetime(t.exit_ts).isoformat(),'entry':t.entry_price,'exit':t.exit_price,'pnl_usd':t.pnl,'reason':t.exit_reason} for t in trades],
            'max_entries_per_session':max(Counter(rr.et_datetime(t.entry_ts).date() for t in trades).values(),default=0),
        })
    # Candidate parity against the already-reproduced screen implementation.
    base_grid_signals, base_grid_st = grid.build_signals(raw,native_ha20,[],ST_LENGTH,ST_FACTOR)
    # Grid build_signals calls only the timeframes fixed in its state tuple; a
    # dummy 60m input is unnecessary for extracting the 20m state.
    candidate = rr.simulate(raw,base_grid_signals,base_grid_st,TARGET,RISK,GATES,
        slippage_ticks=SLIPPAGE_TICKS,point_value=POINT_VALUE,
        commission_per_side=COMMISSION_SIDE,cooldown_minutes=COOLDOWN)
    base = trade_sets['eth_1m__eth_20mHA']
    # Compare signaled baseline with independently built native-20m state. This
    # catches differences in signal mapping before interpreting the ablation.
    parity={'candidate_native_export_trade_signatures_match':[(t.direction,t.entry_ts,t.exit_ts,round(t.pnl,8),t.exit_reason) for t in base]==[(t.direction,t.entry_ts,t.exit_ts,round(t.pnl,8),t.exit_reason) for t in candidate],
            'candidate_trades':len(candidate),'independent_full_eth_trades':len(base)}
    parity['candidate_native_export_metrics']=rr.metrics(candidate,None,None,days)
    comps={
        'rth_1m__eth_20mHA_vs_full_eth_baseline':trade_diff(base,trade_sets['rth_1m__eth_20mHA']),
        'eth_1m__rth_20mHA_vs_full_eth_baseline':trade_diff(base,trade_sets['eth_1m__rth_20mHA']),
        'rth_both_vs_full_eth_baseline':trade_diff(base,trade_sets['rth_1m__rth_20mHA']),
        'one_minute_signal_set_full_vs_rth':signal_comparison(signal_sets['eth_1m__eth_20mHA'],signal_sets['rth_1m__eth_20mHA']),
    }
    return {
        'status':'fixed_parameter_context_ablation_descriptive_only',
        'candidate':{
            'entry':'confirmed 1m regular-OHLC Supertrend(14,3.5) flip; next RTH 1m open',
            'gate':'confirmed 20m Heikin Ashi Supertrend(14,3.5), direction match',
            'target_points':TARGET,'risk_cap_points':RISK,'cooldown_minutes':COOLDOWN,
            'execution':'same regular 1m OHLC path for every context variant; stop first on same-bar target/stop ambiguity; target at limit; market exits pay 2 adverse ticks; $2.50 per side; flatten at RTH close',
            'data_scope_note':'The source 1m chart session setting is not preserved in the CSV metadata. The ETH candidate cell uses all observed non-maintenance 1m bars as an upper-context model. The Pine script explicitly forces extended ETH for the 20m HA gate, while its 1m Supertrend follows the chart session setting.',
        },
        'sample':{
            'rth_sessions':len(days),'dates_et':[d.isoformat() for d in days],
            'train_sessions':split_i,'train_last_et':days[split_i-1].isoformat(),
            'holdout_sessions':len(days)-split_i,'holdout_first_et':split_day.isoformat(),'holdout_last_et':days[-1].isoformat(),
            'chronology':'70/30 split by observed RTH session dates; trade attribution by entry date. Same observations were used by the broader 14,400-configuration search; the later slice is not untouched.',
            'partial_session_dates_et':[d.isoformat() for d in days if sum(is_rth(b.ts) and dt_et(b.ts).date()==d for b in raw)<390],
        },
        'source':{'nq_1m_regular':source_info(RAW_PATH),'nq_20m_ha_native':source_info(HA20_PATH)},
        'rth_only_20m_ha_aggregation':rth_gate_diag,
        'results':results,
        'signal_and_trade_comparisons':comps,
        'candidate_parity':parity,
        'limitations':[
            'This is a 16-session NQ development tape, not long-run or independent validation; the 70/30 split was already touched by prior parameter search.',
            'The indicator context comparison only tests whether ETH bars alter fixed Supertrend states and the frozen candidate replay; it cannot establish that overnight context causes or predicts PnL.',
            'CSV metadata does not identify the TradingView chart session setting; a Free-plan live chart can therefore realize a different 1m indicator history from the ETH cell.',
            'Execution is a bar-based replay with deterministic conservative ambiguity rules, not queue-priority, bid/ask, latency, fees beyond the specified commission, or live-fill evidence.',
            'Annualized risk ratios on 5-16 sessions are descriptive and unstable.',
        ],
    }


def fnum(x: Any, digits: int=2) -> str:
    if x is None: return '—'
    if isinstance(x,float): return f'{x:.{digits}f}'
    return str(x)


def markdown(out: dict[str, Any]) -> str:
    lines=['# Frozen NQ overnight-context ablation follow-up','',
      '## Fixed candidate','',
      '1m standard-OHLC Supertrend(14, 3.5) flips, confirmed 20m Heikin Ashi Supertrend(14, 3.5) direction gate, 20-point target, 80-point initial risk cap, and 360-minute spacing. Every variant trades the same regular 1m OHLC tape with the same costs and exits. Only the history used to calculate the 1m Supertrend and 20m HA gate changes.','',
      'The full-ETH cell uses all observed 1m bars except the 17:00–18:00 ET maintenance interval. The RTH cell uses only weekday 09:30–16:00 bars. Pine explicitly requests ETH for its 20m HA gate; its 1m Supertrend inherits the chart session, which is not recorded in the source CSV.','',
      '## Results','',
      '| 1m history | 20m HA history | Split | Trades | Wins | Win % | PF | Net $ | Avg win $ | Avg loss $ | Max close DD $ | Trades / 5 sessions | Sharpe | Sortino | Calmar |','|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for row in out['results']:
        left,right=row['variant'].split('__')
        for split in ('all','train','holdout'):
            m=row[split]
            lines.append('| '+left.replace('_',' ')+' | '+right.replace('_',' ')+' | '+split+' | '+str(m['trades'])+' | '+str(m['wins'])+' | '+fnum(m['win_rate_pct'])+'% | '+fnum(m['profit_factor'],3)+' | '+fnum(m['net_usd'])+' | '+fnum(m['average_win_usd'])+' | '+fnum(m['average_loss_usd'])+' | '+fnum(m['max_trade_close_drawdown_usd'])+' | '+fnum(m['trades_per_5_sessions'])+' | '+fnum(m['daily_sharpe_252'],3)+' | '+fnum(m['daily_sortino_252'],3)+' | '+fnum(m['daily_calmar_252'],3)+' |')
    lines += ['', '## Signal differences','', 'The signal comparison shows how much the RTH 1m flip set changes when the 1m indicator is recomputed without ETH bars. The four trade cells separate that effect from the higher-timeframe 20m HA gate.','', '```json', json.dumps(out['signal_and_trade_comparisons'],indent=2,sort_keys=True), '```','', '## Provenance and limits','', f"- 1m source: `{out['source']['nq_1m_regular']['path']}` — SHA-256 `{out['source']['nq_1m_regular']['sha256']}`, {out['source']['nq_1m_regular']['rows']} rows.", f"- Native 20m HA source: `{out['source']['nq_20m_ha_native']['path']}` — SHA-256 `{out['source']['nq_20m_ha_native']['sha256']}`, {out['source']['nq_20m_ha_native']['rows']} rows.", f"- Sample: {out['sample']['rth_sessions']} observed RTH dates; 70/30 split is {out['sample']['train_sessions']} train / {out['sample']['holdout_sessions']} holdout, but this tape already entered a 14,400-setting search.", '- This is a fixed-parameter context ablation, not evidence of a causal overnight edge or long-run profitability. The historical 20m context export and the 1m CSV do not carry the TradingView chart-session preference.', '- Entry, exit, OHLC ambiguity, slippage, and commissions are simulated; queue priority and actual top/bottom-tick fills are not known.', '- Annualized Sharpe, Sortino, and Calmar are unstable with only 5–16 sessions.', '']
    return '\n'.join(lines)


def main() -> None:
    out=run()
    out['runner_sha256']=sha(Path(__file__))
    OUT_JSON.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    OUT_MD.write_text(markdown(out),encoding='utf-8')
    print(json.dumps({'json':str(OUT_JSON),'markdown':str(OUT_MD),'baseline':out['results'][0]['all'],'parity':out['candidate_parity'],'comparisons':out['signal_and_trade_comparisons']},indent=2,sort_keys=True))

if __name__=='__main__':
    main()
