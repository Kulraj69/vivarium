"""Bounded public-source adapters. Observations are context, never invented forecast evidence."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from hashlib import sha256
from io import StringIO
import csv
import gzip
import io
import time
import json
import math
import os
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from .prediction_markets import iso, utc_now, parse_time

UA = "Rehoboam Research/1.0 (https://github.com/Kulraj69/vivarium)"
MAX_BYTES = 8_000_000
def get(url, headers=None):
    for attempt in range(2):
        try:
            with urlopen(Request(url, headers={"User-Agent": UA, "Accept-Encoding":"identity", **(headers or {})}), timeout=22) as r:
                raw = r.read(MAX_BYTES + 1)
            break
        except HTTPError as e:
            retry=e.headers.get("Retry-After")
            if attempt or e.code not in (429,503) or retry is None or not retry.isdigit() or int(retry)>30: raise
            time.sleep(max(1,int(retry)))
    if raw.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            raw=stream.read(MAX_BYTES+1)
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("empty or oversized response")
    return raw

def metric(name, unit, values, now, max_age, source_type="observed", min_points=1):
    rows = {}
    for stamp, value in values:
        d = date.fromisoformat(stamp)
        v = float(value)
        if not math.isfinite(v) or d > now.date():
            raise ValueError("invalid value or future observation")
        if stamp in rows and rows[stamp] != v:
            raise ValueError("conflicting observation")
        rows[stamp] = v
    points = sorted(rows.items())
    if len(points) < min_points:
        raise ValueError("insufficient observations")
    age = (now.date()-date.fromisoformat(points[-1][0])).days
    return dict(name=name,unit=unit,kind=source_type,status="ok" if age<=max_age else "stale",
                as_of=points[-1][0],value=points[-1][1],series=points[-4000:])

def fred(raw, now):
    reader=csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    spec={"DFEDTARU":("Fed target upper bound","%",7,365),"ICSA":("US initial jobless claims","claims",21,52),
          "CPIAUCSL":("US CPI index (SA)","index",70,24),
          "DCOILWTICO":("WTI spot price (EIA via FRED)","USD/bbl",14,90)}
    rows=list(reader)
    return {key:metric(name,unit,[(r["observation_date"],r[key]) for r in rows
             if r.get(key) not in (None,"",".") and r["observation_date"]<now.date().isoformat()],now,age,min_points=n)
            for key,(name,unit,age,n) in spec.items() if reader.fieldnames and key in reader.fieldnames}

def wb(raw,now):
    obj=json.loads(raw)
    if not isinstance(obj,list) or len(obj)!=2 or not isinstance(obj[1],list): raise ValueError("World Bank schema")
    result={}
    for country in ("USA","CHN","IND","WLD"):
        vals=[(r["date"]+"-12-31",r["value"]) for r in obj[1] if r["countryiso3code"]==country
              and r["value"] is not None and int(r["date"])<now.year and r.get("obs_status")!="F"]
        if vals: result[country]=metric(country+" real GDP growth","% annual",vals,now,900)
    if not result: raise ValueError("World Bank empty")
    return result

def imf(raw,now):
    data=json.loads(raw)["values"]["NGDP_RPCH"]
    # IMF publishes estimates/projections, not realized observations. Never use as resolution labels.
    result={}
    for c in ("USA","CHN","IND","WEOWORLD"):
        years=data.get(c,{})
        points=[(int(y),float(v)) for y,v in years.items() if now.year-2<=int(y)<=now.year+2 and v is not None]
        if points and all(math.isfinite(v) for _,v in points):
            result[c]=dict(name=c+" IMF real GDP growth",unit="% annual",kind="IMF estimate/projection",status="ok",
                           as_of="Retrieved "+now.date().isoformat(),value=dict(points).get(now.year),
                           projections=sorted(points))
    if not result: raise ValueError("IMF empty")
    return result

def gdelt(raw,now):
    timeline=json.loads(raw)["timeline"]
    if not isinstance(timeline,list) or len(timeline)!=1: raise ValueError("GDELT timeline")
    vals=[]
    for r in timeline[0]["data"]:
        d=r["date"][:8]; d=f"{d[:4]}-{d[4:6]}-{d[6:8]}"
        if d<now.date().isoformat() and 0<=float(r["value"])<=100: vals.append((d,r["value"]))
    return {"coverage":metric("Trade disruption coverage","% of indexed global news",vals,now,4,min_points=10)}

def eia(raw,now):
    from .sources import sheets
    from .energy_sources import normalize
    series=normalize("us",sheets(raw),now.date())
    return {"stocks":metric("US commercial crude stocks","thousand barrels",series.items(),now,14,min_points=52)}

def usgs(raw,now):
    obj=json.loads(raw); meta=obj["metadata"]; features=obj["features"]
    generated=parse_time(meta["generated"])
    if obj["type"]!="FeatureCollection" or meta["count"]!=len(features) or meta["status"]!=200 or not 0<=(now-generated).total_seconds()<=7200:
        raise ValueError("incomplete or stale USGS feed")
    days={ (now.date()-timedelta(days=i)).isoformat():0 for i in range(1,29)}
    seen=set()
    for f in features:
        ident=f["id"]; p=f["properties"]; t=parse_time(p["time"])
        if ident in seen or t>generated: raise ValueError("duplicate or future earthquake")
        seen.add(ident)
        if p["type"]=="earthquake" and float(p["mag"])>=4.5 and t.date().isoformat() in days: days[t.date().isoformat()]+=1
    return {"quakes":metric("Global M4.5+ earthquakes","events/day",days.items(),now,2,min_points=28)}

def coinbase(raw,now):
    rows=json.loads(raw)
    vals=[]
    for row in rows:
        from datetime import datetime, timezone
        dt=datetime.fromtimestamp(row[0],timezone.utc)
        if dt.date()<now.date():
            if row[4]<=0 or not row[1]<=row[4]<=row[2]: raise ValueError("invalid candle")
            vals.append((dt.date().isoformat(),row[4]))
    return {"btc":metric("BTC-USD daily close","USD",vals,now,3,min_points=30)}

def sentinel(raw,now):
    rows=json.loads(raw)["value"]
    if not rows: raise ValueError("no catalogue acquisitions")
    ids=set(); dates=[]
    for r in rows:
        stamp=parse_time(r["ContentDate"]["Start"])
        if not r["Name"].startswith("S1") or r["Id"] in ids or stamp>now: raise ValueError("invalid Sentinel metadata")
        ids.add(r["Id"]);dates.append(stamp)
    return {"catalogue":dict(name="Sentinel-1 catalogue (latest bounded page)",unit="products in page",
            kind="acquisition metadata only",status="ok" if (now-max(dates)).total_seconds()<7*86400 else "stale",
            value=len(ids),as_of=iso(max(dates)),product_ids=sorted(ids))}

def firms(raw,now):
    reader=csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    if not {"latitude","longitude","acq_date","acq_time"}<=set(reader.fieldnames or []): raise ValueError("FIRMS schema")
    counts={}
    for r in reader:
        d=date.fromisoformat(r["acq_date"])
        if d>now.date() or not -90<=float(r["latitude"])<=90 or not -180<=float(r["longitude"])<=180: raise ValueError("invalid fire detection")
        if d<now.date(): counts[d.isoformat()]=counts.get(d.isoformat(),0)+1
    if not counts: raise ValueError("No complete day with detections")
    return {"hotspots":metric("VIIRS active-fire detections (California region)","detections/day",counts.items(),now,3)}

def sec(raw,now):
    ob=json.loads(raw); recent=ob["filings"]["recent"]
    result={}
    rows=[(date.fromisoformat(d),f) for d,f in zip(recent["filingDate"],recent["form"],strict=True)]
    if any(d>now.date() for d,_ in rows): raise ValueError("future SEC filing")
    for form in ("8-K","10-Q","10-K"):
        dates=[d for d,f in rows if f==form]
        if dates: result[form]=dict(name=f"{ob['name']} latest {form}",value=len(dates),unit="filings in recent array",
                kind="SEC filing metadata",status="ok",as_of=max(dates).isoformat())
    if not result: raise ValueError("empty SEC filing list")
    return result

def statcan(raw,now):
    payload=json.loads(raw)
    records=payload if isinstance(payload,list) else [payload]
    if len(records)!=1 or records[0].get("status")!="SUCCESS":raise ValueError("StatCan status")
    obj=records[0]["object"]
    if int(obj["vectorId"])!=41690973 or int(obj["productId"])!=18100004:raise ValueError("wrong StatCan vector")
    vals=[]
    for r in obj["vectorDataPoint"]:
        if r.get("value") is None:continue
        d=date.fromisoformat(r.get("refPerRaw") or r["refPer"])
        if d.day!=1 or float(r["value"])<=0:raise ValueError("invalid CPI observation")
        if d<now.date():vals.append((d.isoformat(),r["value"]))
    return {"cpi_nsa":metric("Canada all-items CPI (not seasonally adjusted)","index",vals,now,70,min_points=120)}

def collect(now=utc_now,fetch=get):
    t=now()
    # Each request uses a fixed provider endpoint and bounded schema; key never serialized.
    sources=[
      ("FRED","https://fred.stlouisfed.org/graph/fredgraph.csv",fred,None),
      ("Statistics Canada","https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorByReferencePeriodRange?"+urlencode({"vectorIds":'"41690973"',"startRefPeriod":"2010-01-01","endReferencePeriod":t.date().isoformat()}),statcan,None),
      ("World Bank","https://api.worldbank.org/v2/country/USA;CHN;IND;WLD/indicator/NY.GDP.MKTP.KD.ZG?format=json&per_page=100&date=2010:"+str(t.year),wb,None),
      ("IMF","https://www.imf.org/external/datamapper/api/v2/NGDP_RPCH/USA/CHN/IND/WEOWORLD",imf,None),
      ("GDELT","https://api.gdeltproject.org/api/v2/doc/doc?"+urlencode({"query":"(\"supply chain disruption\" OR \"trade tariffs\")","mode":"timelinevol","format":"json","timespan":"30d"}),gdelt,None),
      ("EIA","https://www.eia.gov/dnav/pet/hist_xls/WCESTUS1w.xls",eia,None),
      ("USGS","https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_month.geojson",usgs,None),
      ("Coinbase Exchange","https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400",coinbase,None),
      ("Copernicus Sentinel-1","https://catalogue.dataspace.copernicus.eu/odata/v1/Products?"+urlencode({"$filter":"Collection/Name eq 'SENTINEL-1' and ContentDate/Start gt "+iso(t-timedelta(days=7)),"$orderby":"ContentDate/Start desc","$top":"40","$select":"Id,Name,ContentDate"}),sentinel,None),
    ]
    key=os.getenv("FIRMS_MAP_KEY")
    agent=os.getenv("SEC_USER_AGENT")
    results=[
      dict(provider="Metaculus",status="permission_required",url="https://www.metaculus.com/api/",reason="API authentication and written model-development permission required; no data retrieved.",metrics={}),
    ]
    if key: sources.append(("NASA FIRMS","https://firms.modaps.eosdis.nasa.gov/api/area/csv/"+quote(key,safe="")+"/VIIRS_SNPP_NRT/-125,32,-114,42/3",firms,None))
    else: results.append(dict(provider="NASA FIRMS",status="configuration_required",url="https://firms.modaps.eosdis.nasa.gov/api/area",reason="FIRMS_MAP_KEY secret required",metrics={}))
    if agent and "@" in agent: sources.append(("SEC EDGAR","https://data.sec.gov/submissions/CIK0001045810.json",sec,{"User-Agent":agent}))
    else: results.append(dict(provider="SEC EDGAR",status="configuration_required",url="https://www.sec.gov/about/webmaster-frequently-asked-questions",reason="SEC_USER_AGENT secret with approved project contact required",metrics={}))
    def one(spec):
        provider,url,parser,headers=spec
        public_url="https://firms.modaps.eosdis.nasa.gov/api/area" if provider=="NASA FIRMS" else url
        row=dict(provider=provider,url=public_url,status="unavailable",metrics={})
        try:
            if provider=="FRED":
                vals={}; digests={}; errors={}
                for series in ("DFEDTARU","ICSA","CPIAUCSL","DCOILWTICO"):
                    try:
                        raw=fetch(url+"?"+urlencode({"id":series,"cosd":"2010-01-01"}),headers)
                        metric_set=parser(raw,now())
                        if series not in metric_set: raise ValueError("wrong FRED series")
                        vals.update(metric_set);digests[series]=sha256(raw).hexdigest()
                    except Exception as exc: errors[series]=f"HTTP {exc.code}" if isinstance(exc,HTTPError) else type(exc).__name__
                received=now()
                row.update(series_hashes=digests,errors=errors,status="ok" if len(vals)==4 and all(m["status"]=="ok" for m in vals.values()) else "partial" if vals else "unavailable",
                           retrieved_at=iso(received),sha256=sha256(json.dumps(digests,sort_keys=True).encode()).hexdigest(),metrics=vals)
                return row
            raw=fetch(url,headers)
            received=now()
            vals=parser(raw,received)
            if not vals: raise ValueError("no valid metrics")
            row.update(status="ok" if all(m["status"]=="ok" for m in vals.values()) else "partial",
                       retrieved_at=iso(received),sha256=sha256(raw).hexdigest(),metrics=vals)
        except Exception as exc:
            row["reason"]=f"HTTP {exc.code}" if isinstance(exc,HTTPError) else type(exc).__name__
        return row
    with ThreadPoolExecutor(max_workers=4) as pool: results+=list(pool.map(one,sources))
    return sorted(results,key=lambda r:r["provider"])
