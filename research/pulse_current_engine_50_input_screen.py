from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from trading_research import MultiTimeframeContext,read_bars,resample_bars,simulate,summarize
from icarus_engine.pine.timeframe import Bar

TAPE=Path('/workspace/mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv')
SPECS=Path('/workspace/basic_pulse_evolved_sweep_specs.json')
OUT=Path('/workspace/pulse_current_engine_50_input_screen_2026-12-22.json')


def main():
    raw=read_bars(TAPE)
    base=[Bar(b.ts-300,b.o,b.h,b.l,b.c,b.v) for b in raw]
    bars=resample_bars(base,10,base_minutes=5,cme_session=True)
    context=MultiTimeframeContext(base,10,base_minutes=5,cme_session=True)
    start=bars[0].ts
    end=bars[-1].ts+600
    split=int(datetime(2025,10,1,tzinfo=timezone.utc).timestamp())
    specs=json.loads(SPECS.read_text())
    results=[]
    metadata={
        'status':'current_engine_timestamp_corrected_one_factor_screen',
        'selection_policy':'All 50 stored one-factor configurations are reported. No later-period selection is performed.',
        'source':{'path':str(TAPE),'sha256':hashlib.sha256(TAPE.read_bytes()).hexdigest(),'base_rows':len(base),'chart_bars_10m':len(bars),'timestamp_convention':'source 5m close timestamps shifted back 300s to bar opens','start_utc':datetime.fromtimestamp(start,timezone.utc).isoformat(),'end_utc':datetime.fromtimestamp(end,timezone.utc).isoformat()},
        'specs':{'path':str(SPECS),'sha256':hashlib.sha256(SPECS.read_bytes()).hexdigest(),'count':len(specs),'all_tp1_at_least_13':all(float(s.get('tp1_pts',0))>=13 for s in specs)},
        'execution':{'engine':'current /workspace/icarus-engine Evolved PULSE Python port via /workspace/trading_research.py','chart':'10m standard OHLC from source 5m bars','bar_magnifier':'5m OHLC','entry_gap_minutes':240,'commission_usd_per_side':2.5,'slippage_ticks_per_side':2,'tick_size':0.25,'point_value_usd_per_point':20,'split':'train through 2025-09-30 UTC; later from 2025-10-01 UTC'},
        'engine_hashes':{'inputs_py':hashlib.sha256(Path('/workspace/icarus-engine/icarus_engine/strategy/inputs.py').read_bytes()).hexdigest(),'pulse_py':hashlib.sha256(Path('/workspace/icarus-engine/icarus_engine/strategy/pulse.py').read_bytes()).hexdigest(),'runner_py':hashlib.sha256(Path('/workspace/trading_research.py').read_bytes()).hexdigest()},
        'results':[]}
    OUT.write_text(json.dumps(metadata,indent=2,allow_nan=False))
    for n,spec in enumerate(specs,1):
        settings={k:v for k,v in spec.items() if k!='label'}
        settings['min_entry_gap_minutes']=240
        positions,signals=simulate(bars,10,context,settings,min_gap_minutes=240,
            commission_per_side=2.5,slippage_ticks=2,point_value=20.0,mintick=.25,
            base_minutes=5,cme_session=True,base_bars=base,bar_magnifier=True,
            initial_capital=100000.0)
        row={'label':spec.get('label',f'case_{n}'),'settings':settings,'signals':len(signals),
             'full':summarize(positions,start,end,tf_minutes=10),
             'train':summarize(positions,start,min(split,end),tf_minutes=10),
             'later':summarize(positions,max(start,split),end,tf_minutes=10)}
        metadata['results'].append(row)
        OUT.write_text(json.dumps(metadata,indent=2,allow_nan=False))
        m=row['full']; h=row['later']
        print(f"{n:02d}/{len(specs)} {row['label']:<30} full n={m['trades']:3d} WR={m['win_rate']:5.1f}% PF={m['profit_factor'] or 0:5.2f} net={m['net']:8.0f} | later WR={h['win_rate']:5.1f}% PF={h['profit_factor'] or 0:5.2f} net={h['net']:8.0f}",flush=True)
    print('saved',len(metadata['results']),'cases to',OUT,flush=True)

if __name__=='__main__':main()
