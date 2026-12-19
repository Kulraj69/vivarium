"""Versioned cognition runs, explicit replay, and one-way import of life-save traits."""
from collections import Counter
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
import json
import platform
import numpy as np
from .engine import Config,canonical,digest
from .cognition import CognitionConfig,CognitiveWorld
from .cognition_provider import OllamaProvider,ReplayProvider
from .experiments import code_hash

def create_world(config,cognition,records=None):
    provider=ReplayProvider(records) if records is not None else (
        OllamaProvider(cognition.model,cognition.timeout) if cognition.mode=="ollama" else None)
    return CognitiveWorld(config,cognition,provider)

def import_life(path,config,cognition,provider=None):
    """Map original synthetic IDs/skills/goal categories, not money or raw conversation."""
    raw=Path(path).read_bytes(); old=json.loads(raw)
    agents=old.get("agents")
    if old.get("version")!=1 or not isinstance(agents,list) or len(agents)!=config.population or config.districts!=1:
        raise ValueError("life save v1 must match config population and one district")
    w=CognitiveWorld(config,cognition,provider)
    mapping={"heal":"cooperate","teach":"cooperate","study":"learn","explore":"learn",
             "farm":"survive","fish":"survive","forage":"survive","water":"survive","build":"career","craft":"career"}
    source_ids=[]
    for i,a in enumerate(agents):
        sid=a.get("id")
        if type(sid) is not int or sid in source_ids: raise ValueError("invalid synthetic source ID")
        source_ids.append(sid)
        skills=a.get("skills",{})
        if not isinstance(skills,dict): raise ValueError("invalid source skills")
        maximum=max([max(0,min(80,v)) for v in skills.values() if type(v) is int],default=0)
        w.skill[i]=maximum//4
        goal=mapping.get(a.get("goal"),"career")
        w.states[i]["goal"]=goal
        # Import event type counts only; no names, messages or free text.
        counts=Counter(x.get("type") for x in a.get("mem",[]) if isinstance(x,dict) and x.get("type") in ("Resources","Life","Skills","Social","Goals","Learning"))
        w.states[i]["memory"].append({"day":0,"goal":goal,"peer":None,"importance":3,
            "source":"life_import","event_counts":dict(counts),"legacy_skill":int(w.skill[i]),
            "reason":"Imported synthetic life-save categories, not monetary state."})
    w.job[:]=-1;w._initialize_jobs();w.check()
    w.source={"schema":"vivarium.cognition.life-import.v1","source_sha256":sha256(raw).hexdigest(),
              "source_ids":source_ids,"population":len(agents),"mapping":"one source agent to one household; max integer skill divided by 4, capped at 20; goal category and known memory type counts; no raw texts/names; economy independently seeded"}
    return w

def archive(world,directory):
    path=Path(directory);path.mkdir(parents=True,exist_ok=False)
    files={}
    for name,obj in (("snapshot.json",world.snapshot()),("report.json",world.report()),("transcript.json",world.transcript)):
        data=canonical(obj)+b"\n";(path/name).write_bytes(data);files[name]=sha256(data).hexdigest()
    manifest={"schema":"vivarium.cognition.run.v1","synthetic":True,"files":files,
              "snapshot_sha256":world.snapshot()["sha256"],"code_sha256":code_hash(),
              "numpy":np.__version__,"python":platform.python_version(),
              "scenario":asdict(world.config),"cognition":asdict(world.cognition)}
    (path/"manifest.json").write_bytes(canonical(manifest)+b"\n")
    return manifest

def verify(directory):
    p=Path(directory);m=json.loads((p/"manifest.json").read_text())
    if m["schema"]!="vivarium.cognition.run.v1" or set(m["files"])!={"snapshot.json","report.json","transcript.json"}:
        raise ValueError("invalid manifest")
    for name,h in m["files"].items():
        if sha256((p/name).read_bytes()).hexdigest()!=h: raise ValueError("checksum mismatch "+name)
    snap=json.loads((p/"snapshot.json").read_text())
    tx=json.loads((p/"transcript.json").read_text())
    w=CognitiveWorld.restore(snap,ReplayProvider(tx) if snap["payload"]["cognition"]["mode"]=="ollama" else None)
    if w.snapshot()["sha256"]!=m["snapshot_sha256"] or tx!=w.transcript: raise ValueError("manifest state mismatch")
    return m

def cognitive_branches(config,cognition):
    """Offline matched branches. Live model runs are separate explicit experiments."""
    if cognition.mode!="offline": raise ValueError("matched branch command is offline; record/replay separate model experiments")
    out={}
    for name,c in (("baseline",replace(config,shock="none")),("shock",replace(config,support_daily=0)),("support",config)):
        w=create_world(c,cognition);w.run()
        out[name]={"history":w.history,"cognitive_history":w.cognitive_history,"snapshot_sha256":w.snapshot()["sha256"],
                   "social_events":len(w.social_events)}
    return {"schema":"vivarium.cognition.branches.v1","synthetic":True,"branches":out,
            "avoided_household_days":out["shock"]["history"][-1]["household_days_short"]-out["support"]["history"][-1]["household_days_short"]}
