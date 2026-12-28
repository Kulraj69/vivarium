"""Immutable research observations, first-seen market forecasts and outcomes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json
from pathlib import Path
import re
from .prediction_markets import (PROVIDERS,discover,detail,normalize,outcome,
                                  utc_now,iso,parse_time,canonical_hash)

MAX_LOCKS=5000
MAX_RESOLUTION_CHECKS=18
ALERT_PP=10
HISTORY_RUNS=36


def read(path,default):
    return json.loads(path.read_text()) if path.exists() else default


def write(path,data,exclusive=False):
    raw=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    path.parent.mkdir(parents=True,exist_ok=True)
    if exclusive:
        with path.open("x") as f: f.write(raw)
    else:
        tmp=path.with_suffix(".tmp")
        tmp.write_text(raw)
        tmp.replace(path)


def ordered(paths):
    return sorted(paths,key=lambda p:tuple(map(int,p.stem.split("-"))))


def same_series(a,b):
    return (a.get("terms_hash") is not None and a["terms_hash"]==b.get("terms_hash") and a["basis"]==b["basis"])


def enrich(rows,snapshots):
    previous={}
    for snap in snapshots:
        for r in snap["markets"]:
            previous.setdefault(r["id"],[]).append(r)
    result=[]
    for r in rows:
        points=[p for p in previous.get(r["id"],[]) if same_series(p,r)
                and parse_time(p["observed_at"])<parse_time(r["observed_at"])]
        last=max(points,key=lambda p:p["observed_at"],default=None)
        delta=None; elapsed=None
        if last:
            elapsed=(parse_time(r["observed_at"])-parse_time(last["observed_at"])).total_seconds()/3600
            if 0<elapsed<=36: delta=round(100*(r["probability"]-last["probability"]),3)
        history=sorted({(p["observed_at"],p["probability"]) for p in points+[r]})
        result.append({**r,"change_pp":delta,"elapsed_hours":round(elapsed,2) if elapsed is not None else None,
                       "alert":delta is not None and abs(delta)>=ALERT_PP,
                       "history":[{"at":a,"p":p} for a,p in history[-HISTORY_RUNS:]]})
    return result


def comparable(rows,registry):
    """Only allow explicitly reviewed same-YES proposition, rules and close time."""
    lookup={r["id"]:r for r in rows}
    pairs=[]
    for config in registry:
        ids=config.get("ids",[])
        hashes=config.get("terms_hashes",[])
        if len(ids)!=2 or len(hashes)!=2 or not all(hashes) or not config.get("review_note"): continue
        a,b=(lookup.get(i) for i in ids)
        if not a or not b or a["provider"]==b["provider"]: continue
        if [a["terms_hash"],b["terms_hash"]]!=hashes or a["close_at"]!=b["close_at"]: continue
        if abs((parse_time(a["observed_at"])-parse_time(b["observed_at"])).total_seconds())>900: continue
        pairs.append(dict(ids=ids,title=config.get("title",a["title"]),gap_pp=round(100*abs(a["probability"]-b["probability"]),3),
                          probabilities=[a["probability"],b["probability"]],providers=[a["provider"],b["provider"]]))
    return pairs


def calibrate(locks,resolutions):
    metrics={}
    for p in PROVIDERS:
        issued=[r for r in locks.values() if r["provider"]==p]
        scored=[(r,resolutions[r["id"]]) for r in issued
                if r["id"] in resolutions and resolutions[r["id"]]["status"]=="scored"]
        total=len(scored)
        metrics[p]=dict(locked=len(issued),resolved=total,
                        void_or_changed=sum(r["id"] in resolutions and resolutions[r["id"]]["status"]!="scored" for r in issued),
                        brier=sum((r["probability"]-o["outcome"])**2 for r,o in scored)/total if total else None,
                        baseline=.25 if total else None)
    return metrics


def refresh(root,identity,run,registry,collector=discover,resolver=detail,now=utc_now):
    if not re.fullmatch(r"\d+-\d+",identity): raise ValueError("Run identity must be numeric run-attempt")
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    snap_path=root/"snapshots"/(identity+".json")
    if snap_path.exists(): raise ValueError("Run already recorded; immutable snapshot")
    paths=ordered((root/"snapshots").glob("*.json"))
    snaps=[read(p,{}) for p in paths[-HISTORY_RUNS:]]
    # First quotes and terminal resolutions are never rewritten; last-check times are metadata.
    state=read(root/"forecast-ledger.json",dict(schema=1,locks={},resolutions={},last_check={}))
    locks,resolutions,last_check=state["locks"],state["resolutions"],state["last_check"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        parts=list(pool.map(collector,PROVIDERS))
    sources=[p[0] for p in parts]
    rows=[q for _,m in parts for q in m]
    stamp=now()
    rows=[r for r in rows if parse_time(r["observed_at"])<=stamp<parse_time(r["close_at"])]
    for q in rows:
        if q["terms_hash"] and q["id"] not in locks and len(locks)<MAX_LOCKS:
            locks[q["id"]]=q
    due=[r for r in locks.values() if r["id"] not in resolutions and parse_time(r["close_at"])<=stamp]
    due.sort(key=lambda r:(last_check.get(r["id"],""),r["close_at"],r["id"]))
    for q in due[:MAX_RESOLUTION_CHECKS]:
        key=q["id"]
        last_check[key]=iso(stamp)
        try:
            m=resolver(q["provider"],q["source_id"])
            y=outcome(q["provider"],m)
            if y is None: continue
            observed=now()
            terminal=normalize(q["provider"],m,observed,False)
            if terminal["id"]!=key or terminal["terms_hash"]!=q["terms_hash"]:
                resolutions[key]=dict(status="terms_changed",observed_at=iso(observed),terminal_hash=terminal["terms_hash"])
            else:
                resolutions[key]=dict(status="scored",outcome=y,observed_at=iso(observed),brier=(q["probability"]-y)**2)
        except Exception: continue
    snapshot=dict(schema=1,identity=identity,run=run,published_at=iso(now()),sources=sources,markets=rows)
    write(snap_path,snapshot,exclusive=True)
    write(root/"forecast-ledger.json",state)
    markets=enrich(rows,snaps)
    pairs=comparable(markets,registry)
    # Latest contains current-run only, even on failure (never silently reuse stale prices).
    latest=dict(schema=1,run=run,published_at=snapshot["published_at"],identity=identity,
                snapshots=len(paths)+1,sources=sources,markets=markets,pairs=pairs,
                calibration=calibrate(locks,resolutions),locked=len(locks),resolved=sum(r["status"]=="scored" for r in resolutions.values()),
                resolution_checks=min(len(due),MAX_RESOLUTION_CHECKS),lock_capacity=MAX_LOCKS,
                alerts=sum(r["alert"] for r in markets))
    write(root/"latest.json",latest)
    report(root,latest)
    return latest


def report(root,d):
    rows=["# Rehoboam · prediction market observatory","",f'[Live dashboard](https://kulraj69.github.io/vivarium/markets.html) · [Acquisition run]({d["run"]}) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/PREDICTION_MARKETS.md)',"",
          f'Observed {d["published_at"]} · {len(d["markets"])} selected active questions · {d["snapshots"]} immutable snapshots · {d["alerts"]} recent probability moves ≥10 pp.',"",
          "| Source | Status | Eligible | Confirmed |","|---|---|---:|---:|"]
    for s in d["sources"]:
        rows.append(f'| {s["provider"]} | {s["status"]} | {s["eligible"]} | {s["retained"]} |')
    rows+=["","**Research signals only.** Probabilities are venue-specific public estimates, not Rehoboam's own forecasts, financial recommendations or executable prices. No order or wallet integration.",
           "",f'**{len(d["pairs"])} reviewed cross-source comparisons.** Different contract rules, thresholds or deadlines must not be combined.',
           "",f'**{d["locked"]} first observations locked; {d["resolved"]} binary outcomes scored.** No historical backfill into the prospective ledger.',
           "","[Latest normalized JSON](latest.json) · [Immutable snapshots](snapshots/) · [First quote / outcome ledger](forecast-ledger.json)"]
    (root/"README.md").write_text("\n".join(rows)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path);p.add_argument("--identity",required=True);p.add_argument("--run",required=True)
    p.add_argument("--registry",type=Path,default=Path("rehoboam/prediction_pairs.json"))
    a=p.parse_args()
    d=refresh(a.directory,a.identity,a.run,read(a.registry,[]))
    print(json.dumps({k:d[k] for k in ("published_at","sources","snapshots","locked","resolved","alerts")},allow_nan=False))
