"""CLI for cognitive societies, including Ollama, snapshot resume, and replay."""
import argparse
from dataclasses import asdict,replace
import json
from pathlib import Path
from .engine import Config
from .cognition import CognitionConfig,CognitiveWorld
from .cognition_io import create_world,archive,verify,cognitive_branches,import_life
from .cognition_provider import OllamaProvider,ReplayProvider

def read(path):return json.loads(Path(path).read_text())

def main():
    p=argparse.ArgumentParser(description="Vivarium cognition and social research")
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("run","branches","import-life"):
        s=sub.add_parser(name);s.add_argument("config")
        s.add_argument("--cognition",required=True)
        if name!="branches":
            s.add_argument("--out");s.add_argument("--until",type=int);s.add_argument("--replay")
        if name=="import-life":s.add_argument("--life-save",required=True)
    s=sub.add_parser("resume");s.add_argument("snapshot");s.add_argument("--out");s.add_argument("--until",type=int)
    g=s.add_mutually_exclusive_group();g.add_argument("--replay");g.add_argument("--live",action="store_true")
    s=sub.add_parser("verify");s.add_argument("run_directory")
    a=p.parse_args()
    if a.command=="verify":result=verify(a.run_directory)
    elif a.command=="resume":
        snap=read(a.snapshot);c=CognitionConfig(**snap["payload"]["cognition"])
        provider=ReplayProvider(read(a.replay)) if a.replay else OllamaProvider(c.model,c.timeout) if a.live else None
        w=CognitiveWorld.restore(snap,provider);w.run(a.until)
        result=archive(w,a.out) if a.out else w.report()
    else:
        config=Config(**read(a.config));cog=CognitionConfig(**read(a.cognition))
        if a.command=="branches":result=cognitive_branches(config,cog)
        else:
            if a.command=="import-life":
                replay=read(a.replay) if a.replay else None
                provider=ReplayProvider(replay) if replay is not None else OllamaProvider(cog.model,cog.timeout) if cog.mode=="ollama" else None
                w=import_life(a.life_save,config,cog,provider)
            else:w=create_world(config,cog,read(a.replay) if a.replay else None)
            w.run(a.until);result=archive(w,a.out) if a.out else w.report()
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=="__main__":main()
