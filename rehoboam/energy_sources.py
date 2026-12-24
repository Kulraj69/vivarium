"""Public oil inputs and macro context. Never read credentials or private exports here."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, timezone, timedelta
from hashlib import sha256
from math import isfinite
import time

from .live import check, InvalidFeed
from .sources import download, sheets


@dataclass(frozen=True)
class Source:
    code: str
    name: str
    unit: str
    provider: str = 'EIA'

    @property
    def url(self):
        if self.provider == 'FRED':
            return f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={self.code}'
        return f'https://www.eia.gov/dnav/pet/hist_xls/{self.code}w.xls'


CATALOG = {
    'cushing': Source('W_EPC0_SAX_YCUOK_MBBL', 'Cushing crude stocks', 'kb'),
    'us': Source('WCESTUS1', 'US commercial stocks', 'kb'),
    'wti': Source('RWTC', 'WTI crude', 'USD/bbl'),
    'production': Source('WCRFPUS2', 'US production', 'kb/d'),
    'imports': Source('WCRIMUS2', 'Crude imports', 'kb/d'),
    'exports': Source('WCREXUS2', 'Crude exports', 'kb/d'),
    'runs': Source('WCRRIUS2', 'Refinery inputs', 'kb/d'),
    'utilization': Source('WPULEUS3', 'Refinery utilization', '%'),
    'dollar': Source('DTWEXBGS', 'Broad US dollar', 'index', 'FRED'),
    'yield10': Source('DGS10', '10-year Treasury', '%', 'FRED'),
}


def normalize(key, book, today):
    spec = CATALOG[key]
    daily = spec.provider == 'FRED'
    if daily:
        rows = book['csv']
        check(rows[0][:2] == ['observation_date', spec.code], 'wrong column')
        records = rows[1:]
    else:
        rows = book['Data 1']
        check(str(rows[1][1]).strip().upper() == spec.code and 'Weekly' in rows[2][1],
              'wrong series or frequency')
        records = rows[3:]
    values = {}
    for row in records:
        if not row or len(row) < 2 or row[1] in ('', '.', None):
            continue
        d = date.fromisoformat(row[0]) if daily else row[0].date()
        # Daily data can include a provisional current-day observation.
        check(d <= today, 'future observation')
        if d == today:
            continue
        check(daily or d.weekday() == 4, 'wrong week ending')
        v = float(row[1])
        check(isfinite(v) and (key in ('yield10', 'wti') or v >= 0), 'invalid value')
        check(values.get(d, v) == v, 'conflicting observations')
        values[d] = v
    ordered = sorted(values)
    check(len(ordered) >= (2 if daily else 280), 'short series')
    last = ordered[-1]
    check((today-last).days <= 14, 'release overdue')
    if not daily:
        check(ordered[-280] == last - timedelta(weeks=279), 'gap in weekly series')
    return {d.isoformat(): values[d] for d in ordered[-280:]}


def collect(previous, fetch=download):
    """Return per-input status. No carry-forward of a failed source into a model."""
    def one(key):
        spec = CATALOG[key]
        meta = dict(name=spec.name, code=spec.code, unit=spec.unit, provider=spec.provider,
                    url=spec.url, status='unavailable')
        try:
            raw = fetch(spec.url)
            now = int(time.time())
            series = normalize(key, sheets(raw), datetime.fromtimestamp(now, timezone.utc).date())
            dates = list(series)
            last = dates[-1]
            check(last >= previous.get(key, {}).get('asof', ''), 'release regressed')
            meta.update(status='ok', asof=last, value=series[last], previous=dates[-2],
                        change=series[last]-series[dates[-2]], fetched=now,
                        digest=sha256(raw).hexdigest())
            return key, meta, series
        except Exception as error:
            meta['status'] = str(error) if isinstance(error, InvalidFeed) else 'unavailable'
            meta['asof'] = previous.get(key, {}).get('asof', '')
            print('::warning::', key, meta['status'], type(error).__name__)
            return key, meta, {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, CATALOG))
    return ({k: m for k, m, _ in results}, {k: s for k, _, s in results if s})
