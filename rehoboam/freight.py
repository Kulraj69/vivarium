"""Weekly retail diesel. Every issued row is immutable except its first outcome."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from statistics import fmean
import json
import math
import sys

from .sources import download, sheets
from .live import save

AREAS = dict(NUS='United States', R10='East Coast', R20='Midwest',
             R30='Gulf Coast', R40='Rocky Mountain', R50='West Coast')
VERSION = 'diesel-v1'
WEEK = timedelta(days=7)


def code(area):
    return 'EMD_EPD2D_PTE_' + area + '_DPG'


def source(area):
    return 'https://www.eia.gov/dnav/pet/hist_xls/' + code(area) + 'w.xls'


def parse(area, book, today):
    rows = book['Data 1']
    if rows[1][1] != code(area) or 'Diesel' not in rows[2][1]:
        raise ValueError('unexpected diesel series: ' + str(rows[1][1])[:60])
    points = {}
    for row in rows[3:]:
        if not row[0] or row[1] in (None, '', 'NA', '-'):
            continue
        day = row[0].date()
        if day < date(2022, 6, 13):
            continue  # EIA sampling change
        price = float(row[1])
        if day > today or day.weekday() != 0 or not math.isfinite(price) or price <= 0:
            raise ValueError('invalid observation')
        if day in points:
            raise ValueError('duplicate Monday')
        points[day] = price
    dates = sorted(points)
    if len(dates) < 212 or any(b-a != WEEK for a,b in zip(dates, dates[1:])):
        raise ValueError('missing weekly release')
    return [(d.isoformat(), points[d]) for d in dates]


def estimate(values):
    # Compare two one-step forecasts using only 52 already observed targets.
    if len(values) < 54:
        raise ValueError('short origin')
    delta = [b-a for a,b in zip(values[-54:],values[-53:])]
    flat = sum(abs(x) for x in delta[1:])
    trend = sum(abs(b-a/2) for a,b in zip(delta,delta[1:]))
    use_trend = trend + 1e-9 < flat
    return dict(base=values[-1], price=round(values[-1]+(delta[-1]/2 if use_trend else 0),6),
                rule='half move' if use_trend else 'unchanged')


def replay(points):
    """One-step, expanding-origin replay on today's vintage. No future labels."""
    values = [v for _,v in points]
    errors, rows = [], []
    for i in range(max(54,len(points)-156),len(points)+1):
        trial = estimate(values[:i])
        if len(errors) >= 52:
            radius = sorted(errors[-52:])[41]  # 42nd smallest absolute error
            trial.update(radius=round(radius,6), origin=points[i-1][0])
        if i == len(points):
            return trial, rows
        if 'radius' in trial:
            rows.append(dict(**trial, target=points[i][0], actual=values[i]))
        errors.append(abs(trial['price']-values[i]))


def metrics(rows):
    done = [r for r in rows if 'actual' in r]
    if not done:
        return dict(n=0)
    error = lambda r,k: abs(r[k]-r['actual'])
    return dict(n=len(done), mae=fmean(error(r,'price') for r in done),
                flat_mae=fmean(error(r,'base') for r in done),
                coverage=fmean(error(r,'price') <= r['radius']+1e-9 for r in done),
                improved=sum(error(r,'price')+1e-9 < error(r,'base') for r in done))


def update(area, old, points, observed, digest):
    origin = points[-1][0]
    if origin < old.get('origin',''):
        raise ValueError('provider rolled back')
    rows = [dict(r) for r in old.get('issued',[])]
    lookup = dict(points)
    for r in rows:
        if 'actual' not in r and r['target'] in lookup:
            r.update(actual=lookup[r['target']], resolved=observed, result_hash=digest)
    model, history = replay(points)
    target = (date.fromisoformat(origin)+WEEK).isoformat()
    if observed[:10] < target and not any(r['target']==target for r in rows):
        rows.append(dict(**model,target=target,issued=observed,source_hash=digest))
    return dict(area=AREAS[area], series=code(area), source=source(area), digest=digest,
                origin=origin, observed=observed, status='ok' if observed[:10] < target else 'awaiting release',
                observations=points, issued=rows, forward=metrics(rows),
                replay=history, historical=metrics(history))


def run(root, fetch=download):
    path = root/'freight.json'
    report = json.loads(path.read_text()) if path.exists() else {'version':VERSION,'regions':{}}
    if report['version'] != VERSION:
        raise ValueError('incompatible ledger')
    failed = []
    for area in AREAS:
        old = report['regions'].get(area,{})
        try:
            data = fetch(source(area))
            now = datetime.now(timezone.utc)
            points = parse(area,sheets(data),now.date())
            result = update(area,old,points,now.isoformat(),sha256(data).hexdigest())
            report['regions'][area] = result
            print(area, result['origin'], result['status'],result['historical'])
        except Exception as exc:
            print('::warning::',area,type(exc).__name__,str(exc)[:100])
            failed.append(area)
            if old:
                old['status'] = 'source error'
    report.update(checked=datetime.now(timezone.utc).isoformat(),failed=failed)
    if not report['regions']:
        raise RuntimeError('no valid data')
    save(path,report)


if __name__ == '__main__':
    run(Path(sys.argv[1]))
