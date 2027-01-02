"""Read Rehoboam's public data in one line. No API key, no dependencies.

    import rehoboam_data as rd
    rd.mood()["overall"]["dominant"]          # the strongest non-neutral emotion right now
    rd.series("hormuz")                       # daily Hormuz ship transits, latest revision per day
    rd.frame("mood_history")                  # a pandas DataFrame, if pandas is installed

Every file is published by a scheduled GitHub Actions job to a data branch of
https://github.com/Kulraj69/vivarium and served with open CORS, so the same URLs
work from a browser, a notebook or a spreadsheet script.
"""
import csv
import io
import json
import sys
from urllib.request import Request, urlopen

__version__ = "0.1.0"

RAW = "https://raw.githubusercontent.com/Kulraj69/vivarium/{branch}/{path}"

# name: (branch, path, what it holds)
ENDPOINTS = {
    "mood": ("prediction-data", "mood/latest.json",
             "Emotion mix of trending headlines, top stories and social posts by source, country and topic"),
    "mood_history": ("prediction-data", "mood/history.jsonl",
                     "One line per mood run: overall, source, country and top-story emotion shares"),
    "trends": ("prediction-data", "attention/latest.json",
               "Trending searches in 12 countries with the headlines behind them"),
    "markets": ("prediction-data", "markets/latest.json",
                "Prediction-market snapshots, locked forecasts and calibration"),
    "forecasts": ("prediction-data", "intelligence/latest.json",
                  "Reference-class forecasts, outcomes and scores"),
    "research": ("prediction-data", "research/latest.json", "Daily research editions and specialist performance"),
    "pulse": ("forecast-data", "pulse.json", "Health and latest value of every live source feed"),
    "stress": ("forecast-data", "stress.json", "Economy, geopolitics, energy and supply-chain stress forecasts"),
    "stress_ledger": ("forecast-data", "stress-ledger.json", "Every stress forecast with its outcome"),
    "earth": ("forecast-data", "live.json", "Six-hour Earth signal forecasts (geomagnetic, earthquakes)"),
    "earth_ledger": ("forecast-data", "ledger.json", "Every Earth signal forecast with its outcome"),
    "energy": ("forecast-data", "energy.json", "Weekly oil forecasts and model weights"),
    "energy_ledger": ("forecast-data", "energy-ledger.json", "Every oil forecast with its outcome"),
    "feed": ("forecast-data", "atlas.atom", "Atom feed of new forecasts and results"),
}


def url(name, series=None):
    """The raw URL for an endpoint name, or for one archived series with name="archive"."""
    if name == "archive":
        if not series or not all(c.isalnum() or c == "_" for c in series):
            raise ValueError("archive needs a series key such as 'hormuz'; see rd.series_keys()")
        return RAW.format(branch="forecast-data", path=f"archive/{series}.jsonl")
    if name not in ENDPOINTS:
        raise KeyError(f"unknown endpoint {name!r}; choose from {', '.join(ENDPOINTS)}")
    branch, path, _ = ENDPOINTS[name]
    return RAW.format(branch=branch, path=path)


def _fetch(address, timeout=30):
    request = Request(address, headers={"User-Agent": f"rehoboam-data/{__version__}"})
    with urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8")


def _lines(text):
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def get(name, fetch=_fetch):
    """Download one endpoint. JSON files become dicts, JSONL becomes a list of dicts, Atom stays text."""
    text = fetch(url(name))
    path = ENDPOINTS[name][1]
    if path.endswith(".jsonl"):
        return _lines(text)
    if path.endswith(".json"):
        return json.loads(text)
    return text


def mood(fetch=_fetch):
    return get("mood", fetch)


def pulse(fetch=_fetch):
    return get("pulse", fetch)


def trends(fetch=_fetch):
    return get("trends", fetch)


def series_keys(fetch=_fetch):
    """Keys of every live series with archived observations, e.g. hormuz, sofr, vix, solar_wind."""
    return sorted(k for k, f in pulse(fetch)["feeds"].items() if (f.get("n") or 0) > 0)


def series(key, fetch=_fetch):
    """One archived series as [{"t": period, "v": value, "rev": n}], keeping the latest revision per period."""
    latest = {}
    for row in _lines(fetch(url("archive", key))):
        if row["t"] not in latest or row.get("rev", 0) >= latest[row["t"]].get("rev", 0):
            latest[row["t"]] = row
    return [dict(t=t, v=latest[t]["v"], rev=latest[t].get("rev", 1)) for t in sorted(latest)]


def _rows(name, fetch):
    if name == "mood_history":
        out = []
        for h in get("mood_history", fetch):
            row = {"t": h.get("t"), "polarity": h.get("polarity")}
            row.update({f"overall_{k}": v for k, v in (h.get("overall") or {}).items()})
            for source, shares in (h.get("sources") or {}).items():
                row.update({f"{source}_{k}": v for k, v in (shares or {}).items()})
            out.append(row)
        return out
    if name == "topics":
        return [{k: v for k, v in t.items() if not isinstance(v, (dict, list))} | t.get("shares", {})
                for t in mood(fetch)["topics"]]
    if name == "pulse":
        return [{"key": k, **{f: v for f, v in feed.items() if not isinstance(v, (dict, list))}}
                for k, feed in pulse(fetch)["feeds"].items()]
    return series(name, fetch)


def rows(name, fetch=_fetch):
    """Flat rows for "mood_history", "topics", "pulse" or any archived series key."""
    return _rows(name, fetch)


def frame(name, fetch=_fetch):
    """Like rows(), as a pandas DataFrame. Needs pandas: pip install "rehoboam-data[pandas]"."""
    import pandas as pd  # optional dependency
    return pd.DataFrame(rows(name, fetch))


def to_csv(records):
    if not records:
        return ""
    fields = list(dict.fromkeys(k for r in records for k in r))
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return out.getvalue()


def summary(fetch=_fetch):
    """A few plain lines on the state of the world, as the data has it now."""
    m, p = mood(fetch), pulse(fetch)
    o = m["overall"]
    feeds = p["feeds"].values()
    healthy = sum(1 for f in feeds if f.get("status") == "ok")
    lines = [f"Mood: {'mostly neutral' if o['shares']['neutral'] >= 0.5 else 'mostly ' + o['dominant']}, "
             f"strongest feeling {o['dominant']} ({o['shares'][o['dominant']]:.0%}), "
             f"{o.get('texts', o.get('n'))} texts scored",
             f"Live sources: {healthy} of {len(p['feeds'])} fresh"]
    flagged = [f for f in feeds if f.get("unusual") and f.get("status") == "ok"]
    for f in flagged[:5]:
        unit = f.get("unit") or ""
        unit = unit if unit == "%" else f" {unit}" if unit else ""
        lines.append(f"Unusual: {f['name']} at {f.get('value')}{unit} "
                     f"({f.get('z', 0):+.1f} robust SDs, as of {f.get('asof')})")
    return "\n".join(lines)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help"):
        print("usage: rehoboam-data summary | list | get NAME | rows NAME [--csv] | url NAME")
        print("       rows NAME: mood_history, topics, pulse or a series key such as hormuz")
        return 0
    cmd, rest = args[0], args[1:]
    if cmd == "summary":
        print(summary())
    elif cmd == "list":
        for name, (_, _, what) in ENDPOINTS.items():
            print(f"{name:14} {what}")
        print(f"{'archive':14} Daily history of each live series: rows SERIES_KEY")
    elif cmd == "url" and rest:
        print(url(rest[0]) if rest[0] in ENDPOINTS else url("archive", rest[0]))
    elif cmd == "get" and rest:
        data = get(rest[0])
        print(data if isinstance(data, str) else json.dumps(data, indent=1))
    elif cmd == "rows" and rest:
        records = rows(rest[0])
        print(to_csv(records) if "--csv" in rest else json.dumps(records, indent=1))
    else:
        print("unknown command; try --help", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
