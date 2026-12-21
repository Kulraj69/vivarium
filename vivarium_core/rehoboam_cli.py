"""Main Rehoboam application CLI. World simulation is the Vivarium substrate."""
import argparse,json
from pathlib import Path
from .rehoboam import RehoboamConfig,Civilization,futures,forecast
from .rehoboam_io import create,import_life,ensemble,write_run,verify
from .cognition_provider import ReplayProvider,OllamaProvider
def read(p):return json.loads(Path(p).read_text())
def main():
    p=argparse.ArgumentParser(description="Rehoboam synthetic future observatory")
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("run","forecast","ensemble","import-life"):
        s=sub.add_parser(name);s.add_argument("config")
        if name in ("run","import-life"):s.add_argument("--out");s.add_argument("--until",type=int);s.add_argument("--replay")
        if name in ("forecast","import-life"):s.add_argument("--life-save",required=name=="import-life")
        if name=="forecast":s.add_argument("--frames",action="store_true")
        if name=="ensemble":s.add_argument("--seeds",type=int,default=5)
    s=sub.add_parser("watch", help="watch for shortages and validate a response")
    s.add_argument("config")
    s.add_argument("--draws",type=int,default=5)
    s.add_argument("--checks",type=int,default=10)
    s.add_argument("--horizon",type=int,default=28)
    s.add_argument("--keep-exports", action="store_true", help="exclude the export suspension policy")
    s=sub.add_parser("compare", help="matched policy experiments from one history")
    s.add_argument("config")
    s.add_argument("--draws",type=int,default=5)
    s.add_argument("--life-save")
    s.add_argument("--report",help="write a standalone interactive HTML report")
    s=sub.add_parser("resume");s.add_argument("snapshot");s.add_argument("--out");s.add_argument("--until",type=int)
    group=s.add_mutually_exclusive_group();group.add_argument("--replay");group.add_argument("--live",action="store_true")
    s=sub.add_parser("verify");s.add_argument("directory")
    a=p.parse_args()
    if a.command=="verify":result=verify(a.directory)
    elif a.command=="resume":
        snap=read(a.snapshot);cfg=RehoboamConfig(**snap["payload"]["config"])
        provider=ReplayProvider(read(a.replay)) if a.replay else OllamaProvider(cfg.model,cfg.timeout) if a.live else None
        w=Civilization.restore(snap,provider);w.run(a.until);result=write_run(w,a.out) if a.out else w.snapshot()
    else:
        cfg=RehoboamConfig(**read(a.config))
        if a.command=="watch":
            from .watch import watch
            result=watch(cfg,a.draws,a.checks,a.horizon,keep_exports=a.keep_exports)
        elif a.command=="compare":
            from .projections import compare
            result=compare(cfg,a.draws,import_life(a.life_save,cfg) if a.life_save else None)
            if a.report:
                from .projection_ui import render
                with open(a.report,"x",encoding="utf-8") as output:
                    output.write(render(result, standalone=True))
        elif a.command=="forecast":
            result=forecast(import_life(a.life_save,cfg),a.frames) if a.life_save else futures(cfg,a.frames)
        elif a.command=="ensemble":result=ensemble(cfg,a.seeds)
        else:
            records=read(a.replay) if a.replay else None
            w=import_life(a.life_save,cfg,records) if a.command=="import-life" else create(cfg,records)
            w.run(a.until);result=write_run(w,a.out) if a.out else w.snapshot()
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=="__main__": main()
