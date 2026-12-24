"""Slow-path sidecar. Never perform I/O from the event replay loop."""
from datetime import date, datetime, timedelta, timezone
import json
import math
from pathlib import Path
import sys
import time

from .live import check, digest, save
from .sources import download

URL = 'https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/energy-ledger.json'
TTL = 12*3600
REQUIRED = {'storage':('cushing','us'), 'flows':('wti','production','imports','exports','runs','utilization')}


def snapshot(data, observed, previous=None):
    check(data['version']=='energy-v1','unknown version')
    checked = data['checked']
    check(type(checked) is int and 0<=observed-checked<TTL,'old or future report')
    previous = previous or {}
    check(checked>=previous.get('checked',0),'report regressed')
    today = datetime.fromtimestamp(observed,timezone.utc).date()
    available = {}
    for key, names in REQUIRED.items():
        arm = data['arms'][key]
        if arm.get('status')!='ok' or not arm.get('rows'):
            continue
        row = arm['rows'][-1]
        start, target, origin = [date.fromisoformat(row[k]) for k in ('start','target','origin')]
        check(start==origin+timedelta(days=15) and target==origin+timedelta(days=21)
              and target.weekday()==4,'invalid calendar')
        cutoff = int(datetime.combine(start,datetime.min.time(),tzinfo=timezone.utc).timestamp())
        if start<=today or 'y' in row or row.get('expired'):
            continue
        check(row['primary_issued']<=row['issued']<=checked and row['issued']<cutoff,'invalid issue')
        check(all(type(row[k]) in (float,int) and math.isfinite(row[k]) and 0<=row[k]<=1
                  for k in ('control','candidate')), 'invalid probability')
        if any(data['sources'][k]['status']!='ok' or data['sources'][k]['asof']<row['origin']
               or not 0<=checked-data['sources'][k]['fetched']<TTL for k in names):
            continue
        available[key]={k:row[k] for k in ('origin','target','start','primary_issued','issued',
                                            'control','candidate','evidence')}
    if len(available)>1:
        a,b=available.values()
        check(all(a[k]==b[k] for k in ('origin','target','control','primary_issued')),'mismatched issues')
    expiry = checked+TTL
    if available:
        expiry=min(expiry,cutoff)
    status = 'ready' if len(available)==2 else 'partial' if available else 'unavailable'
    fields=dict(version='risk-context-v1',status=status,arms=available)
    key=digest(fields)
    same = previous.get('event_id')==key
    return dict(**fields,event_id=key,checked=checked,observed=observed,expires=expiry,
                first_seen=previous['first_seen'] if same else observed)


def publish(path, fetch=download, clock=time.time):
    previous=json.loads(path.read_text()) if path.exists() else {}
    try:
        raw=fetch(URL)
        state=snapshot(json.loads(raw),int(clock()),previous)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError,OverflowError) as exc:
        now=int(clock())
        state=dict(version='risk-context-v1',status='unavailable',arms={},
                   observed=now,checked=previous.get('checked',0),expires=now,
                   event_id=digest(['unavailable',type(exc).__name__]))
        save(path,state)
        raise
    save(path,state)
    print(state['status'],state['event_id'],state['expires'])


if __name__=='__main__':
    path=Path(sys.argv[1])
    path.parent.mkdir(parents=True,exist_ok=True)
    publish(path)
