from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from trading_research import MultiTimeframeContext,read_bars,resample_bars,simulate,summarize
from icarus_engine.pine.timeframe import Bar

TAPE=Path('/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv')
OUT=Path('/workspace/pulse_htf_alignment_current_engine_replay_2026-12-22.json')
BASE={'tp1_pts':13,'tp2_pts':39,'sl_pts':100,'tp1_split_pct':50,'qty_contracts':1,'tpsl_mode':'Fixed Points','evo_mode':'Evolved','evo_signal_source':'Standard','use_real_ohlc':True,'use_tide':False,'use_adaptive_threshold':False,'conf_min_votes':5,'arm_max_chase_atr':0.5,'min_entry_gap_minutes':240,'use_session':True,'use_entry_window':True,'use_eod_flat':True}

def main():
 raw=read_bars(TAPE); base=[Bar(b.ts-300,b.o,b.h,b.l,b.c,b.v) for b in raw]
 bars=resample_bars(base,10,base_minutes=5,cme_session=True); ctx=MultiTimeframeContext(base,10,base_minutes=5,cme_session=True)
 start=bars[0].ts; end=bars[-1].ts+600; split=int(datetime(2025,10,1,tzinfo=timezone.utc).timestamp())
 rows=[]
 for gate in (0,1,2,3):
  settings={**BASE,'min_htf_alignment':gate}
  positions,signals=simulate(bars,10,ctx,settings,min_gap_minutes=240,commission_per_side=2.5,slippage_ticks=2,point_value=20,mintick=.25,base_minutes=5,cme_session=True,base_bars=base,bar_magnifier=True,initial_capital=100000)
  rows.append({'minimum_confirmed_htf_agreements':gate,'settings':settings,'signals':len(signals),**{k:summarize(positions,*span,tf_minutes=10) for k,span in {'full':(start,end),'train':(start,min(split,end)),'later':(max(start,split),end)}.items()}})
 out={'status':'frozen_htf_alignment_gate_screen','selection_policy':'Only the external confirmed-HTF alignment floor varies; all four levels are reported.','source':{'path':str(TAPE),'sha256':hashlib.sha256(TAPE.read_bytes()).hexdigest(),'base_rows':len(base),'chart_bars_10m':len(bars),'timestamps':'source 5m close timestamps shifted back 300s to bar opens'},'execution':{'costs':'$2.50 per side + two ticks per side; $20/point','gap_minutes':240,'bar_magnifier':'5m standard source bars','split':'2025-10-01 UTC','htf_series':'confirmed Supertrend direction for the five input HTFs'},'engine_hashes':{'inputs':hashlib.sha256(Path('/workspace/icarus-engine/icarus_engine/strategy/inputs.py').read_bytes()).hexdigest(),'pulse':hashlib.sha256(Path('/workspace/icarus-engine/icarus_engine/strategy/pulse.py').read_bytes()).hexdigest(),'runner':hashlib.sha256(Path('/workspace/trading_research.py').read_bytes()).hexdigest()},'results':rows}
 OUT.write_text(json.dumps(out,indent=2,allow_nan=False))
 print(json.dumps({'results':[{'gate':r['minimum_confirmed_htf_agreements'],**{k:{'trades':r[k]['trades'],'wr':r[k]['win_rate'],'wilson':r[k]['win_rate_wilson95'],'per_week':r[k]['trades_per_week'],'weeks_below3':r[k]['weeks_below_3'],'pf':r[k]['profit_factor'],'net':r[k]['net'],'dd':r[k]['max_drawdown'],'sharpe':r[k]['sharpe_daily']} for k in ('full','train','later')}} for r in rows]},indent=2))

if __name__=='__main__': main()
