"""Immutable experiment output and reproducibility tools."""
import csv
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import platform
import statistics
import time
import numpy as np
from . import __version__
from .engine import Config, World, branch_worlds, canonical, digest, run_branches

def code_hash():
    root=Path(__file__).parent
    return digest({p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob("*.py"))})

def write_run(config, directory):
    path=Path(directory)
    # A failed or partial run is left visible without a manifest; cannot overwrite.
    path.mkdir(parents=True, exist_ok=False)
    files={}
    def write(name,obj):
        data=canonical(obj)+b"\n"
        (path/name).write_bytes(data)
        files[name]=sha256(data).hexdigest()
    write("config.json",asdict(config))
    summary={}
    for name,w in branch_worlds(config):
        write(name+".snapshot.json",w.snapshot())
        summary[name]=w.history[-1]
    write("summary.json",{"synthetic":True,"branches":summary,"avoided_household_days":
        summary["shock"]["household_days_short"]-summary["support"]["household_days_short"]})
    manifest={"schema":"vivarium.core.run.v1","version":__version__,"run_id":digest([asdict(config),code_hash(),np.__version__,platform.python_version()]),
              "code_sha256":code_hash(),"python":platform.python_version(),"numpy":np.__version__,"files":files,
              "synthetic":True}
    (path/"manifest.json").write_bytes(canonical(manifest)+b"\n")
    return manifest

def verify_run(directory):
    path=Path(directory)
    m=json.loads((path/"manifest.json").read_text())
    expected={"config.json","summary.json","baseline.snapshot.json","shock.snapshot.json","support.snapshot.json"}
    if m["schema"]!="vivarium.core.run.v1" or set(m["files"])!=expected:
        raise ValueError("unexpected manifest contents")
    for name,hash_ in m["files"].items():
        if sha256((path/name).read_bytes()).hexdigest()!=hash_:
            raise ValueError("checksum mismatch: "+name)
    for arm in ("baseline","shock","support"):
        World.restore(json.loads((path/(arm+".snapshot.json")).read_text()))
    return m

def run_sweep(config, seeds=20):
    if not 1<=seeds<=200 or config.seed+seeds>2**32: raise ValueError("seed count out of range")
    rows=[]
    for seed in range(config.seed,config.seed+seeds):
        r=run_branches(replace(config,seed=seed))
        f={k:v["final"] for k,v in r["branches"].items()}
        rows.append({"seed":seed,"baseline_short_days":f["baseline"]["household_days_short"],
                     "shock_short_days":f["shock"]["household_days_short"],"support_short_days":f["support"]["household_days_short"],
                     "avoided_household_days":r["avoided_household_days"],"support_cost":f["support"]["support_paid"],
                     "worst_district_day_final":max(f["shock"]["district_shortfalls"])})
    delta=[row["avoided_household_days"] for row in rows]
    return {"synthetic":True,"seeds":seeds,"median_avoided":statistics.median(delta),
            "p10":float(np.quantile(delta,.1)),"p90":float(np.quantile(delta,.9)),"rows":rows}

def source_manifest(path, multiplier=1):
    """One-way bridge: aggregate an existing life save; do not mutate or copy agent traces."""
    if type(multiplier) is not int or multiplier<1: raise ValueError("positive integer multiplier required")
    raw=Path(path).read_bytes(); data=json.loads(raw)
    if data.get("version")!=1 or not isinstance(data.get("agents"),list):
        raise ValueError("expected Vivarium life save v1")
    count=len(data["agents"])
    if not 1<=count*multiplier<=100_000: raise ValueError("unsupported population")
    resources={k:data[k] for k in ("food","wood","water","stone","herbs","fiber","tools","medicine") if isinstance(data.get(k),(int,float))}
    cfg=Config(population=count*multiplier,districts=1,seed=int(data["originalSeed"])%(2**32))
    return {"schema":"vivarium.core.life-bridge.v1","source_sha256":sha256(raw).hexdigest(),
            "source_version":1,"source_population":count,"population_multiplier":multiplier,
            "source_resource_totals":resources,"unit_conversion":"source resource totals retained as context only; core inventory and credits independently seeded",
            "config":asdict(cfg),"synthetic":True}
