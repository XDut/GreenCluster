"""Repeat paired policy comparisons and export raw results and a static dashboard."""
import csv, json, html, statistics
from pathlib import Path
from dataclasses import asdict
from .core import POLICIES, schedule, metrics, Weights
from .scenario import synthetic


def run(out, seeds, count=100, forecast_error=.15, weights=Weights()):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    rows=[]; detail=[]
    for seed in seeds:
        gpus,jobs,trace=synthetic(seed,count,forecast_error)
        for policy in POLICIES:
            placed,rejected=schedule(gpus,jobs,trace,policy,weights)
            row={'seed':seed,'policy':policy,**metrics(placed,rejected,gpus,max(trace.horizon(g.region) for g in gpus))}
            rows.append(row)
            detail.append({'seed':seed,'policy':policy,'placements':[asdict(p) for p in placed],'rejected':rejected})
    if not rows: raise ValueError('at least one seed required')
    with (out/'runs.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    (out/'placements.json').write_text(json.dumps(detail,indent=2)+'\n')
    summary=[]
    for policy in POLICIES:
        subset=[r for r in rows if r['policy']==policy]
        row={'policy':policy}
        for key in rows[0]:
            if key in ('seed','policy'): continue
            vals=[r[key] for r in subset if r[key] is not None]
            row[key]=statistics.mean(vals) if vals else None
            row[key+'_sd']=statistics.stdev(vals) if len(vals)>1 else None
        summary.append(row)
    meta={'source':'synthetic simulation, not measured hardware','seeds':list(seeds),'jobs_per_seed':count,'forecast_error_sd':forecast_error,'weights':asdict(weights),'summary':summary}
    (out/'summary.json').write_text(json.dumps(meta,indent=2)+'\n')
    cols=['policy','completed','completion_rate','energy_kwh','actual_carbon_g','carbon_g_per_completed_job','cost_usd','mean_completion_hours','gpu_occupancy']
    with (out/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(summary[0])); writer.writeheader(); writer.writerows(summary)
    def fmt(v): return 'n/a' if v is None else f'{v:.3f}' if isinstance(v,(int,float)) else str(v)
    lines=['# GreenCluster benchmark','',f'Synthetic simulation only. Seeds: {list(seeds)}; {count} jobs per seed; forecast noise SD: {forecast_error}. Values are means across seeds.','', '| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |']
    lines += ['| '+' | '.join(fmt(r[c]) for c in cols)+' |' for r in summary]
    lines += ['','Compare completion rates before interpreting total cost or carbon. The policies do not necessarily complete the same jobs. GPU occupancy is reserved GPU-hours divided by available GPU-hours; it is not measured SM utilization. See runs.csv for per-seed metrics and summary.json for standard deviations.']
    (out/'README.md').write_text('\n'.join(lines)+'\n')
    dashboard(out/'dashboard.html',summary,meta)
    return meta


def dashboard(path,rows,meta):
    metrics=[('completion_rate','Completion rate','%'),('actual_carbon_g','Actual trace emissions','kg CO2e'),('carbon_g_per_completed_job','Carbon per completed job','g CO2e'),('cost_usd','Compute cost','USD'),('mean_completion_hours','Mean completion time','hours'),('gpu_occupancy','GPU reservation occupancy','%')]
    blocks=[]
    for key,title,unit in metrics:
        def convert(v): return (v*100 if unit=='%' else v/1000 if unit=='kg CO2e' else v) if v is not None else 0
        top=max((convert(r[key]) for r in rows),default=1) or 1
        bars=[]
        for r in rows:
            v=convert(r[key]); name=html.escape(r['policy']); label=f'{v:.2f}' if r[key] is not None else 'n/a'
            bars.append(f'<div class="barrow"><span>{name}</span><div class="track"><div class="bar {"green" if name=="greencluster" else ""}" style="width:{v/top*100:.2f}%"></div></div><b>{label}</b></div>')
        blocks.append(f'<section><h2>{title} <small>{unit}</small></h2>{"".join(bars)}</section>')
    Path(path).write_text('''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GreenCluster benchmark</title><style>body{background:#f4f7f5;color:#18322c;font:15px system-ui;margin:0}main{max-width:1100px;margin:auto;padding:36px 22px}h1{font-size:40px;margin:0}p{line-height:1.6;color:#50645d}aside{padding:14px;background:#e4ede8;border-radius:9px;margin:20px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}section{background:white;border:1px solid #dce5df;border-radius:12px;padding:18px}h2{font-size:17px;margin:0 0 16px}small{font-weight:400;color:#60716a}.barrow{display:grid;grid-template-columns:80px 1fr 66px;gap:8px;align-items:center;margin:11px 0;font-size:13px}.track{background:#edf1ee;border-radius:4px;overflow:hidden;height:12px}.bar{height:100%;background:#9aaca3}.green{background:#087f68}b{text-align:right;font-variant-numeric:tabular-nums}</style><main><h1>GreenCluster</h1><p>Carbon &amp; cost-aware GPU scheduling · Policy comparison</p>'''+f'<aside><b>Synthetic simulation only.</b> {len(meta["seeds"])} seeds × {meta["jobs_per_seed"]} jobs; forecast error SD {meta["forecast_error_sd"]:.0%}. Values are means across runs, not hardware benchmarks.</aside><div class="grid">'+''.join(blocks)+'</div><p>Compare completion rates before totals; different policies may admit different jobs. Occupancy measures reserved time, not GPU compute utilization. Carbon is evaluated against the simulated realized trace, not measured emissions.</p></main></html>')
