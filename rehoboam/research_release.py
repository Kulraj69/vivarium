"""Publish daily intelligence briefs and prospective scorecards from the same acquisition."""
import argparse
from collections import Counter
from datetime import date
import math
from pathlib import Path
import xml.etree.ElementTree as ET
from .market_ledger import read,write
from .prediction_markets import parse_time,iso
from .specialists import update as specialists_update
from .market_specialists import update as market_update

SITE="https://kulraj69.github.io/vivarium/brief.html"
RAW="https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/research"
METHODS="https://github.com/Kulraj69/vivarium/blob/main/docs/DAILY_INTELLIGENCE.md"
VERSION="research-observatory-v1"
def logloss(p,y):
    p=min(.999999,max(.000001,p))
    return -(y*math.log(p)+(1-y)*math.log(1-p))
def mean(values): return sum(values)/len(values) if values else None

def scorecard(locks,resolutions,baseline_field=None,group_field="domain"):
    records=[]
    for i,r in locks.items():
        o=resolutions.get(i,{})
        if o.get("status")!="scored" or type(o.get("outcome")) is not int or o["outcome"] not in (0,1):
            continue
        p=r["p"];b=r.get(baseline_field) if baseline_field else .5
        if not isinstance(p,(int,float)) or not isinstance(b,(int,float)) or not 0<=p<=1 or not 0<=b<=1: continue
        if parse_time(o["observed_at"])<=parse_time(r["issued_at"]): continue
        y=o["outcome"]
        a=o.get("actual")
        interval_hit=(r["low"]<=a<=r["high"]) if a is not None and "low" in r and "high" in r else None
        records.append(dict(id=i,title=r["title"],group=r.get(group_field,r.get("stream","Other")),
            issued_at=r["issued_at"],observed_at=o["observed_at"],p=p,benchmark=b,outcome=y,
            model_loss=(p-y)**2,benchmark_loss=(b-y)**2,model_log=logloss(p,y),benchmark_log=logloss(b,y),interval_hit=interval_hit))
    records.sort(key=lambda r:(r["observed_at"],r["id"]))
    def metrics(rows):
        model=mean([r["model_loss"] for r in rows]); bench=mean([r["benchmark_loss"] for r in rows])
        coverage=[r["interval_hit"] for r in rows if r["interval_hit"] is not None]
        return dict(n=len(rows),brier=model,benchmark_brier=bench,brier_difference=model-bench if rows else None,
                    brier_skill=1-model/bench if rows and bench>0 else None,
                    log_loss=mean([r["model_log"] for r in rows]),benchmark_log_loss=mean([r["benchmark_log"] for r in rows]),
                    interval_coverage=mean(coverage),interval_n=len(coverage))
    def bins(field):
        out=[]
        for i in range(5):
            rows=[r for r in records if min(4,int(r[field]*5))==i]
            out.append(dict(lower=i/5,upper=(i+1)/5,n=len(rows),mean_probability=mean([r[field] for r in rows]),
                            observed_rate=mean([r["outcome"] for r in rows])))
        return out
    groups={r.get(group_field,r.get("stream","Other")) for r in locks.values()}
    by_group={g:dict(locked=sum(r.get(group_field,r.get("stream","Other"))==g for r in locks.values()),
                     **metrics([r for r in records if r["group"]==g])) for g in sorted(groups)}
    cumulative=[];a=b=0
    for t,r in enumerate(records,1):
        a+=r["model_loss"];b+=r["benchmark_loss"]
        cumulative.append(dict(n=t,observed_at=r["observed_at"],brier=a/t,benchmark_brier=b/t))
    return dict(locked=len(locks),pending=sum(i not in resolutions for i in locks),
                excluded=sum(i in resolutions and resolutions[i].get("status")!="scored" for i in locks),
                metrics=metrics(records),groups=by_group,calibration=dict(model=bins("p"),benchmark=bins("benchmark")),
                cumulative=cumulative[-150:],recent=list(reversed(records[-40:])))

def daily( intelligence, market, specialist, cpi, cards):
    stamp=intelligence["published_at"]
    sources=[dict(provider=s["provider"],status=s["status"],retrieved_at=s.get("retrieved_at"),reason=s.get("reason"),
                  url=s["url"],metrics=[dict(name=m["name"],unit=m["unit"],value=m.get("value"),as_of=m["as_of"],
                    kind=m["kind"],status=m["status"]) for m in s.get("metrics",{}).values()])
             for s in intelligence["source_status"]]
    # The daily edition freezes the first successful published acquisition of its UTC date.
    # Recorded quote change is only relative to the prior comparable observation, not a claimed 24h return.
    notable=sorted([r for r in market["markets"] if r.get("change_pp") is not None and abs(r["change_pp"])>=10],
                   key=lambda r:abs(r["change_pp"]),reverse=True)[:8]
    movements=[{k:r.get(k) for k in ("id","title","provider","probability","change_pp","elapsed_hours","observed_at","endpoint")} for r in notable]
    gaps=sorted(intelligence["active"],key=lambda r:abs(r["gap_pp"]),reverse=True)[:5]
    gaps=[{k:r.get(k) for k in ("id","title","domain","p","market_p","gap_pp","issued_at","market_observed_at","endpoint")} for r in gaps]
    return dict(schema=1,date=parse_time(stamp).date().isoformat(),published_at=stamp,run=intelligence["run"],
                identity=intelligence["identity"],source_count=len(sources),operational=sum(s["status"] in ("ok","partial") for s in sources),
                sources=sources,market_count=len(market["markets"]),market_moves=movements,
                markets_compared=len(intelligence["active"]),market_gaps=gaps,
                specialists=specialist["active"],specialist_market=cpi["active"],
                specialist_skipped=specialist["skipped"]+cpi["skipped"],
                performance={k:dict(locked=v["locked"],metrics=v["metrics"]) for k,v in cards.items()})

def md_escape(s):
    return str(s).replace("\n"," ").replace("\r"," ").replace("|","\\|").replace("<","&lt;").replace(">","&gt;").replace("[","\\[").replace("]","\\]")
def render_md(b):
    lines=[f"# Rehoboam daily intelligence · {b['date']} UTC","",f"Published {b['published_at']} · [Run]({b['run']}) · [Live dashboard]({SITE})",
           "",f"**{b['operational']}/{b['source_count']} world sources operational · {b['market_count']} current market observations · {len(b['specialists'])} native specialist forecasts · {len(b['specialist_market'])} contract-specific forecasts.**",
           "","## World observations","","| Source | Metric | Value | As of |","|---|---|---:|---|"]
    for s in b["sources"]:
        if s["status"] not in ("ok","partial"):
            lines.append(f"| {s['provider']} | {s['status']} | — | — |")
        for m in s["metrics"]:
            val="—" if m["value"] is None else f"{m['value']:,.3f} {m['unit']}"
            lines.append(f"| {md_escape(s['provider'])} | {md_escape(m['name'])} ({m['kind']}; {m['status']}) | {val} | {md_escape(m['as_of'])} |")
    lines+=["","## Specialist model outlook","",
            "| Observable target | P(above reference) | Model median | 80% model interval | Target period |","|---|---:|---:|---:|---|"]
    for r in b["specialists"]:
        lines.append(f"| {md_escape(r['title'])} > {r['threshold']:,.3f} {r['unit']} | {100*r['p']:.1f}% | {r['point']:,.3f} | {r['low']:,.3f}–{r['high']:,.3f} | {r['target_date']} |")
    lines+=["","## Reviewed market-specific challengers",""]
    for r in b["specialist_market"]:
        lines.append(f"- {md_escape(r['title'])}: model {100*r['p']:.1f}%, Polymarket {100*r['market_p']:.1f}% (same-issue benchmark).")
    if not b["specialist_market"]:lines.append("No eligible reviewed contracts in this edition; no invented counterpart.")
    lines+=["","## Large market quote moves",""]
    for r in b["market_moves"]:
        lines.append(f"- {md_escape(r['title'])} ({r['provider']}): {r['change_pp']:+.1f} pp over {r['elapsed_hours']:.2f} hours.")
    if not b["market_moves"]:lines.append("No recorded comparable move ≥10 percentage points in the current sample.")
    lines+=["","## First-issued model / market differences",""]
    for r in b["market_gaps"]:
        lines.append(f"- {md_escape(r['title'])}: Rehoboam {r['p']*100:.1f}%, Polymarket {r['market_p']*100:.1f}% ({r['gap_pp']:+.1f} pp), locked {r['issued_at']}.")
    lines+=["","These are differences of opinion at issue time, not trading signals or guaranteed foresight.","","## Prospective performance","","| Experiment | Locked | Scored | Brier (model / comparator) |","|---|---:|---:|---|"]
    for k,v in b["performance"].items():
        m=v["metrics"];score="Awaiting outcomes" if m["n"]==0 else f"{m['brier']:.4f} / {m['benchmark_brier']:.4f}"
        lines.append(f"| {k} | {v['locked']} | {m['n']} | {score} |")
    lines+=["",f"[Methods and caveats]({METHODS}). Historical analog inputs are current-vintage data, not as-of historical backtest evidence. Model bands are uncalibrated until scored. No trades, wallets or recommendations."]
    return "\n".join(lines)+"\n"

def write_feed(dir,index):
    ET.register_namespace("","http://www.w3.org/2005/Atom");ns="{http://www.w3.org/2005/Atom}"
    root=ET.Element(ns+"feed")
    def add(parent,k,v): ET.SubElement(parent,ns+k).text=str(v)
    add(root,"id",SITE);add(root,"title","Rehoboam Daily Intelligence")
    ET.SubElement(root,ns+"link",href=SITE)
    ET.SubElement(root,ns+"link",href=RAW+"/daily/feed.atom",rel="self")
    add(root,"updated",index[0]["published_at"])
    author=ET.SubElement(root,ns+"author");add(author,"name","Rehoboam research")
    for b in index[:30]:
        e=ET.SubElement(root,ns+"entry")
        link=SITE+"?date="+b["date"]
        add(e,"id",link);add(e,"title","Rehoboam Daily Intelligence · "+b["date"])
        ET.SubElement(e,ns+"link",href=link);add(e,"updated",b["published_at"])
        add(e,"summary",f"{b['operational']} operational world sources · {b['specialists']} specialist models · {b['markets_compared']} paired forecasts.")
    ET.ElementTree(root).write(dir/"feed.atom",encoding="utf-8",xml_declaration=True)

def release(root):
    root=Path(root);i=read(root/"intelligence/latest.json",{});m=read(root/"markets/latest.json",{})
    if i["identity"]!=m["identity"]:raise ValueError("acquisition identities differ")
    old=read(root/"intelligence/ledger.json",{});market_ledger=read(root/"markets/forecast-ledger.json",{})
    pub=root/"research";state=read(pub/"ledger.json",dict(schema=1,locks={},resolutions={},market_locks={},market_resolutions={}))
    now=parse_time(i["published_at"])
    sp=specialists_update(state,i["source_status"],now)
    cp=market_update(state,i["source_status"],m["markets"],market_ledger,now)
    cards={
      "paired_reference_class":scorecard(old["locks"],old["resolutions"],"market_p"),
      "native_reference_class":scorecard(old.get("native_locks",{}),old.get("native_resolutions",{}),group_field="stream"),
      "native_specialists":scorecard(state["locks"],state["resolutions"],"baseline_p","stream"),
      "market_specialists":scorecard(state["market_locks"],state["market_resolutions"],"market_p"),
    }
    brief=daily(i,m,sp,cp,cards);stamp=brief["date"];dir=pub/"daily";dir.mkdir(parents=True,exist_ok=True)
    path=dir/(stamp+".json")
    if not path.exists():
        write(path,brief,exclusive=True);(dir/(stamp+".md")).write_text(render_md(brief),encoding="utf-8")
    edition=read(path,{})
    index=[]
    for f in sorted(dir.glob("????-??-??.json"),reverse=True):
        b=read(f,{})
        index.append(dict(date=b["date"],published_at=b["published_at"],operational=b["operational"],specialists=len(b["specialists"]),
                          markets_compared=b["markets_compared"]))
    write(dir/"index.json",index);write_feed(dir,index)
    latest=dict(schema=1,version=VERSION,published_at=i["published_at"],identity=i["identity"],run=i["run"],
                daily=edition,editions=index,specialists=sp,market_specialists=cp,performance=cards)
    snapshot=pub/"snapshots"/(i["identity"]+".json")
    if snapshot.exists():raise ValueError("immutable research snapshot exists")
    write(snapshot,latest,exclusive=True);write(pub/"ledger.json",state);write(pub/"latest.json",latest)
    (pub/"README.md").write_text(render_md(edition),encoding="utf-8")
    print(dict(edition=stamp,specialists=sp["locked"],active=len(sp["active"]),market_specialists=cp["locked"],
               active_market=len(cp["active"]),scores={k:v["metrics"]["n"] for k,v in cards.items()},skipped=sp["skipped"]+cp["skipped"]))
    return latest

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("publication",type=Path);release(p.parse_args().publication)
