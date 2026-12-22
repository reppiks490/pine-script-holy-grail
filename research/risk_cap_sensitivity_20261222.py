from __future__ import annotations
import json
import hashlib
from pathlib import Path
import icarus_1m_st_mtf_grid as grid
import nq_1m_supertrend_ride_research as rr
import overnight_context_ablation_20261222 as overnight

ROOT=Path('/workspace')
SOURCES={
    'september_nq1_user_tape': ROOT/'user_nq_chart_exports/NQ1!_1_3.csv',
    'december_yahoo_nqf': ROOT/'nq_yahoo_NQF_1m_2026-12-14_to_latest.csv',
}
HA20=ROOT/'user_nq_chart_exports/NQ1!_9.csv'
RISK_CAPS=(15.0,20.0,25.0,30.0,40.0,60.0,80.0)
TARGETS=(13.0,20.0)
COOLDOWN=360

def make_signals(raw, native_ha20=None):
    d1,line1=rr.supertrend(raw,14,3.5)
    ha20=native_ha20 if native_ha20 is not None else rr.heikin_ashi_bars(grid.aggregate_utc(raw,20))
    d20,_=rr.supertrend(ha20,14,3.5)
    c20=grid.map_context(raw,ha20,d20,20)
    signals={}
    ctx={b.ts:(d1[i],line1[i]) for i,b in enumerate(raw)}
    for i in range(1,len(raw)):
        if d1[i] is None or d1[i-1] is None or line1[i] is None or d1[i]==d1[i-1]:
            continue
        signals[raw[i].ts]=rr.Signal(raw[i].ts,int(d1[i]),float(line1[i]),((20,c20[i]),))
    return signals,ctx

rows=[]
for name,path in SOURCES.items():
    raw,info=rr.load_bars(path)
    info['sha256']=hashlib.sha256(path.read_bytes()).hexdigest(); info['rows']=len(raw)
    native=None
    if name=='september_nq1_user_tape': native,_=rr.load_bars(HA20)
    signals,ctx=make_signals(raw,native)
    _,days=rr.rth_calendar(raw)
    globex=overnight.overnight_context(raw,days)
    base=signals
    gated,_=overnight.context_gate_signals(base,globex,'globex_direction')
    for target in TARGETS:
        for risk in RISK_CAPS:
            for gate_name,signal_map,gates in (('20m_ha',base,(20,)),('20m_ha_plus_globex',gated,(20,overnight.EXTRA_GATE_ID))):
                trades=rr.simulate(raw,signal_map,ctx,target,risk,gates,slippage_ticks=2,point_value=20.0,
                                   commission_per_side=2.5,cooldown_minutes=COOLDOWN)
                m=overnight.metric(trades,days,None,None)
                row={'dataset':name,'gate':gate_name,'target_points':target,'risk_cap_points':risk,**m}
                rows.append(row)
    if name=='december_yahoo_nqf':
        # Frozen 20-point/80-point base parity check against the separately saved replay.
        base_row=next(r for r in rows if r['dataset']==name and r['gate']=='20m_ha' and r['target_points']==20 and r['risk_cap_points']==80)
        expected=(6,5,83.33333333333333,1.2229102167182662,360.0,1615.0)
        observed=(base_row['trades'],base_row['wins'],base_row['win_rate_pct'],base_row['profit_factor'],base_row['net_usd'],base_row['max_trade_close_drawdown_usd'])
        assert observed[:2]==expected[:2] and all(abs(float(a)-float(b))<1e-7 for a,b in zip(observed[2:],expected[2:])),observed

out={'status':'fixed-signal risk-cap sensitivity; not a parameter-selection study','candidate':{'1m_supertrend_atr':14,'factor':3.5,'htf_gate':'causal 20m Heikin-Ashi Supertrend(14,3.5)','target_points':list(TARGETS),'risk_caps':list(RISK_CAPS),'cooldown_minutes':COOLDOWN,'fees':{'commission_usd_per_side':2.5,'slippage_ticks_per_market_fill':2,'point_value':20}},'sources':{},'results':rows,'limitations':['September is development data already examined during the 14,400-case screen.','December is a six-session Yahoo NQ=F snapshot and is not continuous with NQ1!; contract/roll identity differs.','Only 6 recent sessions and 16 September sessions; no annual or confidence claim is supported.','A risk cap is not a max-loss guarantee: opening gaps/slippage and platform fills can exceed the cap.','The overnight gate requires complete 18:00 and 08:29 bars; missing context blocks signals.','Python/Pine order parity and TradingView compile remain unverified.']}
for name,path in SOURCES.items():
    raw,info=rr.load_bars(path); out['sources'][name]={**info,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'rows':len(raw)}
path=ROOT/'risk_cap_sensitivity_20261222.json'; path.write_text(json.dumps(out,indent=2)+'\n')
md=['# Frozen stop-cap sensitivity — 2026-12-22','', 'Entries, 20m-HA gate, 360m spacing, fees and execution assumptions stayed fixed. Only target and initial risk cap varied. The Globex gate is predeclared and uses the exact 18:00 open to 08:30 close direction; absent boundary bars block the entry. No row is promoted from this sensitivity screen.','', '| Data | Gate | TP | Risk cap | Trades/Wins | WR | PF | Net | Max close DD | Trades/5 sessions |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
for r in rows:
    pf='undefined' if r['profit_factor'] is None else f"{r['profit_factor']:.3f}"
    md.append(f"| {r['dataset']} | {r['gate']} | {r['target_points']:.0f} | {r['risk_cap_points']:.0f} | {r['trades']}/{r['wins']} | {r['win_rate_pct']:.1f}% | {pf} | ${r['net_usd']:.0f} | ${r['max_trade_close_drawdown_usd']:.0f} | {r['trades_per_5_sessions']:.2f} |")
md+=['','## Source caveats','', '- September NQ1! is the already-screened 16-session sample.', '- December Yahoo NQ=F is a separate six-session snapshot with a different continuous-contract construction.', '- 1m OHLC uses conservative stop-first same-bar handling; it cannot prove exact tick execution or queue fills.', '- The recent baseline row is asserted against the saved six-trade replay before output is written.', '- TradingView compilation and native broker-emulator parity have not been verified.','']
(ROOT/'risk_cap_sensitivity_20261222.md').write_text('\n'.join(md))
print('base parity: passed')
for r in rows:
    if r['target_points']==20 and r['risk_cap_points'] in (20,40,80):
        print(r['dataset'],r['gate'],f"tp={r['target_points']:.0f} cap={r['risk_cap_points']:.0f}",f"trades={r['trades']} wins={r['wins']} wr={r['win_rate_pct']:.1f}%",f"PF={r['profit_factor']}",f"net={r['net_usd']:.0f}",f"DD={r['max_trade_close_drawdown_usd']:.0f}",f"per5={r['trades_per_5_sessions']:.2f}")
print('JSON',path)
