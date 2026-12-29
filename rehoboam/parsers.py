"""Turn raw public responses into (period, value) points. Standard library only.

Every parser checks the shape it expects and raises InvalidFeed with a short
reason, so a changed format is reported instead of silently producing numbers.
Periods are ISO strings: 'YYYY-MM-DD' for days, 'YYYY-MM-DDTHH:00Z' for hours.
Incomplete periods (today, the current hour) are dropped.
"""
import csv
import json
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from io import StringIO

from .live import InvalidFeed, check


def _now(now):
    return datetime.fromtimestamp(now, timezone.utc)


def _hour(dt):
    return dt.strftime("%Y-%m-%dT%H:00Z")


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _json(raw):
    text = raw.decode("utf-8-sig").strip()
    check(text and text[0] in "[{", "not a JSON response")
    return json.loads(text)


def fred(raw, feed, now):
    text = raw.decode("utf-8-sig")
    check(not text.lstrip().startswith("<"), "HTML instead of CSV")
    rows = list(csv.reader(StringIO(text)))
    check(rows and rows[0][:2] == ["observation_date", feed.params["code"]], "wrong FRED header")
    today = _now(now).date().isoformat()
    points = {}
    for row in rows[1:]:
        if len(row) < 2 or row[1] in ("", "."):
            continue
        check(len(row[0]) == 10 and row[0] <= today, "invalid FRED date")
        v = _num(row[1])
        check(v is not None, "invalid FRED value")
        if row[0] < today:
            points[row[0]] = v
    check(points, "empty FRED series")
    return sorted(points.items())


def swpc_rtsw(raw, feed, now):
    """Real-time solar wind, one object per minute. Hourly mean of the active spacecraft."""
    data = _json(raw)
    check(isinstance(data, list) and data and "time_tag" in data[0] and feed.params["column"] in data[0],
          "unexpected solar wind layout")
    rows = [r for r in data if r.get("active") is True] or data
    current = _hour(_now(now))
    buckets = defaultdict(list)
    for row in rows:
        v = _num(row.get(feed.params["column"]))
        if v is None:
            continue
        stamp = str(row["time_tag"])[:13] + ":00Z"
        if stamp < current:
            buckets[stamp].append(v)
    check(buckets, "no complete hours")
    return [(t, round(sum(vs) / len(vs), 1)) for t, vs in sorted(buckets.items())]


def swpc_plasma(raw, feed, now):
    """List of lists with a header row. Hourly mean of one column."""
    data = _json(raw)
    check(isinstance(data, list) and data and isinstance(data[0], list), "unexpected plasma layout")
    head = data[0]
    check("time_tag" in head and feed.params["column"] in head, "missing plasma columns")
    ti, ci = head.index("time_tag"), head.index(feed.params["column"])
    current = _hour(_now(now))
    buckets = defaultdict(list)
    for row in data[1:]:
        v = _num(row[ci])
        if v is None:
            continue
        stamp = str(row[ti]).replace(" ", "T")[:13] + ":00Z"
        if stamp < current:
            buckets[stamp].append(v)
    check(buckets, "no complete hours")
    return [(t, round(sum(vs) / len(vs), 3)) for t, vs in sorted(buckets.items())]


def swpc_xray(raw, feed, now):
    """GOES list of objects; long-wave band only; hourly peak flux."""
    data = _json(raw)
    check(isinstance(data, list) and data and "flux" in data[0] and "energy" in data[0],
          "unexpected X-ray layout")
    current = _hour(_now(now))
    peak = {}
    for row in data:
        if row.get("energy") != feed.params["band"]:
            continue
        v = _num(row.get("flux"))
        if v is None or v <= 0:
            continue
        stamp = str(row["time_tag"])[:13] + ":00Z"
        if stamp < current:
            peak[stamp] = max(v, peak.get(stamp, 0.0))
    check(peak, "no complete hours")
    return sorted(peak.items())


def usgs_daily(raw, feed, now):
    """Count distinct events per complete UTC day across the feed's window."""
    data = _json(raw)
    check(data.get("type") == "FeatureCollection" and "metadata" in data, "not a USGS feed")
    generated = data["metadata"]["generated"] / 1000
    check(abs(now - generated) <= 6 * 3600, "stale USGS feed")
    days = feed.params.get("days", 30)
    end = _now(now).date()
    counts = {(end - timedelta(days=i)).isoformat(): 0 for i in range(1, days)}
    seen = set()
    for f in data["features"]:
        if f["id"] in seen:
            continue
        seen.add(f["id"])
        day = datetime.fromtimestamp(f["properties"]["time"] / 1000, timezone.utc).date().isoformat()
        if day in counts:
            counts[day] += 1
    return sorted((t, float(v)) for t, v in counts.items())


def eonet_open(raw, feed, now):
    """Snapshot: open events in one category, stamped with the hour of the run."""
    data = _json(raw)
    check(isinstance(data.get("events"), list), "not an EONET events list")
    cat = feed.params["category"]
    n = sum(1 for e in data["events"]
            if e.get("closed") is None and any(c.get("id") == cat for c in e.get("categories", [])))
    return [(_hour(_now(now)), float(n))]


def gdacs_alerts(raw, feed, now):
    """Snapshot: GDACS events at orange or red alert level in the search window."""
    data = _json(raw)
    features = data.get("features") if isinstance(data, dict) else None
    check(isinstance(features, list), "not a GDACS feature list")
    check(all("alertlevel" in f.get("properties", {}) for f in features), "missing alertlevel")
    levels = {s.lower() for s in feed.params["levels"]}
    n = sum(1 for f in features if str(f["properties"]["alertlevel"]).lower() in levels)
    return [(_hour(_now(now)), float(n))]


def gdelt_volume(raw, feed, now):
    """Timeline volume intensity, averaged per complete UTC day."""
    text = raw.decode("utf-8", "replace").strip()
    check(text.startswith("{"), "GDELT refused: " + text[:60])
    data = json.loads(text)
    timeline = data.get("timeline") or []
    check(timeline and isinstance(timeline[0].get("data"), list), "no GDELT timeline")
    today = _now(now).date().isoformat()
    days = defaultdict(list)
    for p in timeline[0]["data"]:
        d = str(p["date"])
        day = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
        v = _num(p.get("value"))
        if v is not None and day < today:
            days[day].append(v)
    check(days, "empty GDELT timeline")
    return [(t, round(sum(vs) / len(vs), 5)) for t, vs in sorted(days.items())]


def portwatch(raw, feed, now):
    """ArcGIS feature query: daily transits through one chokepoint."""
    data = _json(raw)
    check("error" not in data, "ArcGIS error: " + str(data.get("error"))[:80])
    features = data.get("features")
    check(isinstance(features, list) and features, "no PortWatch rows")
    attrs = features[0].get("attributes", {})
    field = feed.params["field"]
    check("date" in attrs and field in attrs, "PortWatch fields: " + ",".join(sorted(attrs))[:200])
    points = {}
    for f in features:
        a = f["attributes"]
        d = a["date"]
        if isinstance(d, (int, float)):
            day = datetime.fromtimestamp(d / 1000, timezone.utc).date().isoformat()
        else:
            day = str(d)[:10].replace("/", "-")
        v = _num(a.get(field))
        if v is not None:
            check(points.get(day, v) == v, "conflicting PortWatch rows")
            points[day] = v
    return sorted(points.items())


def _mid(m):
    """Midpoint of the yes bid and ask, in dollars (equal to probability)."""
    bid, ask = _num(m.get("yes_bid_dollars")), _num(m.get("yes_ask_dollars"))
    if ask is None or ask <= 0:
        return bid
    return ask if bid is None else (bid + ask) / 2


def kalshi_ladder(raw, feed, now):
    """Snapshot: market-implied median of the next event in a series of 'above X' strikes."""
    data = _json(raw)
    markets = data.get("markets")
    check(isinstance(markets, list) and markets, "no open Kalshi markets")
    events = defaultdict(list)
    for m in markets:
        if m.get("strike_type") == "greater" and _num(m.get("floor_strike")) is not None:
            events[m["event_ticker"]].append(m)
    soon = []
    for ticker, ms in events.items():
        close = min(datetime.fromisoformat(m["close_time"].replace("Z", "+00:00")).timestamp() for m in ms)
        if close > now + 3600:
            soon.append((close, ticker))
    check(soon, "no upcoming Kalshi event")
    ladder = sorted((float(m["floor_strike"]), _mid(m)) for m in events[min(soon)[1]] if _mid(m) is not None)
    check(len(ladder) >= 3, "Kalshi ladder too short")
    survival, running = [], 1.0
    for strike, p in ladder:   # P(above k) cannot rise with k
        running = min(running, p)
        survival.append((strike, running))
    check(survival[0][1] >= 0.5, "median below the Kalshi ladder")
    check(survival[-1][1] < 0.5, "median above the Kalshi ladder")
    for (k0, p0), (k1, p1) in zip(survival, survival[1:]):
        if p0 >= 0.5 > p1:
            return [(_hour(_now(now)), round(k0 + (p0 - 0.5) / (p0 - p1) * (k1 - k0), 3))]


def kalshi_market(raw, feed, now):
    """Snapshot: probability of one named market."""
    m = _json(raw).get("market") or {}
    check(m.get("ticker") == feed.params["ticker"], "wrong Kalshi market")
    p = _mid(m)
    check(p is not None and 0 <= p <= 1, "no Kalshi price")
    return [(_hour(_now(now)), round(p, 4))]


def who_don(raw, feed, now):
    """Snapshot: WHO Disease Outbreak News items published in the last N days."""
    data = json.loads(raw.decode("utf-8", "replace"))
    items = data.get("value") if isinstance(data, dict) else None
    check(isinstance(items, list) and items, "no WHO outbreak items")
    cutoff = now - feed.params.get("days", 30) * 86400
    n = 0
    for item in items:
        stamp = item.get("PublicationDate") or item.get("DateCreated")
        check(isinstance(stamp, str) and len(stamp) >= 19, "missing WHO date")
        when = datetime.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
        n += when >= cutoff
    check(n < len(items), "WHO window wider than the page; raise $top")
    return [(_hour(_now(now)), float(n))]


def json_count(raw, feed, now):
    """Snapshot: length of a JSON list, optionally under one key."""
    data = _json(raw)
    key = feed.params.get("key")
    items = data.get(key) if key else data
    check(isinstance(items, list), "expected a list")
    return [(_hour(_now(now)), float(len(items)))]


PARSERS = dict(kalshi_ladder=kalshi_ladder, kalshi_market=kalshi_market, who_don=who_don,
               json_count=json_count, fred=fred, swpc_rtsw=swpc_rtsw, swpc_plasma=swpc_plasma, swpc_xray=swpc_xray, usgs_daily=usgs_daily,
               eonet_open=eonet_open, gdacs_alerts=gdacs_alerts, gdelt_volume=gdelt_volume,
               portwatch=portwatch)


def parse(raw, feed, now):
    check(raw, "empty response")
    try:
        return PARSERS[feed.kind](raw, feed, now)
    except InvalidFeed:
        raise
    except (KeyError, TypeError, IndexError, ValueError, AttributeError) as exc:
        raise InvalidFeed(f"unexpected {feed.kind} schema ({type(exc).__name__})") from exc
