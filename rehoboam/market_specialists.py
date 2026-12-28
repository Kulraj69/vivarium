"""Rule-reviewed source-specific challenger for Canada December CPI contracts."""
from datetime import date,timedelta
from decimal import Decimal,ROUND_HALF_UP
from .prediction_markets import iso,parse_time
from .specialists import shift,quantile
VERSION="canada-cpi-seasonal-v1"
# Pinned exact YES contracts, not fuzzy titles. Official StatCan monthly headline
# change before seasonal adjustment; market resolution is based on published one-decimal result.
RULES={
 "Polymarket:7911547":dict(hash="1bf730b1cbdba9744c769a3bd2e64c2b50ead5e00e8f4bede0b9c693a1c9a330",kind="annual",threshold=2.2,op="le"),
 "Polymarket:7911546":dict(hash="129b0dad8b43d129c1bbce0442fd55c9fa3ddb3e74a0012b9923e7ba9221fcdb",kind="monthly",threshold=-.4,op="ge"),
}
TARGET=date(2026,12,1)
def rounded_change(x,base):
    return float((Decimal(str(x))/Decimal(str(base))*100-100).quantize(Decimal(".1"),rounding=ROUND_HALF_UP))
def scenario(series,rule):
    prev=shift(TARGET,-1,"monthly");year=shift(TARGET,-12,"monthly")
    if max(series)!=prev or year not in series:return None
    # Historical December changes, applied to the most recent observed November CPI.
    changes=[series[d]/series[p] for d in sorted(series) if d.month==12 and d<TARGET
             and (p:=shift(d,-1,"monthly")) in series and series[p]>0]
    if len(changes)<10:return None
    denom=series[prev] if rule["kind"]=="monthly" else series[year]
    predictions=[rounded_change(series[prev]*factor,denom) for factor in changes]
    yes=sum(v<=rule["threshold"] if rule["op"]=="le" else v>=rule["threshold"] for v in predictions)
    return dict(p=(yes+1)/(len(predictions)+2),support=len(predictions),point=quantile(predictions,.5),
                low=quantile(predictions,.1),high=quantile(predictions,.9),unit="% CPI change")
def update(state,sources,markets,ledger,now):
    locks=state.setdefault("market_locks",{});resolutions=state.setdefault("market_resolutions",{})
    for i,r in locks.items():
        if i in resolutions:continue
        o=ledger["resolutions"].get(r["market_id"])
        if not o or parse_time(o["observed_at"])<=parse_time(r["issued_at"]):continue
        if o["status"]!="scored" or ledger["locks"].get(r["market_id"],{}).get("terms_hash")!=r["terms_hash"]:
            resolutions[i]=dict(status="ineligible",observed_at=o["observed_at"]);continue
        if type(o.get("outcome")) is int and o["outcome"] in (0,1):
            resolutions[i]=dict(status="scored",outcome=o["outcome"],observed_at=o["observed_at"])
    src=next((x for x in sources if x["provider"]=="Statistics Canada"),{})
    m=src.get("metrics",{}).get("cpi_nsa")
    active=[];skipped=[]
    for q in markets:
        rule=RULES.get(q["id"])
        if not rule:continue
        i=VERSION+":"+q["id"]
        if i in locks:
            if i not in resolutions and locks[i]["terms_hash"]==q["terms_hash"]:active.append(locks[i])
            continue
        if not m or m["status"]!="ok":
            skipped.append({"stream":q["id"],"reason":"Statistics Canada source unavailable"});continue
        if q["terms_hash"]!=rule["hash"] or ledger["locks"].get(q["id"],{}).get("terms_hash")!=rule["hash"]:
            skipped.append({"stream":q["id"],"reason":"Contract rules differ from reviewed fingerprint"});continue
        if not 0<=(now-parse_time(q["observed_at"])).total_seconds()<=900 or now>=parse_time(q["close_at"])-timedelta(minutes=5):
            skipped.append({"stream":q["id"],"reason":"Quote stale or deadline too near"});continue
        series={date.fromisoformat(d):v for d,v in m["series"]}
        result=scenario(series,rule)
        if not result:
            skipped.append({"stream":q["id"],"reason":"CPI reference period already released or insufficient December analogs"});continue
        # Only after computing p do we join the same-run market benchmark.
        row=dict(id=i,market_id=q["id"],title=q["title"],domain="Economy",version=VERSION,family="canada_cpi_seasonal",
                 terms_hash=q["terms_hash"],issued_at=iso(now),close_at=q["close_at"],market_observed_at=q["observed_at"],
                 market_p=q["probability"],source_hash=src["sha256"],source_url=src["url"],target_date=TARGET.isoformat(),
                 threshold=rule["threshold"],threshold_operator=rule["op"],
                 method="Seasonal December CPI analogs, rounded to published one-decimal precision; delayed-release fallback not modeled.",
                 **result)
        locks[i]=row;active.append(row)
    return dict(active=active,skipped=skipped,locked=len(locks),settled=sum(o["status"]=="scored" for o in resolutions.values()))
