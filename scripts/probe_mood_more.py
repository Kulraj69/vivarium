"""Temporary: check candidate mood sources from a runner. Prints counts only, never post text."""
import json, re, time, xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
UA = {"User-Agent": "Rehoboam/1.0 (+https://github.com/Kulraj69/vivarium)"}
day = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y/%m/%d")
def get(url):
    try:
        with urlopen(Request(url, headers=UA), timeout=30) as r:
            return r.status, r.read()
    except Exception as e:
        return getattr(e, "code", type(e).__name__), b""
checks = {}
for g, lang in [("IN","en-IN"),("US","en-US"),("GB","en-GB"),("CA","en-CA"),("AU","en-AU"),("SG","en-SG"),("ZA","en-ZA"),("AE","en-AE")]:
    s, b = get(f"https://news.google.com/rss?hl={lang}&gl={g}&ceid={g}:en")
    n = len(ET.fromstring(b).findall("./channel/item")) if s == 200 else 0
    checks[f"gnews_{g}"] = (s, len(b), n)
    time.sleep(1)
for g in ["IN","US","GB","CA","AU","SG","ZA","AE"]:
    s, b = get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top-per-country/{g}/all-access/{day}")
    n = len(json.loads(b)["items"][0]["articles"]) if s == 200 else 0
    keys = sorted(json.loads(b)["items"][0]["articles"][0]) if n else []
    checks[f"wiki_{g}"] = (s, len(b), n, keys)
for name, url in {
  "bsky_topics": "https://public.api.bsky.app/xrpc/app.bsky.unspecced.getTrendingTopics?limit=25",
  "bsky_trends": "https://public.api.bsky.app/xrpc/app.bsky.unspecced.getTrends?limit=25",
  "bsky_hot": "https://public.api.bsky.app/xrpc/app.bsky.feed.getFeed?feed=at://did:plc:z72i7hdynmk6r22z27h6tvur/app.bsky.feed.generator/whats-hot&limit=50",
  "bsky_search": "https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts?q=news&lang=en&limit=25&sort=top",
  "reddit_all": "https://www.reddit.com/r/all/top.json?t=day&limit=25",
  "lemmy": "https://lemmy.world/api/v3/post/list?sort=TopDay&limit=40&type_=All",
}.items():
    s, b = get(url)
    try:
        d = json.loads(b); shape = {k: (len(v) if isinstance(v, list) else type(v).__name__) for k, v in d.items()} if isinstance(d, dict) else type(d).__name__
        if name == "bsky_hot" and d.get("feed"):
            langs = [ (x["post"]["record"].get("langs") or ["?"])[0] for x in d["feed"]]
            shape["langs"] = {l: langs.count(l) for l in set(langs)}
        if name == "bsky_trends" and d.get("trends"):
            shape["trend_keys"] = sorted(d["trends"][0])
        if name == "bsky_topics" and d.get("topics"):
            shape["topic_keys"] = sorted(d["topics"][0])
        if name == "lemmy" and d.get("posts"):
            shape["post_keys"] = sorted(d["posts"][0])
    except Exception as e:
        shape = type(e).__name__
    checks[name] = (s, len(b), shape)
print("PROBE " + json.dumps(checks))
