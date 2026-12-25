"""Append-only observation archive with revisions and as-of snapshots.

One JSON line per accepted value: {"t": period, "v": value, "rev": n, "seen": unix, "digest": hex}.
A period seen again with the same value adds nothing, so re-ingesting a batch is
idempotent. A changed value adds a new revision and never edits an old line, so a
snapshot taken at an earlier time still returns what was known then.
"""
import json
from pathlib import Path


def load(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def latest(records):
    """Newest revision of every period, as {period: value}."""
    out = {}
    for r in records:
        out[r["t"]] = r["v"]
    return dict(sorted(out.items()))


def as_of(records, cutoff):
    """What was known at unix time `cutoff`: the newest revision seen by then."""
    out = {}
    for r in records:
        if r["seen"] <= cutoff:
            out[r["t"]] = r["v"]
    return dict(sorted(out.items()))


def ingest(path, points, seen, digest):
    """Append new periods and corrections. Returns counts of what changed."""
    path = Path(path)
    records = load(path)
    known, revs = {}, {}
    for r in records:
        known[r["t"]] = r["v"]
        revs[r["t"]] = r["rev"]
    lines, added, revised = [], 0, 0
    for t, v in points:
        if t not in known:
            added += 1
            rev = 1
        elif known[t] != v:
            revised += 1
            rev = revs[t] + 1
        else:
            continue
        known[t], revs[t] = v, rev
        lines.append(json.dumps(dict(t=t, v=v, rev=rev, seen=seen, digest=digest),
                                sort_keys=True, separators=(",", ":"), allow_nan=False))
    if lines:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return dict(added=added, revised=revised, unchanged=len(points) - added - revised,
                periods=len(known), revisions=sum(r > 1 for r in revs.values()))
