"""Read-only prediction-market intelligence. No keys, wallets or order endpoints."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
import math
import re
import time
from threading import Lock
from urllib.error import HTTPError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

POLY="https://gamma-api.polymarket.com"
KALSHI="https://external-api.kalshi.com/trade-api/v2"
MANIFOLD="https://api.manifold.markets/v0"
PROVIDERS=("Polymarket","Kalshi","Manifold")
TOPICS={
    "Economy":r"\b(inflation|recession|cpi|gdp|unemployment|jobless|jobs report|payrolls?|fed rate|fed decision|fed meeting|fed cut|fed hike|fed chair|federal funds|federal reserve|interest rate|rate cut|rate hike|fomc|fed funds|central bank|consumer price)\b",
    "Energy":r"\b(brent|wti|crude oil|oil price|oil prices|oil production|natural gas|gasoline|electricity|energy prices?|oil inventory|nuclear power)\b",
    "Trade":r"\b(tariff[s]?|trade war|trade deal|trade agreement|supply chain|shipping|freight|container port|export controls?|import duties|export ban)\b",
    "Technology":r"\b(artificial intelligence|agi|semiconductors?|chip export|ai model|ai regulation|ai act|gpt-[0-9]|quantum computing|data center[s]?)\b",
}
# Narrow research scope; do not surface violent, personal, entertainment or sports contracts.
EXCLUDE=re.compile(r"\b(assassinat\w*|kill\w*|death\w*|dead|shoot\w*|massacre\w*|attack\w*|bomb\w*|casualt\w*|invasion\w*|military|war\b(?!\s+trade)|nba|nfl|mlb|nhl|uefa|fifa|soccer|football|basketball|matchup|vs\.|album|oscar|grammy|celebrity|parlay|sex\w*|suicide\w*|rape\w*|porn\w*|my |i will|i get|i buy)\b",re.I)
TERMS=("inflation","recession","Federal Reserve","Fed decision","oil prices","crude oil","Brent","natural gas","tariffs","shipping","artificial intelligence","semiconductor")
MAX_PER_PROVIDER=24
_REQUEST_LOCKS={base:Lock() for base in (POLY,KALSHI,MANIFOLD)}
_LAST_REQUEST={}


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.isoformat().replace("+00:00","Z")


def parse_time(v):
    if isinstance(v,(int,float)) and not isinstance(v,bool):
        return datetime.fromtimestamp(v/1000,timezone.utc)
    if not isinstance(v,str): raise ValueError("Missing clock")
    d=datetime.fromisoformat(v.replace("Z","+00:00"))
    if d.tzinfo is None: raise ValueError("Missing timezone")
    return d.astimezone(timezone.utc)


def num(v):
    try:
        if isinstance(v,bool): return None
        n=float(v)
        return n if math.isfinite(n) else None
    except (ValueError,TypeError,OverflowError): return None


def probability(v):
    n=num(v)
    if n is None or not 0<=n<=1: raise ValueError("Invalid probability")
    return n


def optional_nonnegative(v):
    n=num(v)
    return n if n is not None and n>=0 else None


def topic(title):
    if not isinstance(title,str) or not 3<=len(title)<=300 or EXCLUDE.search(title): return None
    for domain,pattern in TOPICS.items():
        if re.search(pattern,title,re.I): return domain
    return None


def canonical_hash(*values):
    return sha256(json.dumps(values,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()


def safe_id(v):
    s=str(v)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,160}",s) or s=="None":
        raise ValueError("Invalid source identifier")
    return s


def array(v):
    return json.loads(v) if isinstance(v,str) else v


def request(base,path,params=None):
    url=base+path+("?" + urlencode(params) if params else "")
    req=Request(url,headers={"User-Agent":"Rehoboam-Research/1.0 (public read-only market snapshots)","Accept":"application/json"})
    for attempt in range(2):
        with _REQUEST_LOCKS[base]:
            wait=.22-(time.monotonic()-_LAST_REQUEST.get(base,0))
            if wait>0: time.sleep(wait)
            _LAST_REQUEST[base]=time.monotonic()
        try:
            with urlopen(req,timeout=15) as response:
                data=response.read(12_000_001)
                if len(data)>12_000_000: raise ValueError("Response exceeds byte budget")
                if not response.geturl().startswith(base+"/"): raise ValueError("Unexpected redirect")
                return json.loads(data)
        except HTTPError as e:
            if attempt or e.code not in (429,500,502,503,504): raise
            retry=num(e.headers.get("Retry-After")) or 2
            if retry>5: raise
            time.sleep(max(1,retry))


def rules_hash(provider,m,title,close):
    if provider=="Polymarket":
        rules=m.get("description")
    elif provider=="Kalshi":
        rules=[m.get("rules_primary"),m.get("rules_secondary"),m.get("yes_sub_title"),m.get("no_sub_title")]
        if not isinstance(rules[0],str) or not rules[0].strip(): return None
    else:
        rules=m.get("description") or m.get("descriptionMarkdown") or m.get("descriptionJson")
    if not rules: return None
    return canonical_hash(provider,title,close,rules)


def poly_values(m):
    labels=array(m.get("outcomes"))
    prices=array(m.get("outcomePrices"))
    if not isinstance(labels,list) or not isinstance(prices,list) or len(labels)!=2 or len(prices)!=2:
        raise ValueError("Not binary")
    if {str(x).lower() for x in labels}!={"yes","no"}: raise ValueError("Not yes/no")
    p={str(x).lower():probability(v) for x,v in zip(labels,prices)}
    if abs(p["yes"]+p["no"]-1)>.03: raise ValueError("Incoherent quotes")
    return p


def normalize(provider,m,observed,require_open=True):
    """Return one research quote. Event titles are untrusted strings, not code."""
    if provider=="Polymarket":
        ident=safe_id(m.get("id")); title=m.get("question")
        close=parse_time(m.get("endDate") or m.get("endDateIso"))
        p=poly_values(m)["yes"]
        if require_open and (m.get("active") is not True or m.get("closed") is not False or m.get("archived") is True
                            or m.get("acceptingOrders") is False or m.get("umaResolutionStatus") not in (None,"","initialized")):
            raise ValueError("Not open")
        bid,ask=num(m.get("bestBid")),num(m.get("bestAsk"))
        basis="Gamma YES outcome price"
        # Gamma bestBid/bestAsk refer to YES for standard YES-first markets.
        if str(array(m.get("outcomes"))[0]).lower()!="yes": bid=ask=None
        vol=optional_nonnegative(m.get("volume24hr")); liq=optional_nonnegative(m.get("liquidityNum",m.get("liquidity")))
        units="USD (provider reported)"; endpoint=POLY+"/markets/"+ident
    elif provider=="Kalshi":
        ident=safe_id(m.get("ticker")); title=m.get("title")
        if m.get("market_type") not in ("binary",None): raise ValueError("Not binary")
        subtitle=m.get("yes_sub_title")
        if subtitle and isinstance(subtitle,str) and subtitle.casefold() not in str(title).casefold() and subtitle.casefold() not in ("yes","no"):
            title=f"{title} — {subtitle}"
        close=parse_time(m.get("close_time"))
        if require_open and (m.get("status") not in ("active","open") or m.get("result")): raise ValueError("Not open")
        bid,ask=num(m.get("yes_bid_dollars")),num(m.get("yes_ask_dollars"))
        if not (bid is not None and ask is not None and 0<bid<=ask<1):
            if require_open: raise ValueError("No two-sided quote")
            p=0.5
        else: p=(bid+ask)/2
        basis="YES bid/ask midpoint"
        vol=optional_nonnegative(m.get("volume_24h_fp",m.get("volume_24h")))
        liq=None; units="contracts (24h volume)"; endpoint=KALSHI+"/markets/"+ident
    elif provider=="Manifold":
        ident=safe_id(m.get("id")); title=m.get("question")
        if m.get("outcomeType")!="BINARY" or m.get("visibility")=="unlisted": raise ValueError("Not public binary")
        close=parse_time(m.get("closeTime"))
        if require_open and m.get("isResolved") is not False: raise ValueError("Not open")
        p=probability(m.get("probability"))
        basis="Community probability"
        bid=ask=None
        vol=optional_nonnegative(m.get("volume24Hours")); liq=optional_nonnegative(m.get("totalLiquidity"))
        units="provider units (not USD comparable)"; endpoint=MANIFOLD+"/market/"+ident
    else: raise ValueError("Unknown provider")
    domain=topic(title)
    if domain is None: raise ValueError("Outside research scope")
    if require_open and not observed<close<=observed+timedelta(days=730): raise ValueError("Not in horizon")
    if not (bid is not None and ask is not None and 0<=bid<=ask<=1): bid=ask=None
    close=iso(close)
    return dict(id=f"{provider}:{ident}",provider=provider,source_id=ident,title=title,domain=domain,
                probability=round(p,6),basis=basis,bid=bid,ask=ask,spread=round(ask-bid,6) if bid is not None else None,
                volume_24h=vol,liquidity=liq,units=units,observed_at=iso(observed),close_at=close,
                endpoint=endpoint,terms_hash=rules_hash(provider,m,title,close))


def outcome(provider,m):
    if provider=="Polymarket":
        if m.get("closed") is not True or m.get("umaResolutionStatus")!="resolved": return None
        values=poly_values(m)
        if values=={"yes":1.0,"no":0.0}: return 1
        if values=={"yes":0.0,"no":1.0}: return 0
        return None
    if provider=="Kalshi" and m.get("status") in ("finalized","settled"):
        return {"yes":1,"no":0}.get(m.get("result"))
    if provider=="Manifold" and m.get("isResolved") is True:
        return {"YES":1,"NO":0}.get(m.get("resolution"))
    return None


def detail(provider,ident,get=request):
    ident=safe_id(ident)
    if provider=="Polymarket": return get(POLY,"/markets/"+ident)
    if provider=="Kalshi": return get(KALSHI,"/markets/"+ident)["market"]
    return get(MANIFOLD,"/market/"+ident)


def error_code(exc):
    return f"HTTP {exc.code}" if isinstance(exc,HTTPError) else type(exc).__name__

def discover(provider,get=request,now=utc_now):
    """Bounded queries; explicit failed queries; diverse selection within provider."""
    raw=[]; errors=[]; success=0
    def query(base,path,params,label,extract):
        nonlocal success
        try:
            data=get(base,path,params)
            records=extract(data)
            if not isinstance(records,list): raise ValueError("Unexpected response shape")
            raw.extend(records); success+=1
        except Exception as e: errors.append({"query":label,"error":error_code(e)})
    if provider=="Polymarket":
        for term in TERMS:
            query(POLY,"/public-search",{"q":term,"limit_per_type":15,"search_profiles":"false","search_tags":"false"},"search:"+term,
                  lambda d:[m for e in (d.get("events") or []) for m in (e.get("markets") or [])])
        query(POLY,"/markets",{"closed":"false","active":"true","limit":200,"order":"volume24hr","ascending":"false"},
              "active-volume",lambda d:d)
    elif provider=="Kalshi":
        series=[]
        for cat in ("Economics","Financials","Science and Technology","Climate and Weather","Companies"):
            try:
                response=get(KALSHI,"/series",{"category":cat,"include_volume":"true"})
                series.extend(response["series"]); success+=1
            except Exception as e: errors.append({"query":"series:"+cat,"error":error_code(e)})
        # Use diverse relevant series discovered through the official catalog.
        ranked=sorted([s for s in series if topic(s.get("title"))],key=lambda s:num(s.get("volume_fp")) or 0,reverse=True)
        seen=set(); lane={d:0 for d in TOPICS}
        for s in ranked:
            ident=safe_id(s["ticker"]); d=topic(s["title"])
            if ident in seen or lane[d]>=4: continue
            seen.add(ident);lane[d]+=1
            query(KALSHI,"/markets",{"series_ticker":ident,"status":"open","mve_filter":"exclude","limit":100},
                  "series:"+ident,lambda d:d["markets"])
        query(KALSHI,"/markets",{"status":"open","mve_filter":"exclude","limit":200},"active",lambda d:d["markets"])
    else:
        for term in TERMS:
            query(MANIFOLD,"/search-markets",{"term":term,"filter":"open","contractType":"BINARY","sort":"liquidity","limit":30},
                  "search:"+term,lambda d:d)
    observed=now()
    candidates={}
    for m in raw:
        try:
            q=normalize(provider,m,observed)
            candidates[q["id"]]=q
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError): continue
    ranks=sorted(candidates.values(),key=lambda q:(q["volume_24h"] or 0,q["liquidity"] or 0,q["id"]),reverse=True)
    chosen=[]; used=set()
    for d in TOPICS:
        for q in [q for q in ranks if q["domain"]==d][:6]:
            chosen.append(q);used.add(q["id"])
    chosen.extend(q for q in ranks if q["id"] not in used and len(chosen)<MAX_PER_PROVIDER)
    chosen=chosen[:MAX_PER_PROVIDER]
    # Confirm the exact current source record and resolution text for every retained observation.
    def confirm(q):
        try:
            m=detail(provider,q["source_id"],get)
            return normalize(provider,m,now()),None
        except Exception as e: return None,{"query":"detail:"+q["source_id"],"error":error_code(e)}
    confirmed=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for q,e in pool.map(confirm,chosen):
            if q: confirmed.append(q)
            else: errors.append(e)
    status="ok" if confirmed and not errors else "partial" if confirmed else "unavailable"
    return dict(provider=provider,status=status,retrieved_at=iso(now()),successful_queries=success,
                raw_candidates=len(raw),eligible=len(candidates),retained=len(confirmed),errors=errors),confirmed
