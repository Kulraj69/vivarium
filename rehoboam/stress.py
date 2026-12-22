"""Prospective stress thresholds on heterogeneous release calendars."""
from calendar import monthrange
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import fmean, pstdev
import sys
import time

from .live import check, save, weights, InvalidFeed
from .sources import URLS, sheets, download

VERSION = 'stress-v1'
# Lead from the latest completed source period, in source periods.
LEAD = dict(economy=3, energy=3, geopolitics=2, supply=2)
MAX_AGE = dict(economy=14, energy=14, geopolitics=7, supply=45)
WEEKDAY = dict(economy=5, energy=4, geopolitics=6)


def shift(key, d, n):
    if key != 'supply':
        return d + timedelta(weeks=n)
    year, m = divmod(d.year*12 + d.month-1 + n, 12)
    return date(year, m+1, monthrange(year,m+1)[1])


def normalize(key, book, today):
    """Only use complete daily groups and consecutive reporting periods."""
    if key == 'economy':
        rows = book['csv']
        check(rows[0][:2] == ['observation_date','ICSA'], 'wrong claims header')
        raw = [(date.fromisoformat(r[0]), r[1]) for r in rows[1:] if r and r[1] not in ('','.')]
    elif key == 'energy':
        rows = book['Data 1']
        check(rows[1][1] == 'RBRTE' and 'Weekly' in rows[2][1], 'wrong Brent series')
        raw = [(r[0].date(), r[1]) for r in rows[3:] if r[0] and r[1] not in ('',None)]
    elif key == 'geopolitics':
        rows = book['Sheet1']
        check(rows[0][0]=='DAY' and rows[0][2]=='GPRD','wrong GPR series')
        raw = [(datetime.strptime(str(r[0]).split('.')[0],'%Y%m%d').date(),r[2])
               for r in rows[1:] if r[0] and r[2] not in ('',None)]
    else:
        rows = book['GSCPI Monthly Data']
        check(tuple(rows[0][:2]) == ('Date','GSCPI'), 'wrong pressure series')
        raw = [(r[0].date() if isinstance(r[0],datetime) else datetime.strptime(r[0],'%d-%b-%Y').date(),r[1])
               for r in rows[1:] if r[0] and r[1] is not None]
    series = {}
    for d,v in raw:
        if d >= today:
            continue
        v = float(v)
        check(math.isfinite(v) and (key=='supply' or v>=0), 'invalid observation')
        check(series.get(d,v) == v, 'conflicting release values')
        series[d] = v
    if key=='geopolitics':
        weekly = {}
        for d in series:
            if d.weekday() == 6:
                days = [d-timedelta(days=j) for j in range(7)]
                if all(t in series for t in days):
                    weekly[d] = fmean(series[t] for t in days)
        series = weekly
    check(len(series)>=280,'short history')
    last = max(series)
    if key!='supply':
        check(last.weekday()==WEEKDAY[key], 'unexpected reporting day')
    check((today-last).days<=MAX_AGE[key], 'release overdue')
    dates = [shift(key,last,i) for i in range(-279,1)]
    check(all(t in series for t in dates), 'gap in reporting periods')
    return [(d,series[d]) for d in dates]


def limits(key, prefix):
    if key=='energy':
        return [prefix[-1]*9/10,prefix[-1]*11/10]
    if key=='economy':
        return [None,115*fmean(prefix[-4:])/100]
    if key=='geopolitics':
        return [None,sorted(prefix[-104:])[math.ceil(.9*104)-1]]
    return [None,1.0]


def hit(bounds, v):
    lo,hi = bounds
    return int(v>=hi or (lo is not None and v<=lo))


def features(prefix):
    trailing = prefix[-24:]
    scale = pstdev(trailing) or 1
    return ((prefix[-1]-fmean(trailing))/scale, (prefix[-1]-prefix[-4])/scale)


def estimates(key, values):
    """Every label used here is already visible at this origin."""
    lead = LEAD[key]
    x = features(values)
    examples = []
    for i in range(max(103,len(values)-lead-104),len(values)-lead):
        prior = values[:i+1]
        examples.append((math.dist(x,features(prior)),hit(limits(key,prior),values[i+lead])))
    def smooth(pairs):
        return (1+sum(y for _,y in pairs))/(2+len(pairs))
    return [smooth(examples),smooth(examples[-12:]),smooth(sorted(examples,key=lambda p:p[0])[:20])]


def forecast(key, values, rows):
    w = weights(rows)
    p = estimates(key,values)
    return dict(p=sum(a*b for a,b in zip(w,p)),experts=p,weights=w,limits=limits(key,values))


def replay(key, values):
    # A reconstruction from today's vintage, never added to prospective results.
    n = 52 if key!='supply' else 24
    earlier = []
    lead = LEAD[key]
    for i in range(len(values)-n-lead,len(values)-lead):
        # An earlier origin j resolves at j + lead, so exclude the latest lead-1.
        r = forecast(key,values[:i+1],earlier[:max(0,len(earlier)-lead+1)])
        r['y'] = hit(r['limits'], values[i+lead])
        earlier.append(r)
    return dict(n=n,events=sum(r['y'] for r in earlier),
                loss=fmean((r['p']-r['y'])**2 for r in earlier),
                baseline=fmean((r['experts'][0]-r['y'])**2 for r in earlier))


def advance(key, old, observations, now, source_hash):
    stream = deepcopy(old)
    dates,vals = zip(*observations)
    asof = dates[-1]
    today = datetime.fromtimestamp(now,timezone.utc).date()
    check(asof<today and (not old.get('asof') or asof.isoformat()>=old['asof']), 'older release')
    rows = stream['rows']
    index = dict(observations)
    for row in rows:
        target = date.fromisoformat(row['target'])
        if 'y' in row or row.get('expired'):
            continue
        if target<dates[0]:
            row['expired'] = True
        elif target in index:
            actual = index[target]
            y = hit(row['limits'],actual)
            e = y-row['p']
            row.update(y=y, actual=actual, resolved=now, residual=e, surprise=abs(e)>=.75,
                       loss=e**2,baseline_loss=(y-row['experts'][0])**2,resolution_hash=source_hash)
    target = shift(key,asof,LEAD[key])
    start = shift(key,target,-1)+timedelta(days=1)
    if start>today and not any(r['target']==target.isoformat() for r in rows):
        rows.append(dict(issued=now,asof=asof.isoformat(),start=start.isoformat(),target=target.isoformat(),
                         issue_hash=source_hash,latest=vals[-1],**forecast(key,vals,rows)))
    if old.get('hash')!=source_hash:
        stream['replay'] = replay(key,vals)
    stream.update(status='ok' if rows and rows[-1]['target']==target.isoformat() else 'window missed',
                  hash=source_hash,received=now,asof=asof.isoformat(),
                  history=[[d.isoformat(),v] for d,v in observations])
    return stream


def report(ledger):
    result = dict(version=VERSION,checked=ledger['checked'],feeds={})
    for key, f in ledger['feeds'].items():
        scored=[r for r in f['rows'] if 'y' in r]
        result['feeds'][key] = dict(
            **{k:v for k,v in f.items() if k not in ('history','rows')},
            history=f.get('history',[])[-52:],rows=f['rows'][-24:],n=len(scored),
            weights=weights(scored),surprises=sum(r['surprise'] for r in scored),
            loss=fmean(r['loss'] for r in scored) if scored else None,
            baseline=fmean(r['baseline_loss'] for r in scored) if scored else None,
            drift=len(scored)>=12 and fmean(r['loss']-r['baseline_loss'] for r in scored[-12:])>.05)
    return result


def run(root, fetch=download):
    path = root/'stress-ledger.json'
    check(path.exists() or not (root/'stress.json').exists(),'missing ledger')
    ledger = json.loads(path.read_text()) if path.exists() else dict(version=VERSION,feeds={},checked=0)
    check(ledger['version']==VERSION and ledger['checked']<=time.time(),'incompatible ledger')
    for key,url in URLS.items():
        old = ledger['feeds'].setdefault(key,dict(rows=[]))
        try:
            data = fetch(url)
            now = int(time.time())
            obs = normalize(key,sheets(data),datetime.fromtimestamp(now,timezone.utc).date())
            stream = advance(key,old,obs,now,sha256(data).hexdigest())
            ledger['feeds'][key] = stream
            print('RELEASE',key,stream['asof'],stream['status'],len(stream['rows']))
        except Exception as exc:
            old['status'] = str(exc) if isinstance(exc,InvalidFeed) else 'source unavailable'
            print('SOURCE ERROR',key,type(exc).__name__,repr(str(exc)[:120]))
            print('::warning::'+key+' '+old['status'])
    ledger['checked'] = int(time.time())
    save(path,ledger)
    save(root/'stress.json',report(ledger))


if __name__=='__main__':
    run(Path(sys.argv[1]))
