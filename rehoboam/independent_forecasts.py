"""Prospective, market-price-blind forecasts and paired scoring.
Current Polymarket odds are joined only AFTER the forecast has been computed.
"""
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
import argparse
import json
import math
import re
import statistics
from .prediction_markets import (POLY, TOPICS, TERMS, request, normalize, outcome, utc_now, iso, parse_time)
from .market_ledger import read,write
from .world_intelligence import collect
from .native_forecasts import update as native_update

VERSION="reference-class-v1"
FEATURES=("global","domain","lexical")
MIN_LABELS=15
MAX_LOCKS=5000
MAX_AGE=900
RULES={
 "Polymarket:616902":("4af504e2aa07081f30844d053a214c5347d23ee65ddaec3b35370b58e28cf87d",2026)
}
STOP={"will","the","by","in","of","at","a","an","be","to","on","or","and","before","end","after","is","for","this","than","between"}
def tokens(text):
    return set(re.findall(r"[a-z]+",text.lower()))-STOP

def labels(now, get=request):
    cutoff=now-timedelta(days=1)
    raw=[]; failures=[]
    def fetch(path,params,label,extract):
        try: raw.extend(extract(get(POLY,path,params)))
        except Exception as e: failures.append({"query":label,"error":type(e).__name__})
    # Topic searches target completed research questions; global list provides a fallback.
    for term in TERMS:
        fetch("/public-search",{"q":term,"events_status":"closed","limit_per_type":25,"search_profiles":"false","search_tags":"false"},
              "closed:"+term,lambda d:[(m,str(e.get("id") or "")) for e in (d.get("events") or []) for m in (e.get("markets") or [])])
    for offset in (0,300):
        fetch("/markets",{"closed":"true","limit":300,"offset":offset,"order":"endDate","ascending":"false",
                           "end_date_max":iso(cutoff)},f"closed:{offset}",
              lambda d:[(m,str((m.get("events") or [{}])[0].get("id") or "")) for m in d])
    rows={}
    for m,group in raw:
        try:
            y=outcome("Polymarket",m)
            if y is None: continue
            q=normalize("Polymarket",m,now,False)
            closed=parse_time(m["closedTime"])
            if not (parse_time(q["close_at"])<=cutoff and closed<=cutoff and q["terms_hash"]): continue
            rows[q["id"]]=dict(id=q["id"],title=q["title"],domain=q["domain"],close_at=q["close_at"],
                               resolved_at=iso(closed),terms_hash=q["terms_hash"],outcome=y,group=group or q["id"])
        except (KeyError,ValueError,TypeError,AttributeError,OverflowError): continue
    return sorted(rows.values(),key=lambda r:(r["resolved_at"],r["id"]))[-1200:],failures

def class_probability(rows,weight,prior=.5,strength=4):
    # Limit correlated sibling markets to one aggregate vote per event cluster.
    groups={}
    for r in rows:
        w=weight(r)
        if w>0: groups.setdefault(r["group"],[]).append((w,r["outcome"]))
    counts=[]
    for group in groups.values():
        w=sum(a for a,_ in group)
        counts.append((min(1,w),sum(a*y for a,y in group)/w))
    n=sum(w for w,_ in counts)
    return (strength*prior+sum(w*y for w,y in counts))/(strength+n),len(groups)

def class_experts(question, history):
    # This interface deliberately has no price, spread, volume or liquidity fields.
    history=[r for r in history if r["id"]!=question["id"]]
    base,n=class_probability(history,lambda r:1)
    if n<MIN_LABELS: return None
    domain,dn=class_probability(history,lambda r:1 if r["domain"]==question["domain"] else 0,base,6)
    words=tokens(question["title"])
    def weight(r):
        if r["domain"]!=question["domain"]: return 0
        other=tokens(r["title"]); score=len(words&other)/max(1,len(words|other))
        return score if score>=.22 else 0
    lexical,ln=class_probability(history,weight,domain,6)
    return dict(probs=dict(global_=base,domain=domain,lexical=lexical),support=dict(global_=n,domain=dn,lexical=ln))

def weights(locks,resolutions,domain,model):
    # Prospective losses only: no scored forecast is retroactively changed.
    rows=[(r,resolutions[k]) for k,r in locks.items() if k in resolutions and resolutions[k]["status"]=="scored"
          and r["domain"]==domain and r["family"]==model]
    rows=sorted(rows,key=lambda a:a[1]["observed_at"])[-120:]
    keys=("global_","domain","lexical") if model=="reference_class" else ("history","reference")
    loss={k:sum((r["experts"][k]-o["outcome"])**2 for r,o in rows) for k in keys}
    # Learning rate intentionally modest and capped to avoid instability at tiny n.
    ex={k:math.exp(-.25*(loss[k]-min(loss.values()))) for k in keys}
    return {k:(.1/len(keys)+.9*v/sum(ex.values())) for k,v in ex.items()},len(rows)

def fed_model(q,sources,now):
    rule=RULES.get(q["id"])
    if not rule or q["terms_hash"]!=rule[0]: return None
    year=rule[1]
    metric=next((s["metrics"].get("DFEDTARU") for s in sources if s["provider"]=="FRED"),None)
    if not metric or metric["status"]!="ok" or now.year!=year: return None
    vals={date.fromisoformat(d):v for d,v in metric["series"]}
    end=date(year,12,31); start=date(year-1,12,31); last=max(vals)
    def cut(a,b):
        days=[a+timedelta(days=i) for i in range((b-a).days+1)]
        if any(d not in vals for d in days): return None
        return any(vals[d]<vals[prev] for prev,d in zip(days,days[1:]))
    happened=cut(start,last)
    if happened is None: return None
    if happened: return .02,0,"Target-rate cut already observed; announcement/effective dates may differ."
    remaining=(end-last).days
    trials=[]
    for y in range(min(vals).year+1,year):
        e=date(y,12,31); a=e-timedelta(days=remaining)
        v=cut(a,e)
        if v is not None: trials.append(int(not v))
    if len(trials)<5: return None
    return (sum(trials)+1)/(len(trials)+2),len(trials),"Historical year-end no-cut frequency conditional on remaining days; FRED target-rate effective-date proxy."

def issue(q,history,sources,state,now):
    question={k:q[k] for k in ("id","title","domain","close_at","terms_hash")}
    ref=class_experts(question,history)
    fed=fed_model(question,sources,now)
    if not ref and not fed: return None
    if fed:
        raw,n,note=fed
        # Prefer the external rate history to a generic class estimate; both are price-blind.
        probs={"history":raw,"reference":ref["probs"]["lexical"] if ref else .5}
        family="fed_rate_history"; support={"historical_years":n,**(ref["support"] if ref else {})}
        reason=note
    else:
        probs=ref["probs"];support=ref["support"];family="reference_class"
        reason="Smoothed historical resolved-label frequencies, domain priors and title similarity. No current prices or market liquidity in the model."
    w,n=weights(state["locks"],state["resolutions"],q["domain"],family)
    if family=="fed_rate_history" and n==0: w={"history":.85,"reference":.15}
    p=max(.01,min(.99,sum(w[k]*probs[k] for k in w)))
    return dict(**question,p=round(p,6),family=family,model=VERSION,experts=probs,weights=w,prior_scored=n,
                support=support,reason=reason)

def scores(locks,resolutions):
    out={}
    for domain in ["All",*TOPICS]:
        rows=[(r,resolutions[k]) for k,r in locks.items() if (domain=="All" or r["domain"]==domain)
              and k in resolutions and resolutions[k]["status"]=="scored"]
        n=len(rows)
        def mean(name): return sum(o[name] for _,o in rows)/n if n else None
        out[domain]=dict(n=n,model_brier=mean("model_loss"),market_brier=mean("market_loss"),
                         model_log_loss=mean("model_log_loss"),market_log_loss=mean("market_log_loss"),
                         mean_model_minus_market_brier=(mean("model_loss")-mean("market_loss")) if n else None)
    return out

def log_loss(p,y):
    p=min(.999999,max(.000001,p))
    return -(y*math.log(p)+(1-y)*math.log(1-p))

def cycle(state,markets,world,history,run_now):
    # Provider terminal verdict is the evaluation label, not a forecast input.
    market_locks=markets["ledger"]["locks"]; settled=markets["ledger"]["resolutions"]
    for k,r in state["locks"].items():
        if k in state["resolutions"] or k not in settled: continue
        o=settled[k]
        if parse_time(o["observed_at"])<=parse_time(r["issued_at"]): continue
        if o["status"]!="scored" or market_locks.get(k,{}).get("terms_hash")!=r["terms_hash"]:
            state["resolutions"][k]=dict(status="ineligible",observed_at=o["observed_at"])
            continue
        y=o["outcome"]
        if type(y) is not int or y not in (0,1): continue
        state["resolutions"][k]=dict(status="scored",outcome=y,observed_at=o["observed_at"],
            model_loss=(r["p"]-y)**2,market_loss=(r["market_p"]-y)**2,
            model_log_loss=log_loss(r["p"],y),market_log_loss=log_loss(r["market_p"],y))
    rows=[]; skipped=[]
    for q in markets["latest"]["markets"]:
        if q["provider"]!="Polymarket": continue
        observed=parse_time(q["observed_at"]); close=parse_time(q["close_at"])
        if not q["terms_hash"] or not 0<=(run_now-observed).total_seconds()<=MAX_AGE or run_now>=close-timedelta(minutes=5):
            skipped.append({"id":q["id"],"reason":"Stale quote, missing terms or too close to deadline"}); continue
        if market_locks.get(q["id"],{}).get("terms_hash")!=q["terms_hash"]:
            skipped.append({"id":q["id"],"reason":"Terms differ from resolution ledger"}); continue
        if q["id"] in state["locks"]:
            old=state["locks"][q["id"]]
            if old["terms_hash"]==q["terms_hash"] and q["id"] not in state["resolutions"]:
                rows.append(old)
            continue
        forecast=issue(q,history,world,state,run_now)
        if not forecast:
            skipped.append({"id":q["id"],"reason":"Insufficient historical event groups or supported external evidence"});continue
        if len(state["locks"])>=MAX_LOCKS:
            skipped.append({"id":q["id"],"reason":"Ledger capacity reached"});continue
        # Benchmark is added after computation. Same contract, exact same terms, time-aligned.
        row=dict(**forecast,issued_at=iso(run_now),market_observed_at=q["observed_at"],market_p=q["probability"],
                 market_basis=q["basis"],endpoint=q["endpoint"],gap_pp=round(100*(forecast["p"]-q["probability"]),3))
        state["locks"][q["id"]]=row
        rows.append(row)
    return state,rows,skipped

def refresh(root,markets_dir,identity,run,now=utc_now,world_collect=collect,historical=labels):
    if not re.fullmatch(r"\d+-\d+",identity): raise ValueError("invalid run id")
    root=Path(root); markets_dir=Path(markets_dir); stamp=now()
    snapshot=root/"snapshots"/(identity+".json")
    if snapshot.exists(): raise ValueError("immutable snapshot exists")
    state=read(root/"ledger.json",dict(schema=1,locks={},resolutions={}))
    markets=dict(latest=read(markets_dir/"latest.json",{}),ledger=read(markets_dir/"forecast-ledger.json",{}))
    if markets["latest"].get("identity")!=identity: raise ValueError("market snapshot from different run")
    world=world_collect()
    history,failures=historical(stamp)
    stamp=now()
    # Prospective terminal labels observed by this run may supplement the historical sample, but not current open quotes.
    seen={r["id"] for r in history}
    for k,o in markets["ledger"]["resolutions"].items():
        q=markets["ledger"]["locks"].get(k)
        if k not in seen and q and q["provider"]=="Polymarket" and o["status"]=="scored" and parse_time(o["observed_at"])<stamp-timedelta(days=1):
            history.append(dict(id=k,title=q["title"],domain=q["domain"],close_at=q["close_at"],resolved_at=o["observed_at"],
                                 terms_hash=q["terms_hash"],outcome=o["outcome"],group=k))
    # Evidence is as-of this run; no simulated history pretending to be past forecasts.
    evidence=sha256(json.dumps(history,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    state,active,skipped=cycle(state,markets,world,history,stamp)
    native=native_update(state,world,stamp)
    latest=dict(schema=1,version=VERSION,native=native,run=run,identity=identity,published_at=iso(stamp),
                source_status=world,history=dict(labels=len(history),groups=len({r["group"] for r in history}),digest=evidence,failures=failures),
                active=active,skipped=skipped,locked=len(state["locks"]),settled=sum(o["status"]=="scored" for o in state["resolutions"].values()),
                scores=scores(state["locks"],state["resolutions"]),
                recent_outcomes=[dict(id=k,title=state["locks"][k]["title"],p=state["locks"][k]["p"],market_p=state["locks"][k]["market_p"],**v)
                    for k,v in sorted(state["resolutions"].items(),key=lambda a:a[1]["observed_at"],reverse=True)[:40] if v["status"]=="scored"])
    write(snapshot,dict(**latest,training_labels=history),exclusive=True)
    write(root/"ledger.json",state)
    write(root/"latest.json",latest)
    report=["# Rehoboam · Independent forecast ledger","",f"Observed {latest['published_at']} · {len(active)} paired active forecasts · {latest['locked']} locked · {latest['settled']} scored.",
            f"Historical training: {len(history)} terminal binary labels / {latest['history']['groups']} event groups.","",
            "| Source | Status | Metrics |","|---|---|---:|"]
    report.extend(f"| {s['provider']} | {s['status']} | {len(s['metrics'])} |" for s in world)
    report+=["","[Live experiment](https://kulraj69.github.io/vivarium/intelligence.html) · [Run]("+run+") · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/INDEPENDENT_FORECASTS.md)",
             "", "Market probabilities are benchmark observations, not inputs. No proven forecasting advantage; scores require prospective settlements."]
    (root/"README.md").write_text("\n".join(report)+"\n")
    print(json.dumps({"active":len(active),"locked":latest["locked"],"settled":latest["settled"],"history":latest["history"],
                      "sources":[(x["provider"],x["status"],x.get("reason"),len(x["metrics"])) for x in world]}))
    return latest

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path); p.add_argument("markets",type=Path)
    p.add_argument("--identity",required=True);p.add_argument("--run",required=True)
    a=p.parse_args();refresh(a.directory,a.markets,a.identity,a.run)
