"""Versioned, source-specific probabilistic forecasts of observable series.

No current market odds, no external parameter fitting on the live targets. Each
forecast pins a future reference period and a contemporaneous historical baseline.
"""
from datetime import date,timedelta
import math
import statistics as st
from .prediction_markets import iso,parse_time
from .native_forecasts import next_date,interval

VERSION="specialists-v1"
SPECS={
 ("FRED","ICSA"):("weekly","US initial jobless claims","Economy","claims_ar",104),
 ("FRED","CPIAUCSL"):("monthly","US consumer price index (seasonally adjusted)","Economy","inflation_drift",60),
 ("EIA","stocks"):("weekly","US commercial crude stocks","Energy","inventory_seasonal",104),
 ("FRED","DCOILWTICO"):("weekday","WTI Cushing spot price","Energy","volatility_analog",120),
 ("Coinbase Exchange","btc"):("daily","BTC-USD daily close","Financial","volatility_analog",90),
 ("USGS","quakes"):("daily","Global M4.5+ earthquake count","Earth","count_predictive",21),
 ("GDELT","coverage"):("daily","Trade disruption news coverage","Trade","coverage_ar",21),
}
CAP=10000

def median(v): return st.median(v)
def quantile(v,q):
    a=sorted(v);i=(len(a)-1)*q;lo=int(i);hi=min(lo+1,len(a)-1)
    return a[lo]+(a[hi]-a[lo])*(i-lo)
def probability(v,threshold):
    return (1+sum(x>threshold for x in v))/(len(v)+2)
def shift(d,k,freq):
    if freq=="monthly":
        m=d.year*12+d.month-1+k
        return date(m//12,m%12+1,1)
    return d+timedelta(days=k*(7 if freq=="weekly" else 1))
def target_date(today,frequency,last):
    if frequency=="weekday":
        target=today+timedelta(days=1)
        while target.weekday()>=5: target+=timedelta(days=1)
        return target
    return next_date(today,frequency,last)
def pairs(series,lag,freq):
    return [(d,series[p],series[d]) for d in sorted(series)
            if (p:=shift(d,-lag,freq)) in series]
def robust_scale(values):
    return max(1e-9,1.4826*median([abs(x-median(values)) for x in values]))
def ar_predict(vals,lag):
    """AR(1) around recent mean, with shrinkage and bounded coefficient."""
    levels=vals[-104:]
    mu=st.mean(levels);x=levels[:-1];y=levels[1:]
    den=sum((v-mu)**2 for v in x)
    phi=max(0,min(.96,sum((a-mu)*(b-mu) for a,b in zip(x,y))/den)) if den>0 else 0
    return mu+(levels[-1]-mu)*phi**lag
def rolling_distribution(series,lag,freq,predict,min_prefix=24):
    dates=sorted(series); last=dates[-1]
    errors=[]
    # Rolling origins for residual estimation use only prior values at each origin,
    # all from the currently downloaded vintage (not real-time historical vintages).
    for idx in range(min_prefix-1,len(dates)-1):
        d=dates[idx];t=shift(d,lag,freq)
        if t not in series or t>last: continue
        estimate=predict([series[k] for k in dates[max(0,idx-119):idx+1]],lag)
        errors.append(series[t]-estimate)
    if len(errors)<12: return None
    center=predict([series[k] for k in dates[-120:]],lag)
    return [center+e for e in errors[-120:]],len(errors[-120:])

def dist(series,target,frequency,family):
    dates=sorted(series);last=dates[-1];ref=series[last];vals=[series[d] for d in dates]
    lag=interval(last,target,"daily" if frequency=="weekday" else frequency)
    if lag<=0 or lag>14: return None
    raw=pairs(series,lag,frequency)
    if len(raw)<10: return None
    baseline=probability([b-a+ref for _,a,b in raw],ref)
    if family=="inflation_drift":
        if any(v<=0 for v in vals): return None
        logged={d:math.log(v) for d,v in series.items()}
        def predict(v,h):
            increments=[b-a for a,b in zip(v[-13:-1],v[-12:])]
            return v[-1]+h*median(increments)
        result=rolling_distribution(logged,lag,frequency,predict,24)
        if not result:return None
        predictions=[math.exp(v) for v in result[0]]
        method="Robust monthly log-drift plus rolling-origin forecast residuals"
        n=result[1]
    elif family in ("claims_ar","coverage_ar"):
        if any(v<0 for v in vals): return None
        logged={d:math.log1p(v) for d,v in series.items()}
        result=rolling_distribution(logged,lag,frequency,ar_predict,12 if family=="coverage_ar" else 24)
        if not result:return None
        predictions=[max(0,math.expm1(v)) for v in result[0]]
        method="Shrunk autoregressive level with rolling-origin residuals"
        n=result[1]
    elif family=="inventory_seasonal":
        # Compare actual changes to changes ending within four calendar weeks of
        # target's day of year, with wrap-around at year end.
        doy=target.timetuple().tm_yday
        selected=[b-a for d,a,b in raw if min(abs(d.timetuple().tm_yday-doy),366-abs(d.timetuple().tm_yday-doy))<=28]
        if len(selected)<15:return None
        predictions=[max(0,ref+x) for x in selected]
        method="Horizon-matched seasonal inventory deltas (±4 calendar weeks)"
        n=len(selected)
    elif family=="volatility_analog":
        # Arithmetic changes deliberately accommodate negative historical WTI values.
        # Standardize each historical horizon change by preceding one-step volatility
        # and rescale to the current regime. Exact dates define the horizon.
        changes=[b-a for a,b in zip(vals,vals[1:])]
        if len(changes)<40:return None
        current=robust_scale(changes[-30:])
        if current<=1e-8:return None
        idx={d:i for i,d in enumerate(dates)}
        predictions=[]
        for d,a,b in raw[-700:]:
            j=idx[shift(d,-lag,frequency)]
            if j<30:continue
            scale=robust_scale(changes[j-30:j])
            if scale>1e-8:predictions.append(ref+(b-a)*current/scale)
        if len(predictions)<30:return None
        if frequency=="daily": predictions=[max(0,v) for v in predictions]
        method="Volatility-regime-scaled historical horizon moves"
        n=len(predictions)
    elif family=="count_predictive":
        if any(v<0 or v!=int(v) for v in vals):return None
        recent=vals[-21:];mean=(sum(recent)+1)/(len(recent)+1)
        # Gamma-Poisson predictive with extra dispersion estimated from window.
        variance=st.variance(recent) if len(recent)>1 else mean
        shape=max(.5,min(len(recent)*mean,mean*mean/max(.01,variance-mean)))
        r=shape/(shape+mean)
        mass=r**shape;cum=mass;cdf=[cum]
        for k in range(1,1000):
            mass*=((k-1+shape)/k)*(1-r);cum+=mass;cdf.append(cum)
            if cum>=.999999:break
        if cum<.999:return None
        # Deterministic inverse CDF grid, not fake observed counts.
        predictions=[];i=0
        for j in range(1000):
            q=(j+.5)/1000
            while i<len(cdf)-1 and cdf[i]<q:i+=1
            predictions.append(float(i))
        method="Overdispersed Gamma-Poisson predictive count model (21-day window)"
        n=len(recent)
    else:return None
    if not predictions or any(not math.isfinite(v) for v in predictions):return None
    return dict(p=probability(predictions,ref),baseline_p=baseline,point=quantile(predictions,.5),
                low=quantile(predictions,.1),high=quantile(predictions,.9),support=n,
                baseline_support=len(raw),method=method,lag=lag)

def update(state,sources,now):
    """Append-only forecasts; future observed values resolve exact targets."""
    locks=state.setdefault("locks",{});settles=state.setdefault("resolutions",{})
    active=[];skipped=[]
    for (provider,key),(freq,title,domain,family,minimum) in SPECS.items():
        stream=f"{provider}:{key}"
        source=next((x for x in sources if x["provider"]==provider),{})
        m=source.get("metrics",{}).get(key)
        if not m or m["status"]!="ok" or not source.get("sha256"):
            skipped.append({"stream":stream,"reason":"Source unavailable or stale"});continue
        try:
            series={date.fromisoformat(d):float(v) for d,v in m["series"] if date.fromisoformat(d)<now.date()}
            if len(series)<minimum or any(not math.isfinite(v) for v in series.values()):raise ValueError("insufficient valid samples")
            last=max(series); ref=series[last]
            # Resolve only against first retrieved observation after target period; keep actual and hash.
            for i,r in locks.items():
                if i in settles or r["stream"]!=stream:continue
                target=date.fromisoformat(r["target_date"])
                if target>=now.date() or parse_time(r["issued_at"])>=now:continue
                if target in series:
                    actual=series[target];y=int(actual>r["threshold"])
                    settles[i]=dict(status="scored",outcome=y,actual=actual,observed_at=iso(now),
                                    resolution_hash=source["sha256"])
                elif target<min(series) or (last-target).days>40:
                    settles[i]=dict(status="missing_target",observed_at=iso(now))
            target=target_date(now.date(),freq,last)
            ident=f"{VERSION}:{stream}:{target.isoformat()}"
            if ident in locks:
                active.append(locks[ident]);continue
            if target<=now.date() or target<=last or len(locks)>=CAP:raise ValueError("target unavailable or capacity")
            estimate=dist(series,target,freq,family)
            if estimate is None:raise ValueError("insufficient matching or model support")
            r=dict(id=ident,stream=stream,title=title,domain=domain,family=family,version=VERSION,frequency=freq,
                   target_date=target.isoformat(),threshold=ref,threshold_date=last.isoformat(),unit=m["unit"],
                   issued_at=iso(now),source_hash=source["sha256"],source_url=source["url"],**estimate)
            locks[ident]=r;active.append(r)
        except (ValueError,TypeError,KeyError,OverflowError,ArithmeticError):
            skipped.append({"stream":stream,"reason":"Invalid or insufficient model support"})
    return dict(active=active,skipped=skipped,locked=len(locks),settled=sum(r["status"]=="scored" for r in settles.values()))
