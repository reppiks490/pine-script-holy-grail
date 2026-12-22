from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from trading_research import MultiTimeframeContext,read_bars,resample_bars,simulate,summarize
from icarus_engine.pine.timeframe import Bar

TAPE=Path('/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv')
OUT=Path('/workspace/pulse_stop_cap_current_engine_replay_2026-12-22.json')
STOPS=(20,40,60,80,100)
BASE={'tp1_pts':13,'tp2_pts':39,'tp1_split_pct':50,'qty_contracts':1,'tpsl_mode':'Fixed Points','evo_mode':'Evolved','evo_signal_source':'Standard','use_real_ohlc':True,'use_tide':False,'use_adaptive_threshold':False,'conf_min_votes':5,'arm_max_chase_atr':0.5,'min_entry_gap_minutes':240,'use_session':True,'use_entry_window':True,'use_eod_flat':True}

def iso(ts): return datetime.fromtimestamp(int(ts),timezone.utc).isoformat()

def main():
 raw=read_bars(TAPE)
 base=[Bar(b.ts-300,b.o,b.h,b.l,b.c,b.v) for b in raw]
 bars=resample_bars(base,10,base_minutes=5,cme_session=True)
 context=MultiTimeframeContext(base,10,base_minutes=5,cme_session=True)
 start=bars[0].ts; end=bars[-1].ts+600
 split=int(datetime(2025,10,1,tzinfo=timezone.utc).timestamp())
 rows=[]
 for stop in STOPS:
  settings={**BASE,'sl_pts':stop}
  pos,sigs=simulate(bars,10,context,settings,min_gap_minutes=240,
     commission_per_side=2.50,slippage_ticks=2,point_value=20.0,mintick=.25,
     base_minutes=5,cme_session=True,base_bars=base,bar_magnifier=True,initial_capital=100000.0)
  rows.append({'stop_cap_points':stop,'settings':settings,'signals':len(sigs),
    'full':summarize(pos,start,end,tf_minutes=10),
    'train':summarize(pos,start,min(split,end),tf_minutes=10),
    'later':summarize(pos,max(start,split),end,tf_minutes=10)})
 out={'status':'current_engine_timestamp_corrected_bar_magnified_stop_sensitivity',
  'selection_policy':'Only the initial stop cap varies; all five rows are reported.',
  'source':{'path':str(TAPE),'sha256':hashlib.sha256(TAPE.read_bytes()).hexdigest(),'base_rows':len(base),'chart_bars_10m':len(bars),'timestamp_convention':'source 5m close timestamps shifted back 300s to bar opens','start_utc':iso(start),'end_utc':iso(end)},
  'execution':{'engine':'/workspace/trading_research.py with current /workspace/icarus-engine PULSE v4 port','signal_context':'causal PULSE context, 5m source magnification for 10m bracket fills','commission_per_side_usd':2.5,'slippage_ticks_per_side':2,'point_value_usd_per_point':20.0,'tick_size':0.25,'entry_spacing_minutes':240,'split_utc':'2025-10-01T00:00:00+00:00'},
  'engine_hashes':{'inputs_py':hashlib.sha256(Path('/workspace/icarus-engine/icarus_engine/strategy/inputs.py').read_bytes()).hexdigest(),'pulse_py':hashlib.sha256(Path('/workspace/icarus-engine/icarus_engine/strategy/pulse.py').read_bytes()).hexdigest(),'runner_py':hashlib.sha256(Path('/workspace/trading_research.py').read_bytes()).hexdigest()},
  'results':rows}
 OUT.write_text(json.dumps(out,indent=2,allow_nan=False))
 print(json.dumps({'source':out['source'],'engine_hashes':out['engine_hashes'],'results':[{'stop':r['stop_cap_points'],**{k:{'trades':r[k]['trades'],'win_rate':r[k]['win_rate'],'wilson95':r[k]['win_rate_wilson95'],'trades_per_week':r[k]['trades_per_week'],'weeks_below_3':r[k]['weeks_below_3'],'PF':r[k]['profit_factor'],'net':r[k]['net'],'DD':r[k]['max_drawdown'],'Sharpe':r[k]['sharpe_daily'],'Sortino':r[k]['sortino_daily'],'Calmar':r[k]['calmar_daily']} for k in ('full','train','later')}} for r in rows]},indent=2))

if __name__=='__main__':main()
