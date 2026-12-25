"""Temporary: print the shape of candidate feeds. Not for merging."""
import json, sys
from urllib.request import Request, urlopen
UA = {'User-Agent': 'Rehoboam/1.0 (github.com/Kulraj69/vivarium)', 'Accept': 'application/json'}
def get(u):
    with urlopen(Request(u, headers=UA), timeout=40) as r:
        return r.status, r.read(6_000_000)
def show(name, u, fn=None):
    try:
        st, b = get(u)
        print(f'### {name} {st} {len(b)}B {u}')
        if fn:
            fn(json.loads(b))
        else:
            print('HEAD', b[:700].decode('utf-8', 'replace').replace('\n', ' '))
    except Exception as e:
        print(f'### {name} FAIL {type(e).__name__} {str(e)[:120]} {u}')
K = 'https://api.elections.kalshi.com/trade-api/v2'
def series(d):
    for s in d.get('series', [])[:400]:
        print('S', s.get('ticker'), '|', s.get('title'), '|', s.get('frequency'), '|', s.get('category'))
for cat in ['Economics', 'Financials', 'World', 'Climate and Weather', 'Science and Technology', 'Health']:
    show('kalshi-' + cat, K + '/series?category=' + cat.replace(' ', '%20'), series)
def markets(d):
    ms = d.get('markets', [])
    for m in ms[:6]:
        print('M', {k: m.get(k) for k in ('ticker', 'event_ticker', 'title', 'subtitle', 'yes_sub_title', 'status', 'close_time', 'yes_bid', 'yes_ask', 'last_price', 'yes_bid_dollars', 'yes_ask_dollars', 'last_price_dollars', 'floor_strike', 'cap_strike', 'strike_type', 'volume', 'open_interest')})
    if ms: print('KEYS', sorted(ms[0]))
for t in ['KXFED', 'KXRECSSNBER', 'KXWTI', 'KXCPIYOY', 'KXGDP', 'KXJOBLESSCLAIMS', 'KXU3', 'KXBRENT']:
    show('kalshi-markets-' + t, K + '/markets?series_ticker=' + t + '&status=open&limit=200', markets)
def poly(d):
    for e in d[:40]:
        ms = e.get('markets') or []
        print('E', e.get('slug'), '|', e.get('title'), '|', round(float(e.get('volume') or 0)), '|', [(m.get('question'), m.get('outcomePrices')) for m in ms[:2]])
    if d: print('EKEYS', sorted(d[0])[:60]); print('MKEYS', sorted((d[0].get('markets') or [{}])[0])[:80])
show('polymarket-events', 'https://gamma-api.polymarket.com/events?active=true&closed=false&order=volume&ascending=false&limit=40', poly)
show('polymarket-econ', 'https://gamma-api.polymarket.com/events?active=true&closed=false&tag_slug=economy&order=volume&ascending=false&limit=25', poly)
show('polymarket-geo', 'https://gamma-api.polymarket.com/events?active=true&closed=false&tag_slug=geopolitics&order=volume&ascending=false&limit=25', poly)
def who(d):
    v = d.get('value', d if isinstance(d, list) else [])
    print('TOP', sorted(d)[:20] if isinstance(d, dict) else type(d))
    for x in v[:3]:
        print('W', {k: (str(x[k])[:80]) for k in sorted(x)})
show('who-don', "https://www.who.int/api/news/diseaseoutbreaknews?$top=5&$orderby=PublicationDate%20desc", who)
show('who-don-plain', 'https://www.who.int/api/news/diseaseoutbreaknews', who)
show('nhc', 'https://www.nhc.noaa.gov/CurrentStorms.json')
show('hans', 'https://volcanoes.usgs.gov/hans-public/api/volcano/getElevatedVolcanoes')
def names(d):
    print('PORTS', sorted({f['attributes'].get('portname') for f in d.get('features', [])}))
show('portwatch-names', 'https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query?where=1%3D1&outFields=portname&returnDistinctValues=true&returnGeometry=false&f=json', names)
for code in ['DEXCHUS', 'CBBTCUSD', 'T5YIE', 'DGS10', 'DTWEXBGS', 'SOFR']:
    show('fred-' + code, 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=' + code)
