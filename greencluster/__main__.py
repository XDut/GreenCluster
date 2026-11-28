import argparse,json,sys
from pathlib import Path
from dataclasses import asdict
from .core import POLICIES, Weights, schedule, metrics
from .scenario import synthetic, save, load
from .benchmark import run
from .telemetry import profile


def main(argv=None):
    p=argparse.ArgumentParser(prog='greencluster',description='Carbon- and cost-aware GPU reservation scheduler')
    sub=p.add_subparsers(dest='action',required=True)
    s=sub.add_parser('generate'); s.add_argument('--out',required=True); s.add_argument('--seed',type=int,default=42); s.add_argument('--jobs',type=int,default=100); s.add_argument('--forecast-error',type=float,default=.15)
    s=sub.add_parser('schedule'); s.add_argument('scenario'); s.add_argument('--policy',choices=POLICIES,default='greencluster'); s.add_argument('--out'); s.add_argument('--weights',type=float,nargs=4,default=[.25,.20,.35,.20],metavar=('TIME','ENERGY','CARBON','COST'))
    s=sub.add_parser('benchmark'); s.add_argument('--out',default='reports/benchmark'); s.add_argument('--seeds',type=int,nargs='+',default=[42,43,44,45,46]); s.add_argument('--jobs',type=int,default=100); s.add_argument('--forecast-error',type=float,default=.15); s.add_argument('--weights',type=float,nargs=4,default=[.25,.20,.35,.20],metavar=('TIME','ENERGY','CARBON','COST'))
    s=sub.add_parser('profile'); s.add_argument('--gpu',default='0'); s.add_argument('--interval',type=float,default=.5); s.add_argument('--out',default='profile.json'); s.add_argument('command',nargs=argparse.REMAINDER)
    a=p.parse_args(argv)
    try:
        if a.action=='generate':
            save(a.out,*synthetic(a.seed,a.jobs,a.forecast_error)); print(a.out)
        elif a.action=='schedule':
            g,j,t=load(a.scenario); placed,rejected=schedule(g,j,t,a.policy,Weights(*a.weights)); result={'source':'model-based schedule, not executed workloads','policy':a.policy,'metrics':metrics(placed,rejected,g,max(t.horizon(x.region) for x in g)),'placements':[asdict(x) for x in placed],'rejected':rejected}
            text=json.dumps(result,indent=2)+'\n'
            if a.out: Path(a.out).write_text(text); print(a.out)
            else: print(text,end='')
        elif a.action=='benchmark':
            result=run(a.out,a.seeds,a.jobs,a.forecast_error,Weights(*a.weights)); print(Path(a.out)/'README.md')
        else:
            command=a.command[1:] if a.command and a.command[0]=='--' else a.command
            result=profile(command,a.gpu,a.interval,a.out); print(a.out); return result['exit_code']
    except (ValueError,RuntimeError,OSError,KeyError) as e:
        p.exit(2,f'error: {e}\n')
    return 0

if __name__=='__main__': sys.exit(main())
