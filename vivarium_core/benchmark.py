"""Run independent processes so peak RSS is not inherited from a previous size."""
import argparse
from dataclasses import asdict
import json
import os
import platform
import resource
import subprocess
import sys
import time
from . import __version__
from .engine import Config, World, digest
from .experiments import code_hash
import numpy as np

def measure(n,days):
    config=Config(population=n,days=days)
    start=time.perf_counter()
    w=World(config); w.run()
    runtime=time.perf_counter()-start
    checksum=digest(w.snapshot())
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1024*1024 if sys.platform=="darwin" else 1024)
    return {"config":asdict(config),"wall_seconds":round(runtime,4),"peak_process_rss_mib":round(peak,2),
            "household_days_per_second":round(n*days/runtime),"snapshot_sha256":checksum,"final":w.history[-1]}

def benchmark(sizes,days):
    rows=[]
    for n in sizes:
        args=[sys.executable,"-m","vivarium_core.benchmark","--worker",str(n),"--days",str(days)]
        rows.append(json.loads(subprocess.check_output(args,text=True)))
    return {"version":__version__,"code_sha256":code_hash(),"numpy":np.__version__,"python":platform.python_version(),
            "platform":platform.platform(),"logical_cpus":os.cpu_count(),"scope":"single world, rule/memory policy, no LLM calls; peak RSS includes snapshot serialization; measured wall time excludes serialization",
            "results":rows}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--days",type=int,default=30);p.add_argument("--sizes",nargs="+",type=int,default=[2400,10000,100000]);p.add_argument("--worker",type=int)
    a=p.parse_args()
    print(json.dumps(measure(a.worker,a.days) if a.worker else benchmark(a.sizes,a.days),indent=2))
