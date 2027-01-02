"""Collect the pulse feeds, archive them with revisions and publish a health report.

    python -m rehoboam.pulse DIR        collect, append to DIR/archive/*.jsonl, write DIR/pulse.json
    python -m rehoboam.pulse --inspect  collect without writing and print what each feed returned
    python -m rehoboam.pulse --inspect --only KEY [KEY ...]   check just these feeds (new sources)

A failed feed keeps its archived history and is reported with its error, never
filled in. A reading is flagged unusual when it sits more than 3.5 robust
standard deviations (median and MAD) from its own trailing history.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
import sys
import tempfile
import time
from datetime import timedelta
from urllib.error import HTTPError
from urllib.parse import urlsplit

from .archive import ingest, latest, load
from .catalog import PULSE, registry
from .live import InvalidFeed, save
from .parsers import parse
from .sources import download

VERSION = "pulse-v1"
KEEP = 400      # newest points accepted per feed per run
HISTORY = 180   # trailing points used to judge the latest reading
MIN_HISTORY = 30
UNUSUAL = 3.5
SPARK = 60


def start_of(period):
    if len(period) == 10:
        return int(datetime.fromisoformat(period).replace(tzinfo=timezone.utc).timestamp())
    return int(datetime.strptime(period, "%Y-%m-%dT%H:00Z").replace(tzinfo=timezone.utc).timestamp())


def robust_z(history, x, log_scale=False):
    """Distance of x from the median of history, in MAD units scaled to one SD."""
    if log_scale:
        history = [math.log10(v) for v in history if v > 0]
        x = math.log10(x) if x > 0 else None
    if x is None or len(history) < MIN_HISTORY:
        return None
    med = median(history)
    mad = median(abs(v - med) for v in history)
    if mad == 0:
        return None
    return (x - med) / (1.4826 * mad)


def summarise(feed, series, now):
    periods, values = list(series), list(series.values())
    last, x = periods[-1], values[-1]
    age = (now - start_of(last)) / 3600
    history = values[:-1][-HISTORY:]
    z = robust_z(history, x, feed.log_scale)
    below = sum(v <= x for v in history)
    return dict(status="ok" if age <= feed.max_age_h else "late", asof=last, value=x,
                previous=values[-2] if len(values) > 1 else None,
                age_h=round(age, 1), z=None if z is None else round(z, 2),
                unusual=z is not None and abs(z) >= UNUSUAL,
                percentile=round(below / len(history), 3) if history else None,
                n=len(values), spark=values[-SPARK:], spark_from=periods[-SPARK:][0])


def resolve(feed, now):
    """Fill the date window in URLs that take one."""
    today = datetime.fromtimestamp(now, timezone.utc).date()
    return (feed.url.replace("{today}", today.isoformat())
            .replace("{from30}", (today - timedelta(days=30)).isoformat()))


def fetch_all(feeds, fetch, now, wait=time.sleep, clock=time.time):
    patient = {resolve(f, now) for f in feeds if f.params.get("patient")}
    hosts = {}
    for url in dict.fromkeys(resolve(f, now) for f in feeds):
        hosts.setdefault(urlsplit(url).netloc, []).append(url)

    def one(url):
        # Rate-limited hosts (GDELT asks for one request every 5 seconds and
        # shared CI addresses often exceed it) get two slower retries.
        tries = 3 if url in patient else 1
        for attempt in range(tries):
            try:
                return url, (fetch(url), int(clock()))
            except HTTPError as exc:
                error = exc
                if exc.code != 429 or attempt == tries - 1:
                    break
                wait(8 * (attempt + 1))
            except Exception as exc:  # reported per feed below
                return url, exc
        return url, error

    def host(urls):
        # One request at a time per provider, with a pause for rate-limited ones.
        out = []
        for i, url in enumerate(urls):
            if i and url in patient:
                wait(1.5)
            out.append(one(url))
        return out
    with ThreadPoolExecutor(max_workers=6) as pool:
        return dict(pair for batch in pool.map(host, hosts.values()) for pair in batch)


def describe(exc):
    if isinstance(exc, HTTPError):
        return f"HTTP {exc.code}"
    return "unavailable"


def engine_health(root):
    """Status of the sources the other engines collect, read from their reports."""
    out = {}
    def read(name):
        path = root / name
        return json.loads(path.read_text()) if path.exists() else {}
    stress, live_report, energy = read("stress.json"), read("live.json"), read("energy.json")
    for key, f in stress.get("feeds", {}).items():
        out[key] = dict(engine="stress", status=f.get("status"), asof=f.get("asof"))
    for key, f in live_report.get("feeds", {}).items():
        asof = f.get("as_of")
        out[key] = dict(engine="live", status=f.get("status"),
                        asof=datetime.fromtimestamp(asof, timezone.utc).strftime("%Y-%m-%dT%H:00Z")
                        if isinstance(asof, (int, float)) else None)
    for key, f in energy.get("sources", {}).items():
        out[key] = dict(engine="energy", status=f.get("status"), asof=f.get("asof"))
    return out


def collect(root, now=None, fetch=download, feeds=PULSE, write=True, wait=time.sleep):
    root = Path(root)
    clock = (lambda: now) if now else time.time  # receipt times follow the run's clock
    now = int(now or time.time())
    bodies = fetch_all(feeds, fetch, now, wait, clock)
    report = dict(version=VERSION, checked=now, registered=len(registry()), feeds={})
    for feed in feeds:
        meta = dict(name=feed.name, domain=feed.domain, provider=feed.provider, unit=feed.unit,
                    cadence=feed.cadence, info=feed.info, note=feed.note, status="unavailable")
        path = root / "archive" / f"{feed.key}.jsonl"
        got = bodies[resolve(feed, now)]
        error = None
        try:
            if isinstance(got, Exception):
                raise got
            raw, received = got
            points = parse(raw, feed, received)[-KEEP:]
            digest = sha256(raw).hexdigest()
            if write:
                meta.update(ingest(path, points, received, digest))
                series = latest(load(path))
            else:
                series = dict(points)
            meta.update(summarise(feed, series, now), digest=digest)
        except InvalidFeed as exc:
            error = str(exc)
        except Exception as exc:
            error = describe(exc)
            print("FETCH", feed.key, type(exc).__name__, str(exc)[:120], file=sys.stderr)
        if error:
            archived = latest(load(path)) if write else {}
            if archived:
                meta.update(summarise(feed, archived, now))
            meta["status"] = error
            print(f"::warning::{feed.key} {error}")
        report["feeds"][feed.key] = meta
    report["engines"] = engine_health(root)
    if write:
        save(root / "pulse.json", report)
        save(root / "pulse-badge.json", badge(report))
    return report


def badge(report):
    """A shields.io endpoint badge for how many live sources are fresh."""
    feeds = report["feeds"].values()
    fresh, total = sum(1 for f in feeds if f.get("status") == "ok"), len(report["feeds"])
    share = fresh / total if total else 0
    color = "brightgreen" if share == 1 else "yellow" if share >= 0.9 else "orange" if share >= 0.7 else "red"
    return dict(schemaVersion=1, label="live sources", message=f"{fresh}/{total} fresh", color=color, cacheSeconds=3600)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", type=Path)
    parser.add_argument("--inspect", action="store_true", help="fetch and parse without writing")
    parser.add_argument("--only", nargs="+", metavar="KEY", help="with --inspect, check only these feed keys")
    args = parser.parse_args()
    if args.only and not args.inspect:
        parser.error("--only works with --inspect, so a partial run never overwrites pulse.json")
    feeds = PULSE
    if args.only:
        known = {f.key for f in PULSE}
        missing = sorted(set(args.only) - known)
        if missing:
            parser.error(f"unknown feed key(s): {', '.join(missing)}; keys are listed in docs/SOURCES.md")
        feeds = [f for f in PULSE if f.key in args.only]
    if args.inspect:
        with tempfile.TemporaryDirectory() as tmp:
            report = collect(tmp, write=False, feeds=feeds)
    else:
        if args.directory is None:
            parser.error("give a directory or --inspect")
        args.directory.mkdir(parents=True, exist_ok=True)
        report = collect(args.directory)
    ok = 0
    for key, f in report["feeds"].items():
        ok += f["status"] == "ok"
        print(f"{key:20} {f['status']:28} asof={f.get('asof')} value={f.get('value')} "
              f"n={f.get('n')} z={f.get('z')}")
    print(f"PULSE {ok}/{len(report['feeds'])} feeds current")
    if args.inspect and not args.only:
        print("REPORT " + json.dumps(report, separators=(",", ":"), allow_nan=False))
    if ok == 0:
        raise SystemExit("No pulse feed available")


if __name__ == "__main__":
    main()
