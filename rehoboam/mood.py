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
WIKI_TOP = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{}"
UA = {"User-Agent": "Rehoboam/1.0 (+https://github.com/Kulraj69/vivarium)"}
MAX_BYTES = 4_000_000
HISTORY = 240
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

def collect(attention, classify, now=None, get=fetch, wait=time.sleep):
    now = int(now or time.time())
    sources = {}
    topics = headline_topics(attention)
    news_texts = [h for _, _, _, heads, _ in topics for h in heads]
    hn = hn_titles(attention)
    try:
        social = mastodon_posts(get(MASTODON))
    except Exception as exc:
        social = []
        sources["mastodon"] = dict(status=str(exc) if isinstance(exc, SourceError) else exc.__class__.__name__)
    texts = list(dict.fromkeys(news_texts + hn + social))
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
    labels = dict(news="Trending-search headlines", mastodon="Mastodon trending posts", hn="Hacker News titles")
    for key, items in (("news", news_texts), ("mastodon", social), ("hn", hn)):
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
    live = [s for s in sources.values() if s.get("n")]
    overall = blend([s["shares"] for s in live]) if live else dict(n=0)
    overall["texts"] = len(scored)

    try:
        day = (datetime.fromtimestamp(now, timezone.utc) - timedelta(days=1)).strftime("%Y/%m/%d")
        curiosity = dict(status="ok", day=day.replace("/", "-"), articles=wiki_top(get(WIKI_TOP.format(day))))
    except Exception as exc:
        curiosity = dict(status=exc.__class__.__name__, articles=[])

    names = {r["geo"]: r["name"] for r in attention.get("regions", [])}
    return dict(version=VERSION, checked=now, model={k: MODEL[k] for k in ("repo", "revision", "licence", "data")},
                emotions=EMOTIONS, attention_published=attention.get("published_at"),
                overall=overall, sources=sources, psychology=psychology,
                regions={g: dict(name=names.get(g, g), **r) for g, r in regions.items()},
                topics=sorted(topic_rows, key=lambda t: (t["geo"], -(t["value"] or 0))),
                indicators=indicators(get, now, wait), curiosity=curiosity)


def publish(root, report):
    """Write mood/latest.json and append one line to mood/history.jsonl."""
    folder = Path(root) / "mood"
    folder.mkdir(parents=True, exist_ok=True)
    line = dict(t=stamp(report["checked"]), overall=report["overall"].get("shares"),
                polarity=report["overall"].get("polarity"),
                sources={k: s.get("shares") for k, s in report["sources"].items() if s.get("n")},
                regions={k: r["shares"] for k, r in report["regions"].items()})
    # Only save cohort means in the timeline. Never archive posts or their identifiers.
    if report.get("psychology"):
        psy = report["psychology"]
        line["psychology"] = dict(
            version=psy["version"], revision=report["model"]["revision"],
            attention=report.get("attention_published"),
            **{kind: {k: dict(n=v["n"], means=v["means"]) for k, v in psy[kind].items()
                     if v.get("means")} for kind in ("sources", "regions")})
    history_path = folder / "history.jsonl"
    if report["overall"].get("n"):
        with history_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    history = [json.loads(l) for l in history_path.read_text().splitlines() if l] if history_path.exists() else []
    report = dict(report, history=history[-HISTORY:])
    (folder / "latest.json").write_text(json.dumps(report, indent=1, sort_keys=True, allow_nan=False) + "\n")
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
    for key, i in report["indicators"].items():
        print(f"  {key:20} {i.get('status')} {i.get('asof')} {i.get('value')}")
    if args.inspect:
        print("MOODREPORT " + json.dumps(report, separators=(",", ":"), allow_nan=False))
    if not o.get("n"):
        raise SystemExit("No text could be scored")


if __name__ == "__main__":
    main()
