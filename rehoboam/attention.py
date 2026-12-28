"""Collect source-attributed regional search and discussion snapshots."""
import argparse
import concurrent.futures as futures
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from hashlib import sha256
import html
import json
import os
from pathlib import Path
import re
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

# Country names, X WOEIDs, Google Ads geo target IDs and third-party directory paths.
REGIONS = {
    "IN": ("India", 23424848, 2356, "india"),
    "US": ("United States", 23424977, 2840, "united-states"),
    "GB": ("United Kingdom", 23424975, 2826, "united-kingdom"),
    "CA": ("Canada", 23424775, 2124, "canada"),
    "AU": ("Australia", 23424748, 2036, "australia"),
    "SG": ("Singapore", 23424948, 2702, "singapore"),
    "JP": ("Japan", 23424856, 2392, "japan"),
    "DE": ("Germany", 23424829, 2276, "germany"),
    "FR": ("France", 23424819, 2250, "france"),
    "BR": ("Brazil", 23424768, 2076, "brazil"),
    "ZA": ("South Africa", 23424942, 2710, "south-africa"),
    "AE": ("United Arab Emirates", 23424738, 2784, "united-arab-emirates"),
}
HN = "https://hacker-news.firebaseio.com/v0/"
MASTODON = "https://mastodon.social/api/v1/trends/tags?limit=15"
GOOGLE = "https://trends.google.com/trending/rss?geo="
MAX_BYTES = 2500000


def stamp(d):
    return d.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def clean(s, limit=200):
    return " ".join(html.unescape(str(s or "")).split())[:limit]


def key(s):
    return unicodedata.normalize("NFKC", clean(s)).casefold().lstrip("#")


def safe_link(s):
    try:
        p = urlsplit(s)
        return s if p.scheme == "https" and p.hostname and not p.username and len(s) <= 2048 else ""
    except (ValueError, TypeError):
        return ""


def fetch(url, headers=None):
    req = Request(url, headers={"User-Agent": "Rehoboam/1.0 (+https://github.com/Kulraj69/vivarium)", **(headers or {})})
    with urlopen(req, timeout=14) as r:
        raw = r.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("oversize feed")
    return raw


def number(v):
    if v is None:
        return None
    s = str(v).strip().replace(",", "").replace(" ", "").rstrip("+").upper()
    m = re.fullmatch(r"(\d+(?:[.]\d+)?)([KMB]?)", s)
    if not m:
        return None
    n = float(m[1]) * {"": 1, "K": 1000, "M": 1000000, "B": 1000000000}[m[2]]
    return int(n) if n < 10**14 else None


def google(raw, now):
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("unsupported XML")
    root = ET.fromstring(raw)
    rows = []
    for node in root.findall("./channel/item")[:40]:
        title = clean(node.findtext("title"))
        try:
            dt = parsedate_to_datetime(node.findtext("pubDate") or "")
            if dt.tzinfo is None or not -timedelta(minutes=15) <= now - dt <= timedelta(hours=48):
                continue
        except (TypeError, ValueError, OverflowError):
            continue
        if not key(title):
            continue
        news = []
        for item in node.findall("{*}news_item")[:3]:
            label = clean(item.findtext("{*}news_item_title"), 260)
            url = safe_link(clean(item.findtext("{*}news_item_url"), 2048))
            if url and label:
                news.append(dict(title=label, url=url, publisher=clean(item.findtext("{*}news_item_source"), 80)))
        bucket = clean(node.findtext("{*}approx_traffic"), 30)
        rows.append(dict(title=title, value=number(bucket), label=bucket, started_at=stamp(dt),
                         news=news, url="https://trends.google.com/trends/explore?" +
                         urlencode({"q": title, "date": "now 1-d"})))
    return rows


def x_trends(raw, geo):
    data = json.loads(raw)
    loc = data.get("meta", {}).get("location") or {}
    if (loc.get("country_code") and loc["country_code"].upper() != geo) or (
        loc.get("woeid") and str(loc["woeid"]) != str(REGIONS[geo][1])
    ):
        raise ValueError("X region mismatch")
    rows = []
    for x in data.get("data", [])[:20]:
        title = clean(x.get("trend_name") or x.get("name"))
        if key(title):
            rows.append(dict(title=title, value=number(x.get("tweet_count")),
                             url="https://x.com/search?" + urlencode({"q": title, "f": "live"})))
    return rows


def mastodon(raw, now):
    rows = []
    for t in json.loads(raw)[:15]:
        name = clean(t["name"], 100)
        url = safe_link(t.get("url", ""))
        if not url or urlsplit(url).hostname != "mastodon.social" or not key(name):
            continue
        history = []
        for h in t.get("history", [])[:7]:
            day = datetime.fromtimestamp(int(h["day"]), tz=timezone.utc).date()
            if 0 <= (now.date() - day).days < 8 and number(h.get("uses")) is not None:
                history.append(dict(day=day.isoformat(), uses=number(h["uses"]), accounts=number(h.get("accounts"))))
        history.sort(key=lambda h: h["day"])
        if history:
            rows.append(dict(title="#" + name, url=url, days=history, value=history[-1]["uses"],
                             accounts=history[-1]["accounts"]))
    return rows


def hacker_news(get, now):
    story_ids = json.loads(get(HN + "topstories.json"))[:18]
    def story(i):
        try:
            if type(i) is not int or i <= 0:
                return
            s = json.loads(get(HN + "item/" + str(i) + ".json"))
            if s.get("deleted") or s.get("dead") or s.get("type") != "story" or s.get("id") != i:
                return
            dt = datetime.fromtimestamp(s["time"], tz=timezone.utc)
            if not timedelta(0) <= now - dt < timedelta(days=7) or not clean(s["title"]):
                return
            return dict(title=clean(s["title"]), value=number(s.get("descendants")), points=number(s.get("score")),
                        started_at=stamp(dt), url="https://news.ycombinator.com/item?id=" + str(i),
                        article=safe_link(s.get("url", "")))
        except Exception:
            return
    with futures.ThreadPoolExecutor(max_workers=4) as pool:
        return [r for r in pool.map(story, story_ids) if r]


def observe(source, geo, task, now, old):
    result = dict(source=source, geo=geo, observed_at=stamp(now), rows=[], status="unavailable")
    if task is None:
        result.update(status="disabled", reason="X API access is off")
        return result
    try:
        rows = task()
        if not rows:
            result["reason"] = "No eligible items returned"
            return result
        previous = next((s for s in old.get("feeds", []) if s["source"] == source and s["geo"] == geo), None)
        if previous and previous["status"] == "ok":
            gap = (now - datetime.fromisoformat(previous["observed_at"].replace("Z", "+00:00"))).total_seconds()
            if 60 <= gap <= 86400:
                result["compared_at"] = previous["observed_at"]
        ranks = {key(r["title"]): r["rank"] for r in previous["rows"]} if "compared_at" in result else {}
        seen = set()
        for i, row in enumerate(rows, 1):
            k = key(row["title"])
            if not k or k in seen:
                continue
            seen.add(k)
            if source == "google":
                row["url"] += "&geo=" + geo
            row.update(rank=i, prior_rank=ranks.get(k), id=sha256(
                (source + "/" + geo + "/" + k).encode()).hexdigest()[:18])
            result["rows"].append(row)
        if result["rows"]:
            result["status"] = "ok"
    except HTTPError as exc:
        result.update(reason="HTTP " + str(exc.code), rows=[])
    except Exception as exc:
        result.update(reason=type(exc).__name__, rows=[])
    return result


def collect(previous, now, get=fetch, env=None):
    env = os.environ if env is None else env
    x_regions = set(env.get("X_TREND_REGIONS", "").upper().replace(" ", "").split(","))
    token = env.get("X_BEARER_TOKEN")
    tasks = []
    for geo, (_, woeid, _, _) in REGIONS.items():
        tasks.append(("google", geo, lambda g=geo: google(get(GOOGLE + g), now)))
        x_url = "https://api.x.com/2/trends/by/woeid/" + str(woeid) + "?max_trends=20&trend.fields=trend_name,tweet_count"
        x_task = None
        if token and geo in x_regions:
            x_task = lambda g=geo, u=x_url: x_trends(get(u, {"Authorization": "Bearer " + token}), g)
        tasks.append(("x", geo, x_task))
    tasks.extend([("mastodon", "ALL", lambda: mastodon(get(MASTODON), now)),
                  ("hn", "ALL", lambda: hacker_news(get, now))])
    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        feeds = list(pool.map(lambda t: observe(*t, now, previous), tasks))
    return dict(schema=1, published_at=stamp(now), regions=[
        dict(geo=geo, name=a[0], directory="https://trends24.in/" + a[3] + "/") for geo, a in REGIONS.items()
    ], feeds=feeds)


def publish(root, snapshot):
    root = Path(root)
    root.mkdir(exist_ok=True, parents=True)
    if not any(f["status"] == "ok" for f in snapshot["feeds"]):
        raise RuntimeError("No eligible feeds. Preserving the previous snapshot.")
    raw = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"
    temp = root / "latest.tmp"
    temp.write_text(raw, encoding="utf-8")
    temp.replace(root / "latest.json")
    for f in snapshot["feeds"]:
        print(f["geo"], f["source"], f["status"], len(f["rows"]), f.get("reason", ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    previous = args.output / "latest.json"
    publish(args.output, collect(json.loads(previous.read_text()) if previous.is_file() else {},
                                 datetime.now(timezone.utc)))
