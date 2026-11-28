"""Synthetic, reproducible traces; no claimed physical GPU measurements."""
import json, math, random
from dataclasses import asdict
from pathlib import Path
from .core import GPU, Job, CarbonTrace


def synthetic(seed=42, count=100, forecast_error=.15):
    if count < 0 or forecast_error < 0: raise ValueError('invalid scenario parameters')
    rng=random.Random(seed)
    gpus=[GPU('west-0','fast',80,2.5,520,2.4,'west'),GPU('west-1','efficient',48,1.6,240,1.4,'west'),GPU('east-0','fast',80,2.5,520,2.1,'east'),GPU('east-1','budget',24,1.,170,.8,'east'),GPU('east-2','efficient',48,1.6,240,1.2,'east'),GPU('west-2','budget',24,1.,170,.9,'west')]
    actual={r:[round(max(30,base+amp*math.cos(2*math.pi*(h-phase)/24)+rng.gauss(0,18)),2) for h in range(72)] for r,base,amp,phase in [('west',350,230,3),('east',480,140,14)]}
    forecast={r:[round(max(0,x*(1+rng.gauss(0,forecast_error))),2) for x in vals] for r,vals in actual.items()}
    jobs=[]
    for i in range(count):
        arrival=round(rng.uniform(0,48),3)
        workload=rng.choices(['training','finetune','batch_inference'],[.4,.35,.25])[0]
        work=rng.uniform(.7,4.8) if workload=='training' else rng.uniform(.2,2.2)
        slack=rng.uniform(3,15) if workload!='batch_inference' else rng.uniform(1,5)
        memory=rng.choice([12,20,32,45,65]) if workload=='training' else rng.choice([8,16,24,32])
        jobs.append(Job(f'job-{i:04}',arrival,min(72,arrival+slack),round(work,3),memory,workload,{'training':1.,'finetune':.85,'batch_inference':.65}[workload]))
    return gpus,jobs,CarbonTrace(forecast,actual)


def save(path,gpus,jobs,trace):
    Path(path).write_text(json.dumps({'gpus':[asdict(g) for g in gpus],'jobs':[asdict(j) for j in jobs],'carbon':asdict(trace)},indent=2)+'\n')


def load(path):
    data=json.loads(Path(path).read_text())
    return [GPU(**g) for g in data['gpus']],[Job(**j) for j in data['jobs']],CarbonTrace(**data['carbon'])
