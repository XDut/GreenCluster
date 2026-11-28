"""Deterministic, reservation-based GPU scheduling with piecewise carbon forecasts."""
from dataclasses import dataclass, asdict
from math import ceil, isfinite
from typing import Mapping

EPS = 1e-9
POLICIES = ('fifo', 'fastest', 'cheapest', 'energy', 'carbon', 'greencluster')

@dataclass(frozen=True)
class GPU:
    id: str
    kind: str
    memory_gb: float
    speed: float
    power_w: float
    hourly_usd: float
    region: str

@dataclass(frozen=True)
class Job:
    id: str
    arrival: float  # hours from trace start
    deadline: float
    work: float  # hours on reference GPU
    memory_gb: float
    workload: str = 'training'
    power_factor: float = 1.0
    max_cost_usd: float | None = None
    max_carbon_g: float | None = None
    profiles: dict | None = None  # device kind -> runtime_hours, power_w

@dataclass(frozen=True)
class Placement:
    job_id: str
    gpu_id: str
    start: float
    end: float
    energy_kwh: float
    forecast_carbon_g: float
    actual_carbon_g: float
    cost_usd: float
    arrival: float
    deadline: float
    workload: str
    carbon_budget_g: float | None = None

@dataclass(frozen=True)
class CarbonTrace:
    forecast: Mapping[str, list[float]]
    actual: Mapping[str, list[float]]
    step_hours: float = 1.0

    def __post_init__(self):
        if not isfinite(self.step_hours) or self.step_hours <= 0:
            raise ValueError('step_hours must be positive')
        if self.forecast.keys() != self.actual.keys() or not self.forecast:
            raise ValueError('forecast and actual regions must match')
        for region in self.forecast:
            a, b = self.forecast[region], self.actual[region]
            if not a or len(a) != len(b) or any(not isfinite(v) or v < 0 for v in (*a, *b)):
                raise ValueError(f'invalid carbon trace for {region}')

    def horizon(self, region):
        return len(self.forecast[region]) * self.step_hours

    def integrate(self, region, start, end, power_kw, *, actual=False):
        """Integrate constant device power against piecewise-constant gCO2e/kWh."""
        if start < 0 or end < start or end > self.horizon(region) + EPS:
            raise ValueError('execution outside carbon trace')
        values = (self.actual if actual else self.forecast)[region]
        first = int(start / self.step_hours)
        last = min(len(values), ceil(end / self.step_hours))
        return power_kw * sum(values[i] * max(0., min(end, (i+1)*self.step_hours) - max(start, i*self.step_hours)) for i in range(first, last))

    def boundaries(self, region, earliest, latest, duration):
        # The derivative of interval-integrated carbon changes when either endpoint
        # crosses a trace boundary. Include both kinds of breakpoints.
        for i in range(ceil(earliest/self.step_hours), min(len(self.forecast[region]), ceil((latest+duration)/self.step_hours))+1):
            t = i * self.step_hours
            for start in (t, t-duration):
                if earliest <= start <= latest:
                    yield start

@dataclass(frozen=True)
class Weights:
    time: float = .25
    energy: float = .20
    carbon: float = .35
    cost: float = .20

    def __post_init__(self):
        vals = tuple(asdict(self).values())
        if any(not isfinite(x) or x < 0 for x in vals) or sum(vals) <= 0:
            raise ValueError('weights must be nonnegative and not all zero')


def predict(job, gpu):
    if job.profiles and gpu.kind in job.profiles:
        p = job.profiles[gpu.kind]
        return float(p['runtime_hours']), float(p['power_w'])
    return job.work / gpu.speed, gpu.power_w * job.power_factor


def validate(gpus, jobs, trace):
    if not gpus or len({g.id for g in gpus}) != len(gpus):
        raise ValueError('GPU IDs must be unique and cluster nonempty')
    if len({j.id for j in jobs}) != len(jobs):
        raise ValueError('job IDs must be unique')
    for g in gpus:
        if g.region not in trace.forecast or any(not isfinite(v) or v <= 0 for v in (g.speed, g.memory_gb, g.power_w)) or not isfinite(g.hourly_usd) or g.hourly_usd < 0:
            raise ValueError(f'invalid GPU {g.id}')
    for j in jobs:
        if any(not isfinite(v) for v in (j.arrival,j.deadline,j.work,j.memory_gb,j.power_factor)) or j.arrival < 0 or j.deadline <= j.arrival or min(j.work,j.memory_gb,j.power_factor) <= 0:
            raise ValueError(f'invalid job {j.id}')
        if any(v is not None and (not isfinite(v) or v < 0) for v in (j.max_cost_usd,j.max_carbon_g)):
            raise ValueError(f'invalid job budget {j.id}')
        for g in gpus:
            if any(not isfinite(x) or x <= 0 for x in predict(j,g)):
                raise ValueError(f'invalid profile for {j.id}/{g.id}')


def gaps(reservations, start, end):
    cursor = start
    for p in sorted(reservations, key=lambda p:p.start):
        if p.end <= cursor: continue
        if p.start >= end: break
        if p.start > cursor: yield cursor, min(p.start,end)
        cursor = max(cursor,p.end)
    if cursor < end: yield cursor,end


def candidates(job, gpus, trace, reservations):
    for gpu in gpus:
        if gpu.memory_gb < job.memory_gb: continue
        duration, power_w = predict(job,gpu)
        energy = duration*power_w/1000
        cost = duration*gpu.hourly_usd  # assumed all-in active compute rate
        if job.max_cost_usd is not None and cost > job.max_cost_usd + EPS: continue
        horizon = min(job.deadline,trace.horizon(gpu.region))
        for lo,hi in gaps(reservations[gpu.id],job.arrival,horizon):
            latest = hi-duration
            if latest < lo-EPS: continue
            latest = max(lo,latest)
            starts = {lo,latest,*trace.boundaries(gpu.region,lo,latest,duration)}
            # Add exact intersections with carbon budget where a piecewise-linear
            # emission curve crosses the limit, so feasible early starts aren't missed.
            if job.max_carbon_g is not None:
                ordered=sorted(starts)
                for a,b in zip(ordered,ordered[1:]):
                    ca=trace.integrate(gpu.region,a,a+duration,power_w/1000)
                    cb=trace.integrate(gpu.region,b,b+duration,power_w/1000)
                    if (ca-job.max_carbon_g)*(cb-job.max_carbon_g)<0:
                        starts.add(a+(b-a)*(job.max_carbon_g-ca)/(cb-ca))
            for start in sorted(starts):
                end = start+duration
                forecast=trace.integrate(gpu.region,start,end,power_w/1000)
                if job.max_carbon_g is not None and forecast > job.max_carbon_g+EPS: continue
                # Actual emissions are evaluated AFTER selection, never used to choose.
                yield Placement(job.id,gpu.id,start,end,energy,forecast,0.,cost,job.arrival,job.deadline,job.workload,job.max_carbon_g)


def choose(options, policy, weights):
    if policy == 'fifo': return min(options,key=lambda p:(p.start,p.gpu_id,p.end))
    keys={'fastest':lambda p:p.end,'cheapest':lambda p:p.cost_usd,'energy':lambda p:p.energy_kwh,'carbon':lambda p:p.forecast_carbon_g}
    if policy in keys: return min(options,key=lambda p:(keys[policy](p),p.end,p.gpu_id,p.start))
    if policy != 'greencluster': raise ValueError(f'unknown policy {policy}')
    def vector(p): return (p.end-p.arrival,p.energy_kwh,p.forecast_carbon_g,p.cost_usd)
    vectors=[vector(p) for p in options]
    # Scales fixed for this decision; each objective in [0,1] (zero if constant).
    lo=[min(v[i] for v in vectors) for i in range(4)]
    hi=[max(v[i] for v in vectors) for i in range(4)]
    w=tuple(asdict(weights).values())
    def score(p):
        return sum(w[i]*(v-lo[i])/(hi[i]-lo[i]) for i,v in enumerate(vector(p)) if hi[i]-lo[i]>EPS)
    return min(options,key=lambda p:(score(p),p.end,p.gpu_id,p.start))


def schedule(gpus, jobs, trace, policy='greencluster', weights=Weights()):
    if policy not in POLICIES: raise ValueError(f'unknown policy {policy}')
    validate(gpus,jobs,trace)
    reservations={g.id:[] for g in gpus}; placed=[]; rejected=[]
    by_id={g.id:g for g in gpus}
    for job in sorted(jobs,key=lambda j:(j.arrival,j.id)):
        options=list(candidates(job,gpus,trace,reservations))
        if not options:
            rejected.append({'job_id':job.id,'reason':'no feasible reservation under memory, deadline, forecast or budget constraints'})
            continue
        p=choose(options,policy,weights)
        from dataclasses import replace
        actual=trace.integrate(by_id[p.gpu_id].region,p.start,p.end,p.energy_kwh/(p.end-p.start),actual=True)
        p=replace(p,actual_carbon_g=actual)
        reservations[p.gpu_id].append(p); placed.append(p)
    return placed,rejected


def metrics(placed,rejected,gpus, horizon):
    n=len(placed); total=n+len(rejected)
    return {'submitted':total,'completed':n,'rejected':len(rejected),'completion_rate':n/total if total else 0.,
            'energy_kwh':sum(p.energy_kwh for p in placed),'actual_carbon_g':sum(p.actual_carbon_g for p in placed),
            'forecast_carbon_g':sum(p.forecast_carbon_g for p in placed),'cost_usd':sum(p.cost_usd for p in placed),
            'mean_completion_hours':sum(p.end-p.arrival for p in placed)/n if n else None,
            'mean_wait_hours':sum(p.start-p.arrival for p in placed)/n if n else None,
            'gpu_occupancy':sum(p.end-p.start for p in placed)/(len(gpus)*horizon),
            'actual_carbon_budget_violations':sum(p.carbon_budget_g is not None and p.actual_carbon_g>p.carbon_budget_g+EPS for p in placed),
            'carbon_g_per_completed_job':sum(p.actual_carbon_g for p in placed)/n if n else None}
