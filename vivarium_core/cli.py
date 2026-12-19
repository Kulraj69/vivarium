import argparse
from dataclasses import asdict
import json
from pathlib import Path
from .engine import Config, World, digest, run_branches
from .experiments import write_run, verify_run, run_sweep, source_manifest

def read(path):
    return json.loads(Path(path).read_text())

def main():
    p=argparse.ArgumentParser(description="Vivarium Core synthetic economy")
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("run","sweep","mesa"):
        s=sub.add_parser(name); s.add_argument("config",type=Path)
        if name=="run": s.add_argument("--out",type=Path)
        elif name=="sweep": s.add_argument("--seeds",type=int,default=20)
    s=sub.add_parser("verify"); s.add_argument("directory",type=Path)
    s=sub.add_parser("bridge"); s.add_argument("source",type=Path); s.add_argument("--multiplier",type=int,default=1)
    s=sub.add_parser("resume"); s.add_argument("snapshot",type=Path); s.add_argument("--until",type=int)
    a=p.parse_args()
    if a.command=="verify": result=verify_run(a.directory)
    elif a.command=="bridge": result=source_manifest(a.source,a.multiplier)
    elif a.command=="resume":
        w=World.restore(read(a.snapshot)); w.run(a.until); result=w.snapshot()
    else:
        c=Config(**read(a.config))
        if a.command=="run": result=write_run(c,a.out) if a.out else run_branches(c)
        elif a.command=="sweep": result=run_sweep(c,a.seeds)
        else:
            from .mesa_adapter import VivariumMesaModel
            m=VivariumMesaModel(c)
            while m.running: m.step()
            result=m.datacollector.get_model_vars_dataframe().to_dict(orient="records")
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=="__main__": main()
