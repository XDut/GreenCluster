"""Optional real-device power sampling using nvidia-smi (no third-party dependency)."""
import csv, json, subprocess, time, shutil
from pathlib import Path


def sample(gpu):
    result=subprocess.run(['nvidia-smi','-i',str(gpu),'--query-gpu=power.draw,memory.used,utilization.gpu','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True,timeout=10)
    rows=list(csv.reader(result.stdout.splitlines()))
    if len(rows)!=1: raise RuntimeError('select exactly one NVIDIA GPU')
    return dict(zip(('power_w','memory_mib','utilization_pct'),map(float,rows[0])))


def integrate_samples(samples):
    return sum((b['seconds']-a['seconds'])*(a['power_w']+b['power_w'])/2 for a,b in zip(samples,samples[1:]))/3_600_000


def profile(command,gpu='0',interval=.5,output='profile.json'):
    if not command or interval<=0: raise ValueError('command and positive interval required')
    if not shutil.which('nvidia-smi'): raise RuntimeError('nvidia-smi not available; run on a supported NVIDIA host')
    baseline=sample(gpu)  # verify before starting workload
    start=time.monotonic(); samples=[{'seconds':0.,**baseline}]
    process=subprocess.Popen(command)
    try:
        while process.poll() is None:
            try: process.wait(timeout=interval)
            except subprocess.TimeoutExpired: pass
            reading=sample(gpu)
            samples.append({'seconds':time.monotonic()-start,**reading})
        if len(samples)==1:
            reading=sample(gpu); samples.append({'seconds':time.monotonic()-start,**reading})
    except BaseException:
        if process.poll() is None:
            process.terminate()
            try: process.wait(timeout=5)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
        raise
    duration=samples[-1]['seconds']; energy=integrate_samples(samples)
    result={'source':'measured NVIDIA device telemetry','gpu':gpu,'command':command,'exit_code':process.returncode,'sampling_window_seconds':duration,'energy_kwh':energy,'mean_power_w':energy*3_600_000/duration if duration else None,'peak_memory_mib':max(s['memory_mib'] for s in samples),'samples':samples,'limitations':'Device-wide sampled power, including idle and unrelated activity; excludes CPU, cooling and other devices. Sampling window approximates workload duration and includes measurement overhead.'}
    Path(output).write_text(json.dumps(result,indent=2)+'\n')
    return result
