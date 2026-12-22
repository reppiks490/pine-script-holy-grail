from __future__ import annotations
import hashlib, json
from pathlib import Path
from datetime import datetime, timezone
from trading_research import MultiTimeframeContext, read_bars, resample_bars, simulate, summarize

SOURCE = Path('/workspace/nq_yahoo_5m_recent.csv')
OUT = Path('/workspace/pulse_finalists_yahoo_recent_2026-12-22.json')
FINALISTS = json.load(open('/workspace/evolved_top_holdout.json'))
# Include all 10 settings that had already been promoted to the prior holdout,
# plus two historical controls used to validate this replay path.
CONTROL_SETTINGS = [
    {'label':'control_tp13_conf6_chase075', 'settings': {'tp1_pts':13,'tp2_pts':39,'sl_pts':100,'tp1_split_pct':90,'qty_contracts':1,'tpsl_mode':'Fixed Points','use_tide':False,'use_adaptive_threshold':False,'conf_min_votes':6}},
    {'label':'control_tp14_conf6_chase075', 'settings': {'tp1_pts':14,'tp2_pts':42,'sl_pts':100,'tp1_split_pct':90,'qty_contracts':1,'tpsl_mode':'Fixed Points','use_tide':False,'use_adaptive_threshold':False,'conf_min_votes':6}},
]

def iso(ts): return datetime.fromtimestamp(int(ts), timezone.utc).isoformat()

def main():
    base=read_bars(SOURCE)
    sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    rows=[]
    for candidate in FINALISTS + CONTROL_SETTINGS:
        tf=int(candidate.get('tf_minutes',10))
        settings=dict(candidate['settings'])
        label=candidate['label']
        bars=resample_bars(base,tf,base_minutes=5,cme_session=True)
        context=MultiTimeframeContext(base,tf,base_minutes=5,cme_session=True)
        start=bars[0].ts
        end=bars[-1].ts+tf*60
        positions,signals=simulate(
            bars,tf,context,settings,min_gap_minutes=240,
            commission_per_side=2.50,slippage_ticks=2,point_value=20.0,mintick=0.25,
            base_minutes=5,cme_session=True,base_bars=base,bar_magnifier=True,
            initial_capital=100_000.0)
        metrics=summarize(positions,start,end,initial_capital=100_000.0,tf_minutes=tf)
        rows.append({'tf_minutes':tf,'label':label,'settings':settings,'signals':len(signals),'metrics':metrics})
    out={'status':'later_period_replay_of_frozen_pulse_finalists',
         'selection_note':'The 10 finalist configurations were chosen before this later tape was scored; all are shown. Two conf6 TP13/TP14 controls check consistency with previously reported later-tape PULSE results.',
         'source':{'path':str(SOURCE),'sha256':sha,'rows':len(base),'first_utc':iso(base[0].ts),'last_bar_utc':iso(base[-1].ts),'base_minutes':5,
                   'caveat':'Yahoo NQ=F stitched/continuous front-month bars; provider construction and roll back-adjustment are not independently established.'},
         'execution':{'entry':'PULSE Python engine/emulator, 10m or 20m chart bars built from source 5m standard OHLC','commission_per_side_usd':2.5,'slippage_ticks_per_side':2,'point_value_usd_per_point':20,'tick':0.25,'bar_magnifier':'source 5m bars'},
         'results':rows}
    OUT.write_text(json.dumps(out,indent=2,allow_nan=False))
    print(json.dumps({'source':out['source'],'results':[{'tf':r['tf_minutes'],'label':r['label'],'tp1':r['settings'].get('tp1_pts'),'trades':r['metrics']['trades'],'wr':r['metrics']['win_rate'],'pf':r['metrics']['profit_factor'],'net':r['metrics']['net'],'dd':r['metrics']['max_drawdown'],'trades_per_week':r['metrics']['trades_per_week'],'sharpe':r['metrics']['sharpe_daily']} for r in rows]},indent=2))

if __name__=='__main__': main()
