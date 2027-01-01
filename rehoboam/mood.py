"""Measure the emotional tone of public writing, by source, country and topic, over time.

    python -m rehoboam.mood OUT --attention attention/latest.json --model .model
    python -m rehoboam.mood --inspect --attention attention/latest.json --model .model

Text comes from three public places: the news headlines Google attaches to each
trending search (English-language countries only), trending Mastodon posts in
English, and Hacker News front-page titles. An open GoEmotions classifier scores
each text on 28 emotions, grouped into Ekman's seven. Only aggregates are
published: no post text, account names or links to individual posts.

Context indicators sit beside the text scores: University of Michigan consumer
sentiment, the daily Economic Policy Uncertainty index, the crypto Fear & Greed
index, the tone of English-language news (GDELT, often rate-limited from CI) and
Wikipedia's most-read articles as a record of what people looked up.
"""
import argparse
import csv
import statistics
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import html
from io import StringIO
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.request import Request, urlopen

VERSION = "mood-v1"
MODEL = dict(
    repo="SamLowe/roberta-base-go_emotions-onnx",
    revision="90ee0c1c4796d370e68968687b8ba51fc11224f4",
    files={"onnx/model_quantized.onnx": "0c1981c5b479674747911c8e2228f0c4ec90bf47bf66e830f7d4fc62be082958",
           "tokenizer.json": "90e2336a1cdacffe5d4328ab323aa9e5c33889026e4e4881323bebdeeb0e179d"},
    licence="MIT", data="GoEmotions (Apache 2.0)",
)
LABELS = ["admiration", "amusement", "anger", "annoyance", "approval", "caring", "confusion",
          "curiosity", "desire", "disappointment", "disapproval", "disgust", "embarrassment",
          "excitement", "fear", "gratitude", "grief", "joy", "love", "nervousness", "optimism",
          "pride", "realization", "relief", "remorse", "sadness", "surprise", "neutral"]
# The Ekman grouping published with GoEmotions (Demszky et al., 2020).
EKMAN = dict(
    anger=["anger", "annoyance", "disapproval"],
    disgust=["disgust"],
    fear=["fear", "nervousness"],
    joy=["joy", "amusement", "approval", "excitement", "gratitude", "love", "optimism", "relief",
         "pride", "admiration", "desire", "caring"],
    sadness=["sadness", "disappointment", "embarrassment", "grief", "remorse"],
    surprise=["surprise", "realization", "confusion", "curiosity"],
    neutral=["neutral"],
)
EMOTIONS = list(EKMAN)
NEGATIVE = ("anger", "disgust", "fear", "sadness")
ENGLISH_REGIONS = ("IN", "US", "GB", "CA", "AU", "SG", "ZA", "AE")
MASTODON = "https://mastodon.social/api/v1/trends/statuses?limit=40"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
FNG = "https://api.alternative.me/fng/?limit=120&format=json"
GDELT_TONE = ("https://api.gdeltproject.org/api/v2/doc/doc?query=sourcelang:english"
              "&mode=timelinetone&timespan=3m&format=json")
GNEWS = "https://news.google.com/rss?hl=en-{0}&gl={0}&ceid={0}:en"
BSKY_HOT = ("https://public.api.bsky.app/xrpc/app.bsky.feed.getFeed?feed="
            "at://did:plc:z72i7hdynmk6r22z27h6tvur/app.bsky.feed.generator/whats-hot&limit=60")
BSKY_TRENDS = "https://public.api.bsky.app/xrpc/app.bsky.unspecced.getTrends?limit=25"
LEMMY = "https://lemmy.world/api/v3/post/list?sort=TopDay&limit=50&type_=All"
WIKI_TOP = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{}"
UA = {"User-Agent": "Rehoboam/1.0 (+https://github.com/Kulraj69/vivarium)"}
MAX_BYTES = 4_000_000
HISTORY = 240
SHIFT_WINDOW = 56   # runs compared, about a week at one run every three hours
SHIFT_MIN_RUNS = 8
SHIFT_Z = 3.5
# Preserve independent model outputs for the psychology view. These are scores
# of written language, never a percentage of people or a psychological diagnosis.
SIGNALS = tuple(label for label in LABELS if label != "neutral")
MIN_TEXTS = 5
MIN_HEADLINES = 2


class SourceError(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise SourceError(reason)


def fetch(url):
    with urlopen(Request(url, headers=UA), timeout=30) as r:
        raw = r.read(MAX_BYTES + 1)
    check(len(raw) <= MAX_BYTES, "oversize response")
    return raw


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def plain(s, limit=600):
    s = re.sub(r"<br\s*/?>|</p>", " ", str(s or ""), flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"https?://\S+", "", html.unescape(s))
    return " ".join(s.split())[:limit]


def english(s):
    letters = [c for c in s if c.isalpha()]
    return len(letters) >= 12 and sum(c.isascii() for c in letters) / len(letters) >= 0.9


# ----- emotion scoring ---------------------------------------------------------

def ekman(probs):
    """28 independent probabilities -> seven shares summing to one."""
    p = dict(zip(LABELS, probs))
    raw = {e: 1 - math.prod(1 - min(max(p[l], 0.0), 1.0) for l in labels) for e, labels in EKMAN.items()}
    total = sum(raw.values()) or 1.0
    return {e: v / total for e, v in raw.items()}


def profile(items, scores, *, topic=False):
    """Average each sigmoid independently. Quantify the effect of one omission."""
    unique = list(dict.fromkeys(items))
    n = len(unique)
    if n < (MIN_HEADLINES if topic else MIN_TEXTS):
        return {"n": n}
    means, bounds = {}, {}
    for i, label in enumerate(SIGNALS):
        values = [scores[text][i] for text in unique]
        total = math.fsum(values)
        means[label] = round(total / n, 6)
        if not topic:
            bounds[label] = [round((total - max(values)) / (n - 1), 6),
                             round((total - min(values)) / (n - 1), 6)]
    result = dict(n=n, means=means)
    if not topic:
        result["omit_one"] = bounds
    return result


def blend(shares, weights=None):
    """Average share dicts; report the dominant non-neutral emotion and polarity."""
    if not shares:
        return dict(n=0)
    weights = weights or [1.0] * len(shares)
    w = sum(weights)
    mix = {e: sum(s[e] * k for s, k in zip(shares, weights)) / w for e in EMOTIONS}
    feeling = max((e for e in EMOTIONS if e != "neutral"), key=mix.get)
    return dict(n=len(shares), shares={e: round(v, 4) for e, v in mix.items()},
                dominant=feeling, polarity=round(mix["joy"] - sum(mix[e] for e in NEGATIVE), 4))


class OnnxEmotions:
    """GoEmotions RoBERTa (int8 ONNX). Needs numpy, onnxruntime and tokenizers."""

    def __init__(self, folder, max_tokens=128):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        folder = Path(folder)
        self.np = np
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.session = ort.InferenceSession(str(folder / "onnx/model_quantized.onnx"),
                                            providers=["CPUExecutionProvider"])
        self.pad = self.tokenizer.token_to_id("<pad>")
        self.max = max_tokens

    def __call__(self, texts, batch=32):
        np, out = self.np, []
        for i in range(0, len(texts), batch):
            ids = [e.ids for e in self.tokenizer.encode_batch(texts[i:i + batch])]
            ids = [x if len(x) <= self.max else x[:self.max - 1] + x[-1:] for x in ids]
            width = max(map(len, ids))
            mat = np.full((len(ids), width), self.pad, dtype=np.int64)
            mask = np.zeros((len(ids), width), dtype=np.int64)
            for r, x in enumerate(ids):
                mat[r, :len(x)], mask[r, :len(x)] = x, 1
            logits = self.session.run(None, {"input_ids": mat, "attention_mask": mask})[0]
            out.extend((1 / (1 + np.exp(-logits))).tolist())
        return out


def download_model(folder, get=fetch):
    """Fetch the pinned model revision and verify every file's digest."""
    folder = Path(folder)
    for name, digest in MODEL["files"].items():
        path = folder / name
        if path.exists() and sha256(path.read_bytes()).hexdigest() == digest:
            continue
        url = f"https://huggingface.co/{MODEL['repo']}/resolve/{MODEL['revision']}/{name}"
        with urlopen(Request(url, headers=UA), timeout=180) as r:
            raw = r.read()
        check(sha256(raw).hexdigest() == digest, "model digest mismatch: " + name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return folder


# ----- text sources --------------------------------------------------------------

def headline_topics(attention):
    """Geography, topic, search value, headlines and the stable Trends row ID."""
    out = []
    for feed in attention.get("feeds", []):
        if feed.get("source") != "google" or feed.get("geo") not in ENGLISH_REGIONS or feed.get("status") != "ok":
            continue
        for row in feed.get("rows", []):
            heads = list(dict.fromkeys(t for t in (plain(n.get("title"), 300) for n in row.get("news", []))
                                       if english(t)))
            if heads:
                out.append((feed["geo"], plain(row.get("title"), 120), row.get("value"), heads[:6], row.get("id")))
    return out


def hn_titles(attention):
    for feed in attention.get("feeds", []):
        if feed.get("source") == "hn" and feed.get("status") == "ok":
            return [t for t in (plain(r.get("title"), 300) for r in feed.get("rows", [])) if english(t)]
    return []


def mastodon_posts(raw):
    data = json.loads(raw)
    check(isinstance(data, list), "not a Mastodon status list")
    texts = []
    for s in data:
        if s.get("language") == "en" and not s.get("sensitive"):
            t = plain(s.get("content"))
            if english(t):
                texts.append(t)
    return list(dict.fromkeys(texts))


def top_stories(raw):
    """Google News top-story titles for one country, publisher suffix removed."""
    root = ET.fromstring(raw)
    items = root.findall("./channel/item")
    check(items, "no Google News items")
    titles = []
    for item in items:
        t = plain(item.findtext("title"), 300)
        source = plain(item.findtext("source"), 120)
        if source and t.endswith(" - " + source):
            t = t[: -len(source) - 3]
        elif " - " in t:
            t = t.rsplit(" - ", 1)[0]
        if english(t):
            titles.append(t)
    return list(dict.fromkeys(titles))[:40]


def bluesky_posts(raw):
    """English, unlabelled posts from Bluesky's public What's Hot feed. Text is scored, never kept."""
    feed = json.loads(raw).get("feed")
    check(isinstance(feed, list), "not a Bluesky feed")
    texts = []
    for item in feed:
        post = item.get("post") or {}
        record = post.get("record") or {}
        langs = record.get("langs") or []
        if post.get("labels") or not any(str(l).lower().startswith("en") for l in langs):
            continue
        t = plain(record.get("text"))
        if english(t):
            texts.append(t)
    return list(dict.fromkeys(texts))


def bluesky_trends(raw):
    """Trending topic names and post counts only; no accounts."""
    trends = json.loads(raw).get("trends")
    check(isinstance(trends, list), "no Bluesky trends")
    out = []
    for t in trends:
        name = plain(t.get("displayName") or t.get("topic"), 80)
        link = str(t.get("link") or "")
        if not name:
            continue
        out.append(dict(topic=name, posts=t.get("postCount") if isinstance(t.get("postCount"), int) else None,
                        category=plain(t.get("category"), 40) or None, started=t.get("startedAt"),
                        url="https://bsky.app" + link if link.startswith("/") else None))
    return out


def lemmy_titles(raw):
    """Top post titles of the day on lemmy.world, skipping anything marked NSFW."""
    posts = json.loads(raw).get("posts")
    check(isinstance(posts, list), "not a Lemmy post list")
    texts = []
    for p in posts:
        post, community = p.get("post") or {}, p.get("community") or {}
        if post.get("nsfw") or community.get("nsfw"):
            continue
        t = plain(post.get("name"), 300)
        if english(t):
            texts.append(t)
    return list(dict.fromkeys(texts))


# ----- context indicators ---------------------------------------------------------

def fred_series(raw, code, now):
    rows = list(csv.reader(StringIO(raw.decode("utf-8-sig"))))
    check(rows and rows[0][:2] == ["observation_date", code], "wrong FRED header")
    today = datetime.fromtimestamp(now, timezone.utc).date().isoformat()
    pts = [(r[0], float(r[1])) for r in rows[1:] if len(r) > 1 and r[1] not in ("", ".") and r[0] <= today]
    check(pts, "empty FRED series")
    return pts


def fear_greed(raw, now):
    data = json.loads(raw).get("data")
    check(isinstance(data, list) and data, "no Fear & Greed data")
    pts = sorted((datetime.fromtimestamp(int(d["timestamp"]), timezone.utc).date().isoformat(), float(d["value"]))
                 for d in data)
    return pts, data[0].get("value_classification")


def gdelt_tone(raw, now):
    text = raw.decode("utf-8", "replace").strip()
    check(text.startswith("{"), "GDELT refused: " + text[:50])
    series = (json.loads(text).get("timeline") or [{}])[0].get("data") or []
    days = {}
    for p in series:
        d = str(p["date"])
        days.setdefault(f"{d[:4]}-{d[4:6]}-{d[6:8]}", []).append(float(p["value"]))
    today = datetime.fromtimestamp(now, timezone.utc).date().isoformat()
    pts = [(d, round(sum(v) / len(v), 3)) for d, v in sorted(days.items()) if d < today]
    check(pts, "empty GDELT tone")
    return pts


NAMESPACES = {"Special", "Wikipedia", "File", "Portal", "Help", "Category", "Template", "User", "Talk",
              "Draft", "Module", "MediaWiki", "Book", "TimedText", "User_talk", "Wikipedia_talk"}


def wiki_top(raw):
    items = json.loads(raw)["items"][0]["articles"]
    out = []
    for a in items:
        title = a["article"]
        if title == "Main_Page" or title.split(":", 1)[0] in NAMESPACES or title.startswith("-"):
            continue
        out.append(dict(title=title.replace("_", " "), views=int(a["views"]),
                        url="https://en.wikipedia.org/wiki/" + title))
        if len(out) == 15:
            break
    return out


def indicator(name, unit, source, url, info, points, note, max_age_days, now, extra=None):
    last = points[-1]
    age = (now - datetime.fromisoformat(last[0]).replace(tzinfo=timezone.utc).timestamp()) / 86400
    return dict(name=name, unit=unit, source=source, info=info, note=note, asof=last[0], value=last[1],
                status="ok" if age <= max_age_days else "late", series=[v for _, v in points[-90:]],
                series_from=points[-90:][0][0], **(extra or {}))


def indicators(get, now, wait=time.sleep):
    out = {}

    def attempt(key, fn):
        try:
            out[key] = fn()
        except Exception as exc:  # each indicator fails on its own
            out[key] = dict(status=exc.__class__.__name__ if not isinstance(exc, SourceError) else str(exc))
            print(f"::warning::mood indicator {key}: {out[key]['status']}", file=sys.stderr)

    attempt("consumer_sentiment", lambda: indicator(
        "Consumer sentiment", "index", "University of Michigan via FRED", FRED.format("UMCSENT"),
        "https://fred.stlouisfed.org/series/UMCSENT", fred_series(get(FRED.format("UMCSENT")), "UMCSENT", now),
        "Monthly survey of US households; 1966 Q1 = 100", 75, now))
    attempt("policy_uncertainty", lambda: indicator(
        "Economic policy uncertainty", "index", "Baker, Bloom and Davis via FRED", FRED.format("USEPUINDXD"),
        "https://fred.stlouisfed.org/series/USEPUINDXD",
        fred_series(get(FRED.format("USEPUINDXD")), "USEPUINDXD", now),
        "Daily count of US newspaper articles about policy uncertainty; noisy day to day", 5, now))

    def fng():
        pts, label = fear_greed(get(FNG), now)
        return indicator("Crypto Fear & Greed", "0–100", "Alternative.me", FNG, "https://alternative.me/crypto/fear-and-greed-index/",
                         pts, "Composite of crypto volatility, momentum, volume and social signals", 3, now,
                         dict(label=label))
    attempt("crypto_fear_greed", fng)

    def tone():
        for i in range(3):
            try:
                pts = gdelt_tone(get(GDELT_TONE), now)
                break
            except Exception as exc:
                if "429" not in str(exc) or i == 2:
                    raise
                wait(8 * (i + 1))
        return indicator("News tone", "tone", "GDELT", GDELT_TONE, "https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/",
                         pts, "Average tone of English-language online news; below zero is more negative", 3, now)
    attempt("news_tone", tone)
    return out


# ----- assembly --------------------------------------------------------------

def gather_stories(get, wait):
    """Top stories per country, fetched one at a time; one patient retry on HTTP 429."""
    stories, errors = {}, {}
    for i, geo in enumerate(ENGLISH_REGIONS):
        if i:
            wait(2)
        for attempt in range(2):
            try:
                stories[geo] = top_stories(get(GNEWS.format(geo)))
                break
            except Exception as exc:
                if attempt == 0 and "429" in str(exc):
                    wait(12)
                    continue
                errors[geo] = str(exc) if isinstance(exc, SourceError) else exc.__class__.__name__
                break
    return stories, errors


def collect(attention, classify, now=None, get=fetch, wait=time.sleep, pace=None):
    now = int(now or time.time())
    pace = pace or wait
    sources = {}

    def social_source(key, url, parse):
        try:
            return parse(get(url))
        except Exception as exc:
            sources[key] = dict(status=str(exc) if isinstance(exc, SourceError) else exc.__class__.__name__)
            print(f"::warning::mood source {key}: {sources[key]['status']}", file=sys.stderr)
            return []
    topics = headline_topics(attention)
    news_texts = [h for _, _, _, heads, _ in topics for h in heads]
    hn = hn_titles(attention)
    social = social_source("mastodon", MASTODON, mastodon_posts)
    bsky = social_source("bluesky", BSKY_HOT, bluesky_posts)
    lemmy = social_source("lemmy", LEMMY, lemmy_titles)
    stories, story_errors = gather_stories(get, pace)
    story_texts = [t for geo in ENGLISH_REGIONS for t in stories.get(geo, [])]
    if not stories:
        sources["stories"] = dict(status="unavailable in every country")
    try:
        trends_bsky = dict(status="ok", topics=bluesky_trends(get(BSKY_TRENDS)))
    except Exception as exc:
        trends_bsky = dict(status=str(exc) if isinstance(exc, SourceError) else exc.__class__.__name__, topics=[])
    texts = list(dict.fromkeys(news_texts + story_texts + hn + social + bsky + lemmy))
    vectors = list(classify(texts)) if texts else []
    check(len(vectors) == len(texts) and all(
        len(row) == len(LABELS) and all(math.isfinite(v) and 0 <= v <= 1 for v in row)
        for row in vectors), "invalid emotion model output")
    scores = dict(zip(texts, vectors))
    scored = {text: ekman(values) for text, values in scores.items()}
    psychology = dict(version=1, labels=SIGNALS, min_texts=MIN_TEXTS,
                      min_headlines=MIN_HEADLINES, sources={}, regions={})

    def group(items):
        return blend([scored[t] for t in items if t in scored])
    labels = dict(news="Trending-search headlines", stories="Top news stories", mastodon="Mastodon trending posts",
                  bluesky="Bluesky popular posts", lemmy="Lemmy top posts", hn="Hacker News titles")
    for key, items in (("news", news_texts), ("stories", story_texts), ("mastodon", social),
                       ("bluesky", bsky), ("lemmy", lemmy), ("hn", hn)):
        psychology["sources"][key] = profile(items, scores)
        if key in sources:
            sources[key].update(name=labels[key])
            continue
        sources[key] = dict(name=labels[key], status="ok" if items else "no text", **group(items))

    topic_rows, regions = [], {}
    for geo, title, value, heads, row_id in topics:
        g = group(heads)
        if g["n"]:
            topic_rows.append(dict(geo=geo, topic=title, value=value, id=row_id,
                                   signals=profile(heads, scores, topic=True).get("means"), **g))
    for geo in ENGLISH_REGIONS:
        rows = [t for t in topic_rows if t["geo"] == geo]
        if rows:
            texts_here = [h for code, _, _, heads, _ in topics if code == geo for h in heads]
            psychology["regions"][geo] = profile(texts_here, scores)
            regions[geo] = dict(topics=len(rows), **blend([r["shares"] for r in rows]))
    names = {r["geo"]: r["name"] for r in attention.get("regions", [])}
    story_mood = {}
    for geo in ENGLISH_REGIONS:
        if geo in stories:
            g = group(stories[geo])
            story_mood[geo] = dict(name=names.get(geo, geo), status="ok" if g["n"] else "no text", **g)
        elif geo in story_errors:
            story_mood[geo] = dict(name=names.get(geo, geo), status=story_errors[geo], n=0)
    live = [s for s in sources.values() if s.get("n")]
    overall = blend([s["shares"] for s in live]) if live else dict(n=0)
    overall["texts"] = len(scored)

    curiosity = dict(status="unavailable", articles=[])
    for back in (1, 2):  # yesterday's list is published a few hours into the UTC day
        try:
            day = (datetime.fromtimestamp(now, timezone.utc) - timedelta(days=back)).strftime("%Y/%m/%d")
            curiosity = dict(status="ok", day=day.replace("/", "-"), articles=wiki_top(get(WIKI_TOP.format(day))))
            break
        except Exception as exc:
            curiosity = dict(status=exc.__class__.__name__, articles=[])

    return dict(version=VERSION, checked=now, model={k: MODEL[k] for k in ("repo", "revision", "licence", "data")},
                emotions=EMOTIONS, attention_published=attention.get("published_at"),
                overall=overall, sources=sources, psychology=psychology,
                regions={g: dict(name=names.get(g, g), **r) for g, r in regions.items()},
                topics=sorted(topic_rows, key=lambda t: (t["geo"], -(t["value"] or 0))),
                stories=story_mood, bluesky_trends=trends_bsky,
                indicators=indicators(get, now, wait), curiosity=curiosity)


def shifts(report, history):
    """Flag emotions far from their recent range, using median and MAD of past runs."""
    past = history[-SHIFT_WINDOW:]
    if len(past) < SHIFT_MIN_RUNS:
        return dict(status="collecting", runs=len(past), needed=SHIFT_MIN_RUNS, items=[])
    scopes = [("overall", "overall", report["overall"].get("shares") if report["overall"].get("n") else None,
               lambda h: h.get("overall"))]
    for k, src in report["sources"].items():
        if src.get("n", 0) >= MIN_TEXTS:
            scopes.append(("source", k, src["shares"], lambda h, k=k: (h.get("sources") or {}).get(k)))
    for k, reg in report["regions"].items():
        scopes.append(("country", k, reg["shares"], lambda h, k=k: (h.get("regions") or {}).get(k)))
    for k, st in report.get("stories", {}).items():
        if st.get("n", 0) >= MIN_TEXTS:
            scopes.append(("stories", k, st["shares"], lambda h, k=k: (h.get("stories") or {}).get(k)))
    items, checked, pending = [], 0, []
    for scope, key, now_shares, pick in scopes:
        if not now_shares:
            continue
        rows = [pick(h) for h in past]
        rows = [r for r in rows if r]
        if len(rows) < SHIFT_MIN_RUNS:
            pending.append(f"{scope}:{key}")
            continue
        checked += 1
        for e in EMOTIONS:
            if e == "neutral":
                continue
            values = [r[e] for r in rows if isinstance(r.get(e), (int, float))]
            if len(values) < SHIFT_MIN_RUNS:
                continue
            med = statistics.median(values)
            mad = max(statistics.median(abs(v - med) for v in values) * 1.4826, 0.005)
            z = (now_shares[e] - med) / mad
            if abs(z) >= SHIFT_Z:
                items.append(dict(scope=scope, key=key, emotion=e, now=round(now_shares[e], 4),
                                  usual=round(med, 4), z=round(z, 1), runs=len(values)))
    items.sort(key=lambda i: -abs(i["z"]))
    return dict(status="ok", runs=len(past), needed=SHIFT_MIN_RUNS, threshold=SHIFT_Z, checked=checked,
                pending=pending, items=items[:12])


BADGE_COLORS = dict(joy="d39a1c", sadness="3d6fb4", anger="c4402f", fear="6c4ca3", disgust="55813a",
                    surprise="de7a33", neutral="8a8f98")  # same as demo/mood.css


def badge(report):
    """A shields.io endpoint badge: https://img.shields.io/endpoint?url=<raw URL of mood/badge.json>."""
    o = report["overall"]
    if not o.get("n"):
        return dict(schemaVersion=1, label="world mood", message="no data this run", color="lightgrey")
    top = o["dominant"]
    head = "mostly neutral" if o["shares"]["neutral"] >= 0.5 else "mostly " + top
    return dict(schemaVersion=1, label="world mood", message=f"{head} · {top} {o['shares'][top]:.0%}",
                color=BADGE_COLORS.get(top, "8a8f98"), cacheSeconds=3600)


def publish(root, report):
    """Write mood/latest.json and mood/badge.json, and append one line to mood/history.jsonl."""
    folder = Path(root) / "mood"
    folder.mkdir(parents=True, exist_ok=True)
    line = dict(t=stamp(report["checked"]), overall=report["overall"].get("shares"),
                polarity=report["overall"].get("polarity"),
                sources={k: s.get("shares") for k, s in report["sources"].items() if s.get("n")},
                regions={k: r["shares"] for k, r in report["regions"].items()},
                stories={k: s["shares"] for k, s in report.get("stories", {}).items() if s.get("n")})
    # Only save cohort means in the timeline. Never archive posts or their identifiers.
    if report.get("psychology"):
        psy = report["psychology"]
        line["psychology"] = dict(
            version=psy["version"], revision=report["model"]["revision"],
            attention=report.get("attention_published"),
            **{kind: {k: dict(n=v["n"], means=v["means"]) for k, v in psy[kind].items()
                     if v.get("means")} for kind in ("sources", "regions")})
    history_path = folder / "history.jsonl"
    earlier = [json.loads(l) for l in history_path.read_text().splitlines() if l] if history_path.exists() else []
    report = dict(report, shifts=shifts(report, earlier))
    if report["overall"].get("n"):
        with history_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    history = [json.loads(l) for l in history_path.read_text().splitlines() if l] if history_path.exists() else []
    report = dict(report, history=history[-HISTORY:])
    (folder / "latest.json").write_text(json.dumps(report, indent=1, sort_keys=True, allow_nan=False) + "\n")
    (folder / "badge.json").write_text(json.dumps(badge(report), sort_keys=True) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", type=Path)
    parser.add_argument("--attention", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=Path(".model"))
    parser.add_argument("--inspect", action="store_true", help="score and print without writing")
    args = parser.parse_args()
    attention = json.loads(args.attention.read_text()) if args.attention.exists() else {}
    classify = OnnxEmotions(download_model(args.model))
    report = collect(attention, classify)
    if not args.inspect:
        if args.directory is None:
            parser.error("give a directory or --inspect")
        report = publish(args.directory, report)
    o = report["overall"]
    print(f"MOOD texts={o.get('texts')} dominant={o.get('dominant')} polarity={o.get('polarity')}")
    for key, s in report["sources"].items():
        print(f"  {key:9} {s.get('status'):10} n={s.get('n')} dominant={s.get('dominant')} polarity={s.get('polarity')}")
    for key, r in report["regions"].items():
        print(f"  {key:3} topics={r['topics']} dominant={r['dominant']} polarity={r['polarity']}")
    for key, st in report.get("stories", {}).items():
        print(f"  stories {key:3} {st.get('status')} n={st.get('n')} dominant={st.get('dominant')}")
    print(f"  bluesky trends {report['bluesky_trends']['status']} {len(report['bluesky_trends']['topics'])}")
    for key, i in report["indicators"].items():
        print(f"  {key:20} {i.get('status')} {i.get('asof')} {i.get('value')}")
    if args.inspect:
        print("MOODREPORT " + json.dumps(report, separators=(",", ":"), allow_nan=False))
    if not o.get("n"):
        raise SystemExit("No text could be scored")


if __name__ == "__main__":
    main()
