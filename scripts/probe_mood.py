"""Temporary: check the emotion model and sentiment feeds from CI."""
import json, hashlib, time
from urllib.request import Request, urlopen
UA = {'User-Agent': 'Rehoboam/1.0 (github.com/Kulraj69/vivarium)'}
def get(u, n=200_000_000):
    with urlopen(Request(u, headers=UA), timeout=120) as r:
        return r.read(n)
def show(name, u, fn=lambda b: print('HEAD', b[:500].decode('utf-8', 'replace').replace('\n', ' '))):
    try:
        b = get(u); print(f'### {name} {len(b)}B'); fn(b)
    except Exception as e:
        print(f'### {name} FAIL {type(e).__name__} {str(e)[:150]}')
REPO = 'SamLowe/roberta-base-go_emotions-onnx'
show('hf-api', f'https://huggingface.co/api/models/{REPO}', lambda b: print({k: json.loads(b).get(k) for k in ('sha', 'cardData', 'tags')}))
show('hf-config', f'https://huggingface.co/{REPO}/resolve/main/config.json', lambda b: print(json.loads(b).get('id2label')))
try:
    t = time.time(); model = get(f'https://huggingface.co/{REPO}/resolve/main/onnx/model_quantized.onnx')
    tok = get(f'https://huggingface.co/{REPO}/resolve/main/tokenizer.json')
    print('### model', len(model), hashlib.sha256(model).hexdigest(), 'tokenizer', len(tok), hashlib.sha256(tok).hexdigest(), round(time.time() - t, 1), 's')
    import numpy as np, onnxruntime as ort
    from tokenizers import Tokenizer
    tk = Tokenizer.from_str(tok.decode()); tk.enable_truncation(128); tk.enable_padding()
    s = ort.InferenceSession(model, providers=['CPUExecutionProvider'])
    print('INPUTS', [(i.name, i.shape) for i in s.get_inputs()], 'OUTPUTS', [(o.name, o.shape) for o in s.get_outputs()])
    texts = ['I am so happy and grateful today!', 'Terrified of what this earthquake means for my family.', 'This is outrageous, they lied to us again.', 'Markets closed flat on Tuesday.'] * 50
    t = time.time(); enc = tk.encode_batch(texts)
    ids = np.array([e.ids for e in enc], dtype=np.int64); mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
    out = s.run(None, {'input_ids': ids, 'attention_mask': mask})[0]
    print('SCORED', out.shape, round(time.time() - t, 2), 's', [list(np.round(1 / (1 + np.exp(-r)), 2)) for r in out[:4]])
except Exception as e:
    import traceback; traceback.print_exc()
show('gdelt-tone-world', 'https://api.gdeltproject.org/api/v2/doc/doc?query=sourcelang:english&mode=timelinetone&timespan=1m&format=json')
time.sleep(6)
show('gdelt-tone-IN', 'https://api.gdeltproject.org/api/v2/doc/doc?query=sourcecountry:IN&mode=timelinetone&timespan=1m&format=json')
show('fng', 'https://api.alternative.me/fng/?limit=5&format=json')
show('mastodon-statuses', 'https://mastodon.social/api/v1/trends/statuses?limit=5', lambda b: print([{k: (str(x.get(k))[:80]) for k in ('language', 'created_at', 'content', 'reblogs_count', 'favourites_count')} for x in json.loads(b)[:3]]))
show('wiki-top', 'https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/2026/12/27', lambda b: print([(a['article'], a['views']) for a in json.loads(b)['items'][0]['articles'][:12]]))
for c in ('UMCSENT', 'USEPUINDXD'):
    show('fred-' + c, 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=' + c, lambda b: print('TAIL', b[-120:].decode().replace('\n', ' ')))
