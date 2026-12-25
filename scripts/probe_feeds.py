import sys, json
from urllib.request import Request, urlopen
for u in sys.argv[1:]:
    try:
        with urlopen(Request(u, headers={'User-Agent': 'Rehoboam/1.0 (github.com/Kulraj69/vivarium)'}), timeout=30) as r:
            b = r.read(3_000_000)
        print('PROBE', r.status, len(b), u)
        print('HEAD', b[:400].decode('utf-8', 'replace').replace('\n', ' '))
        if b'alertlevel' in b:
            d = json.loads(b)
            from collections import Counter
            print('GDACS', len(d['features']), Counter(f['properties']['alertlevel'] for f in d['features']), Counter(f['properties'].get('eventtype') for f in d['features']), sorted(d['features'][0]['properties'])[:40])
    except Exception as e:
        print('PROBE FAIL', type(e).__name__, str(e)[:100], u)
