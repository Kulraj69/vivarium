"""Issue immutable six-hour forecasts, settle with later observations and reweight experts."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import time
from urllib.request import Request, urlopen

URLS = {
    "noaa": "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json",
    "usgs": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson",
}
HOUR = 3600
WINDOW = 6 * HOUR
LAG = 2 * HOUR
CUT = {"noaa": 3, "usgs": 4}
# Each run also issues backups for later windows. GitHub often skips scheduled
# runs for hours, and a window without a forecast can never be backfilled.
AHEAD = 3
VERSION = "six-hour-v1"


class InvalidFeed(ValueError):
    pass


def check(condition, reason):
    if not condition:
        raise InvalidFeed(reason)


def number(x):
    check(type(x) in (float, int) and math.isfinite(x), "invalid numeric value")
    return x


def normalize(key, data, now):
    """Return closed UTC block values and source freshness timestamp (Unix seconds)."""
    end = now // WINDOW * WINDOW
    starts = range(end - 24 * WINDOW, end, WINDOW)
    if key == "noaa":
        if data and isinstance(data[0], list):
            data = [dict(zip(data[0], row, strict=True)) for row in data[1:]]
        samples = {}
        for row in data:
            dt = datetime.fromisoformat(row["time_tag"])
            when = int((dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp())
            check(when % (3 * HOUR) == 0 and when <= now, "invalid Kp time")
            if when + 3 * HOUR > now:
                continue
            kp = float(row["Kp"] if "Kp" in row else row["kp"])
            check(0 <= kp <= 9 and int(row["station_count"]) > 0, "invalid Kp sample")
            check(samples.get(when, kp) == kp, "conflicting Kp samples")
            samples[when] = kp
        check(samples and max(samples) + 3 * HOUR >= now - 5 * HOUR, "stale Kp series")
        blocks = {s: max(samples[s], samples[s + 3 * HOUR]) for s in starts
                  if s in samples and s + 3 * HOUR in samples}
        return blocks, max(samples) + 3 * HOUR
    meta, rows = data["metadata"], data["features"]
    generated = int(number(meta["generated"]) / 1000)
    check(-120 <= now - generated <= HOUR, "stale USGS feed")
    check(data["type"] == "FeatureCollection" and meta["status"] == 200 and
          meta["count"] == len(rows) and rows and meta["url"] == URLS["usgs"],
          "incomplete USGS feed")
    blocks, seen = dict.fromkeys(starts, 0), {}
    for row in rows:
        props = row["properties"]
        stamp = number(props["time"]) / 1000
        check(generated - 8 * 86400 <= stamp <= generated + 120, "invalid origin time")
        identity = row["id"]
        check(isinstance(identity, str) and identity, "missing event ID")
        record = (stamp, number(props["mag"]), props["type"])
        if identity in seen:
            check(seen[identity] == record, "conflicting event revisions")
            continue
        seen[identity] = record
        slot = int(stamp) // WINDOW * WINDOW
        if slot in blocks and record[1] >= 4.5 and record[2] == "earthquake":
            blocks[slot] += 1
    # A newly crossed boundary may be newer than the supplied bulletin.
    if generated < end:
        blocks.pop(end - WINDOW, None)
    return blocks, generated


def experts(bits, gap=2):
    def frequency(values):
        return (1 + sum(values)) / (len(values) + 2)
    # gap counts blocks from the latest observation to the target. The primary
    # forecast skips the window underway, so its gap is two.
    matching = [bits[i + gap] for i in range(len(bits) - gap) if bits[i] == bits[-1]]
    return [frequency(bits), frequency(bits[-4:]), frequency(matching)]


def weights(rows):
    # Bounded memory prevents any model from permanently losing its vote.
    recent = [r for r in rows if "y" in r][-60:]
    scores = [math.exp(-sum((r["experts"][j] - r["y"])**2 for r in recent))
              for j in range(3)]
    return [s / sum(scores) for s in scores]


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def update(key, previous, data, now):
    blocks, as_of = normalize(key, data, now)
    state = deepcopy(previous)
    end = now // WINDOW * WINDOW
    rows = state["rows"]
    early = state.setdefault("early", [])
    state.update(status="ok", received=now, as_of=as_of, source_hash=digest(data),
                 observation=[[s, blocks[s]] for s in sorted(blocks)])
    # Once a window can no longer receive its primary forecast, the most recent
    # backup issued before the window becomes its record. The others stay archived.
    taken = {r["start"] for r in rows}
    backups = {}
    for row in early:
        if now >= row["start"] - 900 and row["start"] not in taken:
            best = backups.get(row["start"])
            if best is None or row["gap"] < best["gap"]:
                backups[row["start"]] = row
    if backups:
        early[:] = [r for r in early if all(r is not b for b in backups.values())]
        rows.extend(backups.values())
        rows.sort(key=lambda r: r["start"])
    for row in rows:
        start = row["start"]
        if "y" in row or row.get("expired") or now < start + WINDOW + LAG:
            continue
        if start not in blocks:
            if start < end - 24 * WINDOW:
                row["expired"] = True
            continue
        actual = blocks[start]
        y = int(actual >= CUT[key])
        residual = y - row["p"]
        row.update(y=y, actual=actual, resolved=now, residual=residual,
                   loss=residual**2, baseline_loss=(y - row["experts"][0])**2,
                   surprise=abs(residual) >= .75, resolution_hash=state["source_hash"])
    # The latest block whose observations have had LAG to arrive.
    cutoff = (now - LAG) // WINDOW * WINDOW
    # One primary forecast per window (gap 2, issued during the previous window)
    # and at most one backup per window and gap. Never backfill after a start.
    due = []
    for k in range(1, AHEAD + 1):
        start, gap = cutoff + k * WINDOW, k + 1
        if now >= start - 900 or any(r["start"] == start for r in rows):
            continue
        if gap > 2 and any(r["start"] == start and r["gap"] == gap for r in early):
            continue
        due.append((start, gap))
    if not due:
        return state
    times = list(range(cutoff - 20 * WINDOW, cutoff, WINDOW))
    if not all(t in blocks for t in times):
        state["status"] = "incomplete history"
        return state
    values = [blocks[t] for t in times]
    w = weights(rows)
    for start, gap in due:
        probs = experts([int(v >= CUT[key]) for v in values], gap)
        (rows if gap == 2 else early).append(dict(
            start=start, issued=now, cutoff=cutoff, gap=gap, values=values,
            experts=probs, weights=w, p=sum(a*b for a,b in zip(probs,w)),
            issue_hash=state["source_hash"]))
    return state


def summary(state):
    out = dict(version=VERSION, checked=state["checked"], feeds={})
    for key, stream in state["feeds"].items():
        scored = [r for r in stream["rows"] if "y" in r]
        recent = scored[-12:]
        def mean(name):
            return sum(r[name] for r in scored) / len(scored) if scored else None
        out["feeds"][key] = dict(
            **{k:v for k,v in stream.items() if k not in ("rows", "early")},
            rows=stream["rows"][-32:], n=len(scored), weights=weights(scored),
            backups=sum(r.get("gap", 2) > 2 for r in scored),
            loss=mean("loss"), baseline=mean("baseline_loss"),
            surprises=sum(r["surprise"] for r in scored),
            drift=len(recent)==12 and sum(r["loss"]-r["baseline_loss"] for r in recent)/12 > .05)
    return out


def cycle(previous, inputs, now):
    check(previous["version"] == VERSION and now >= previous["checked"], "incompatible ledger")
    state = deepcopy(previous)
    state["checked"] = now
    for key in URLS:
        stream = state["feeds"][key]
        try:
            if key not in inputs:
                raise InvalidFeed("source unavailable")
            state["feeds"][key] = update(key, stream, inputs[key], now)
        except InvalidFeed as exc:
            stream["status"] = str(exc)
        except (KeyError, TypeError, IndexError, ValueError, OverflowError, OSError):
            stream["status"] = "invalid source schema"
    return state


def empty():
    return dict(version=VERSION, checked=0, feeds={k:dict(rows=[]) for k in URLS})


def read_feed(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Rehoboam/1.0 (github.com/Kulraj69/vivarium)"}),
                         timeout=20) as response:
                raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise ValueError("oversized response")
                return json.loads(raw)
        except (OSError, ValueError) as exc:
            if attempt == 2:
                print("Feed request failed:", type(exc).__name__)
                return None
            time.sleep(2**attempt)


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, allow_nan=False, sort_keys=True, indent=1)+"\n")
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--init", action="store_true", help="allow a new empty ledger")
    parser.add_argument("--from-dir", type=Path, help="read saved NOAA and USGS responses")
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    path = args.directory / "ledger.json"
    old = empty() if args.init and not path.exists() else json.loads(path.read_text())
    inputs = {}
    for key, url in URLS.items():
        result = (json.loads((args.from_dir / (key+".json")).read_text())
                  if args.from_dir else read_feed(url))
        if result is not None:
            inputs[key] = result
    state = cycle(old, inputs, int(time.time()))
    save(path, state)
    save(args.directory / "live.json", summary(state))
    for key, stream in state["feeds"].items():
        print(key, stream["status"], len(stream["rows"]), "issued")
        if stream["status"] != "ok":
            print("::warning::"+key+" "+stream["status"])


if __name__ == "__main__":
    main()
