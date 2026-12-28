"""Native forecasts of specified future observations; no prediction market input."""
from datetime import date, timedelta
import math
from .prediction_markets import iso,parse_time

SPECS={
 ("FRED","ICSA"):("weekly","US initial jobless claims"),
 ("FRED","CPIAUCSL"):("monthly","US consumer price index"),
 ("EIA","stocks"):("weekly","US commercial crude stocks"),
 ("USGS","quakes"):("daily","Global M4.5+ earthquake count"),
 ("GDELT","coverage"):("daily","Trade disruption news coverage"),
 ("Coinbase Exchange","btc"):("daily","BTC-USD daily close"),
}
def next_date(today,frequency,last):
    if frequency=="daily": return today+timedelta(days=1)
    if frequency=="weekly":
        days=(last.weekday()-today.weekday())%7 or 7
        return today+timedelta(days=days)
    return (today.replace(day=1)+timedelta(days=32)).replace(day=1)

def interval(a,b,frequency):
    if frequency=="monthly": return (b.year-a.year)*12+b.month-a.month
    return (b-a).days//(7 if frequency=="weekly" else 1)

def score(locks,resolutions,key):
    pairs=[(r,resolutions[i]) for i,r in locks.items() if r["stream"]==key and i in resolutions and resolutions[i]["status"]=="scored"]
    pairs.sort(key=lambda a:a[1]["observed_at"])
    losses={k:sum((r["experts"][k]-o["outcome"])**2 for r,o in pairs[-100:]) for k in ("long","recent")}
    e={k:math.exp(-.4*(v-min(losses.values()))) for k,v in losses.items()}
    w={k:.05+.9*v/sum(e.values()) for k,v in e.items()}
    return w,len(pairs)

def update(state,sources,now):
    locks=state.setdefault("native_locks",{});resolutions=state.setdefault("native_resolutions",{})
    active=[]
    for source in sources:
        for (provider,name),(frequency,title) in SPECS.items():
            if source["provider"]!=provider: continue
            m=source["metrics"].get(name)
            if not m or m["status"]!="ok": continue
            key=provider+":"+name
            series={date.fromisoformat(d):v for d,v in m["series"]}
            last=max(series)
            for i,r in locks.items():
                if i in resolutions or r["stream"]!=key: continue
                target=date.fromisoformat(r["target_date"])
                if target in series and target<now.date():
                    y=int(series[target]>r["threshold"])
                    resolutions[i]=dict(status="scored",outcome=y,actual=series[target],observed_at=iso(now),
                                      loss=(r["p"]-y)**2,baseline_loss=(.5-y)**2,resolution_hash=source["sha256"])
                elif target<min(series) or (last-target).days>40:
                    resolutions[i]=dict(status="missing_target",observed_at=iso(now))
            target=next_date(now.date(),frequency,last)
            identity=key+":"+target.isoformat()
            if identity in locks:
                active.append(locks[identity]);continue
            lag=interval(last,target,frequency)
            if lag<=0 or lag>14 or len(locks)>=10000: continue
            dates=sorted(series)
            bits=[]
            for d in dates:
                if frequency=="monthly":
                    previous=(d.replace(day=1)-timedelta(days=1)).replace(day=1)
                    for _ in range(lag-1): previous=(previous-timedelta(days=1)).replace(day=1)
                else: previous=d-timedelta(days=lag*(7 if frequency=="weekly" else 1))
                if previous in series: bits.append(int(series[d]>series[previous]))
            if len(bits)<10: continue
            freq=lambda b:(sum(b)+1)/(len(b)+2)
            experts=dict(long=freq(bits),recent=freq(bits[-20:]))
            w,n=score(locks,resolutions,key)
            r=dict(id=identity,stream=key,title=title+" above the latest recorded value?",threshold=series[last],
                   threshold_date=last.isoformat(),unit=m["unit"],target_date=target.isoformat(),
                   p=sum(w[k]*experts[k] for k in w),experts=experts,weights=w,prior_scored=n,
                   historical_samples=len(bits),issued_at=iso(now),source_hash=source["sha256"],frequency=frequency)
            locks[identity]=r;active.append(r)
    scored=[r for r in resolutions.values() if r["status"]=="scored"]
    return dict(active=active,locked=len(locks),settled=len(scored),
                brier=sum(r["loss"] for r in scored)/len(scored) if scored else None,
                baseline=.25 if scored else None)
