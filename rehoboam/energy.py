"""Matched Brent experiments. Independent optional arms never change the primary ledger."""
from datetime import date, datetime, timezone, timedelta
import json
from math import dist, isclose
from pathlib import Path
from statistics import fmean, pstdev
import sys
import time

from .energy_sources import collect
from .live import check, save, weights, digest
from .stress import features, hit, limits, LEAD

VERSION = 'energy-v1'
HORIZON = LEAD['energy']
ARMS = {'storage': ('cushing', 'us'),
        'flows': ('wti', 'production', 'imports', 'exports', 'runs', 'utilization')}


def fit(history, signals, name):
    """Construct features using trailing data only. Input rows are weekly and contiguous."""
    dates = [d for d, _ in history]
    prices = [v for _, v in history]
    check(len(dates) >= 240 and all(date.fromisoformat(dates[i])-date.fromisoformat(dates[i-1])
                                   == timedelta(weeks=1) for i in range(1, len(dates))), 'invalid calendar')
    panel = {k: [signals[k][d] for d in dates] for k in ARMS[name]}
    if name == 'storage':
        drivers = [panel['cushing'], panel['us']]
    else:
        spread = [b-w for b, w in zip(prices, panel['wti'])]
        balance = [p+i-e-r for p, i, e, r in zip(panel['production'], panel['imports'],
                                                  panel['exports'], panel['runs'])]
        drivers = [spread, balance, panel['utilization']]
    xs = []
    for i in range(len(dates)):
        if i < 24:
            xs.append(None)
            continue
        price = features(prices[i-23:i+1])
        other = []
        for driver in drivers:
            window = driver[i-24:i+1]
            delta = [b-a for a, b in zip(window, window[1:])]
            other.append((delta[-1]-fmean(delta))/(pstdev(delta) or 1))
        xs.append((price, price + tuple(other)))
    return xs


def experts(prices, xs, i):
    end = i-HORIZON+1
    pool = range(end-104, end)
    check(pool.start >= 24, 'short training set')
    labels = {j: hit(limits('energy', [prices[j]]), prices[j+HORIZON]) for j in pool}

    def avg(ids):
        return (1 + sum(labels[j] for j in ids))/(2+len(ids))

    def analog(arm):
        return avg(sorted(pool, key=lambda j: dist(xs[i][arm], xs[j][arm]))[:20])
    return [avg(pool), avg(list(pool)[-12:]), analog(0)], analog(1)


def compare(w, primary, alternative):
    control = sum(a*b for a, b in zip(w, primary))
    return control, control + w[2]*(alternative-primary[2])


def score(rows):
    settled = [r for r in rows if 'y' in r]
    if not settled:
        return dict(n=0, control=None, candidate=None, gain=None)
    a, b = [fmean((r[k]-r['y'])**2 for r in settled) for k in ('control','candidate')]
    return dict(n=len(settled), control=a, candidate=b, gain=a-b)


def replay(history, xs):
    prices = [v for _, v in history]
    rows = []
    for i in range(len(prices)-104-HORIZON, len(prices)-HORIZON):
        primary, alt = experts(prices, xs, i)
        w = weights(rows[:max(0,len(rows)-HORIZON+1)])
        a, b = compare(w, primary, alt)
        actual = prices[i+HORIZON]
        bounds = limits('energy', [prices[i]])
        rows.append(dict(origin=history[i][0], target=history[i+HORIZON][0], control=a,
                         candidate=b, experts=primary, y=hit(bounds, actual), actual=actual))
    return [{k:v for k,v in row.items() if k != 'experts'} for row in rows]


def advance(ledger, base, sources, series, now):
    check(ledger['version'] == VERSION and ledger.get('checked',0) <= now, 'invalid energy ledger')
    ledger.update(checked=now, sources=sources)
    history = base.get('history', [])
    official = {r['target']: r for r in base['rows']}
    today = datetime.fromtimestamp(now, timezone.utc).date()
    for name, keys in ARMS.items():
        arm = ledger['arms'].setdefault(name, dict(rows=[]))
        for row in arm['rows']:
            source = official.get(row['target'])
            if not source or 'y' in row:
                continue
            check(row['control'] == source['p'] and row['limits'] == source['limits'],
                  'primary forecast changed')
            if 'y' in source:
                row.update({k: source[k] for k in ('y','actual','resolved','resolution_hash')})
            elif source.get('expired'):
                row['expired'] = True
        if base.get('status') != 'ok' or not history or not official:
            arm['status'] = 'Brent unavailable'
            continue
        row = base['rows'][-1]
        origin = history[-1][0]
        missing = [k for k in keys if k not in series or origin not in series[k]]
        if missing:
            arm['status'] = 'Waiting for ' + ', '.join(missing)
            continue
        # Allow a newer EIA release in another series, but never use it for an older origin.
        aligned = [pair for pair in history if all(pair[0] in series[k] for k in keys)]
        if len(aligned)<240 or aligned != history[-len(aligned):]:
            arm['status'] = 'Incomplete alignment'
            continue
        xs = fit(aligned, series, name)
        arm.update(replay=replay(aligned, xs), replay_asof=origin, status='ok')
        if any(r['target']==row['target'] for r in arm['rows']):
            continue
        if (not row['issued'] <= now or row['asof'] != origin or 'y' in row or
                date.fromisoformat(row['start']) <= today or row['issue_hash'] != base['hash']):
            arm['status'] = 'No matching open issue'
            continue
        prices = [v for _,v in aligned]
        primary, alt = experts(prices, xs, len(prices)-1)
        control, candidate = compare(row['weights'], primary, alt)
        if not isclose(control, row['p'], abs_tol=1e-12):
            arm['status'] = 'Primary reproduction failed'
            continue
        arm['rows'].append(dict(target=row['target'], start=row['start'], origin=origin,
                                issued=now, primary_issued=row['issued'], control=row['p'],
                                limits=row['limits'], candidate=candidate, analog=alt,
                                inputs={k:series[k][origin] for k in keys},
                                digests={k:sources[k]['digest'] for k in keys},
                                evidence=digest([aligned,[[series[k][d] for d,_ in aligned] for k in keys]])))
    return ledger


def report(ledger):
    arms = {}
    for name, arm in ledger['arms'].items():
        arms[name] = dict(status=arm['status'], live=score(arm['rows']), rows=arm['rows'][-24:],
                          replay=score(arm.get('replay',[])), replay_asof=arm.get('replay_asof'))
    return dict(version=VERSION, sources=ledger['sources'], checked=ledger['checked'], arms=arms)


def run(folder):
    path = folder/'energy-ledger.json'
    check(path.exists() or not (folder/'energy.json').exists(), 'missing energy ledger')
    ledger = json.loads(path.read_text()) if path.exists() else dict(version=VERSION,arms={})
    base = json.loads((folder/'stress-ledger.json').read_text())['feeds']['energy']
    sources, series = collect(ledger.get('sources', {}))
    for key, s in sources.items():
        print('INPUT', key, s['status'], s.get('asof'))
    advance(ledger, base, sources, series, int(time.time()))
    summary = report(ledger)
    for name, arm in summary['arms'].items():
        print('EXPERIMENT', name, arm['status'], arm['live'], arm['replay'], len(arm['rows']))
    save(path, ledger)
    save(folder/'energy.json', summary)
    save(folder/'energy-inputs.json', dict(checked=ledger['checked'],series=series,
                                          brent=base.get('history',[])))


if __name__ == '__main__':
    run(Path(sys.argv[1]))
