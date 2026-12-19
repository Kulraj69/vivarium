"""Run provenance, legacy migration and conditional ensemble projection."""
from pathlib import Path
from dataclasses import asdict,replace
from hashlib import sha256
import json
import math
import platform
from .engine import canonical,digest
from .experiments import code_hash
from .rehoboam import Civilization,RehoboamConfig,forecast,futures,RAW,GOODS
from .cognition_provider import OllamaProvider,ReplayProvider

def create(config,records=None):
    provider=ReplayProvider(records) if records is not None else OllamaProvider(config.model,config.timeout) if config.model_mode=="ollama" else None
    return Civilization(config,provider)

def import_life(path,config,records=None):
    raw=Path(path).read_bytes();old=json.loads(raw)
    if old.get("version")!=1 or not isinstance(old.get("agents"),list) or len(old["agents"])!=config.population:
        raise ValueError("life-save version/population mismatch")
    w=create(config,records);ids=[];mapping={"heal":"cooperate","teach":"cooperate","study":"learn","explore":"learn","farm":"survive","fish":"survive","water":"survive","forage":"survive"}
    for i,previous in enumerate(old["agents"]):
        a=w.agents[str(i)];sid=previous["id"]
        if type(sid) is not int or sid in ids:raise ValueError("invalid source ID")
        ids.append(sid);skills=previous.get("skills",{})
        a["skill"]=min(30,max(0,max((x for x in skills.values() if type(x) is int),default=0)//4))
        for k in ("health","energy"):
            value=previous.get(k,100)
            if isinstance(value,(int,float)) and math.isfinite(value):a[k]=max(0,min(100,int(value)))
        a["goal"]=mapping.get(previous.get("goal"),"career")
        a["legacy_generation"]=previous.get("gen");a["legacy_id"]=sid
        a["memory"].append({"day":0,"goal":a["goal"],"peer":None,"importance":3,"reason":"Imported legacy synthetic traits; epoch age and family graph reinitialized."})
    resources={}
    for k in RAW:
        v=old.get(k,0)
        if type(v) not in (int,float) or not math.isfinite(v) or v<0 or v>10**6:raise ValueError("invalid legacy resource")
        total=int(v);resources[k]=total
        for j,d in enumerate(w.districts.values()):
            quantity=total//config.districts+int(j<total%config.districts)
            d["stock"][k]=quantity;d["capacity"][k]=max(d["capacity"][k],quantity)
    w.initial_goods=w.resource_totals();w.check()
    w.source={"schema":"rehoboam.life-migration.v1","sha256":sha256(raw).hexdigest(),"legacy_ids":ids,"raw_ecology_import":resources,
              "mapping":"One resident per household; raw food/water/wood totals truncated to integer goods and distributed across districts; capacities expanded if necessary. Firm stocks and money seeded separately. Skills, health, energy and goals mapped; epoch ages and family links start anew; original legacy generation stored as metadata. No raw memory text or names."}
    return w

def ensemble(config,seeds=5):
    if config.model_mode!="offline" or type(seeds) is not int or not 2<=seeds<=30 or config.seed+seeds>2**32:raise ValueError("ensemble bounds")
    rows=[]
    for seed in range(config.seed,config.seed+seeds):
        r=futures(replace(config,seed=seed))
        row={"seed":seed,"avoided_shortfall_epochs":r["avoided_shortfall_epochs"]}
        for name,b in r["branches"].items():
            row[name]={"population":b["final"]["population"],"max_generation":b["final"]["max_generation"],
                       "shortfall_epochs":sum(x["shortfall"] for x in b["history"]),"mean_health":b["final"]["mean_health"]}
        rows.append(row)
    def interval(values):
        a=sorted(values);return {"p10":a[math.floor((len(a)-1)*.1)],"p50":a[math.floor((len(a)-1)*.5)],"p90":a[math.ceil((len(a)-1)*.9)]}
    return {"schema":"rehoboam.ensemble.v1","synthetic":True,"seeds":seeds,"config":asdict(config),
            "avoided_shortfall_epochs":interval([r["avoided_shortfall_epochs"] for r in rows]),
            "population":{name:interval([r[name]["population"] for r in rows]) for name in ("baseline","shock","response")},
            "rows":rows}

def write_run(world,directory):
    path=Path(directory);path.mkdir(parents=True,exist_ok=False)
    files={}
    for name,obj in (("snapshot.json",world.snapshot()),("history.json",world.history),("events.json",world.events),("transcript.json",world.transcript)):
        b=canonical(obj)+b"\n";(path/name).write_bytes(b);files[name]=sha256(b).hexdigest()
    manifest={"schema":"rehoboam.run.v1","synthetic":True,"config":asdict(world.cfg),"snapshot_sha256":world.snapshot()["sha256"],
              "code_sha256":code_hash(),"python":platform.python_version(),"files":files}
    (path/"manifest.json").write_bytes(canonical(manifest)+b"\n");return manifest

def verify(directory):
    p=Path(directory);m=json.loads((p/"manifest.json").read_text())
    if m.get("schema")!="rehoboam.run.v1" or set(m["files"])!={"snapshot.json","history.json","events.json","transcript.json"}:raise ValueError("manifest schema")
    for n,h in m["files"].items():
        if sha256((p/n).read_bytes()).hexdigest()!=h:raise ValueError("checksum "+n)
    snapshot=json.loads((p/"snapshot.json").read_text());records=json.loads((p/"transcript.json").read_text())
    w=Civilization.restore(snapshot,ReplayProvider(records) if m["config"]["model_mode"]=="ollama" else None)
    if w.snapshot()["sha256"]!=m["snapshot_sha256"] or asdict(w.cfg)!=m["config"] or records!=w.transcript or w.events!=json.loads((p/"events.json").read_text()) or w.history!=json.loads((p/"history.json").read_text()):raise ValueError("archive consistency")
    return m
