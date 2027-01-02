# Add a live source

Most new sources take one line and about fifteen minutes. Your source then gets fetched every three hours, archived with every revision, checked for unusual readings, shown in Source health on the Atlas and served through the [open data API](API.md).

**Good candidates** are free, need no key or sign-up, publish on a regular schedule and measure something about the state of the world. Good first picks are in the [`good first issue` list](https://github.com/Kulraj69/vivarium/issues?q=is%3Aopen+label%3A%22good+first+issue%22), or you can [suggest a source](https://github.com/Kulraj69/vivarium/issues/new?template=new-source.yml).

## Set up (2 minutes)

Use [GitHub Codespaces](https://codespaces.new/Kulraj69/vivarium) for a ready environment in the browser, or run locally:

```sh
git clone https://github.com/Kulraj69/vivarium && cd vivarium
python -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements-mesa.txt -r requirements-evaluation.txt   # test dependencies, as CI uses
python -m unittest discover -s core_tests   # should print OK
```

The pulse engine itself needs only the Python standard library; the test suite also covers other engines, hence the install.

## Recipe 1: a FRED series (one line)

[FRED](https://fred.stlouisfed.org/) hosts hundreds of thousands of economic series with no key. Find the series code in its URL, for example `UNRATE` in `fred.stlouisfed.org/series/UNRATE`. Then add one line to `PULSE` in [`rehoboam/catalog.py`](../rehoboam/catalog.py):

```python
    fred("unemployment", "UNRATE", "US unemployment rate", "Economy", "%", "monthly", 24 * 45),
```

The arguments are: key (lowercase, unique), series code, display name, domain, unit, cadence, and hours after which the value counts as late. Allow for the series' publication lag.

## Recipe 2: count items in a JSON list (one line)

For any endpoint that returns a list (active storms, open alerts, current incidents), use the `json_count` kind:

```python
    Feed("storms", "Active tropical cyclones", "Hazards", "NOAA NHC",
         "https://www.nhc.noaa.gov/CurrentStorms.json", "json_count", "storms", "each run", 12,
         "https://www.nhc.noaa.gov/", params=dict(key="activeStorms")),
```

`params.key` names the list inside the JSON object. Leave it out if the response is the list itself.

## Recipe 3: a new format (a parser plus a test)

1. Add a function to [`rehoboam/parsers.py`](../rehoboam/parsers.py) that takes `(raw, feed, now)` and returns `[(period, value), ...]`. `period` is a date (`"2026-12-30"`) or an hour (`"2026-12-30T14"`). Use `check(condition, "reason")` to reject an unexpected shape with a named reason. Never guess a value.
2. Register it in `PARSERS` at the bottom of the file.
3. Add a `Feed(...)` to `PULSE` with `kind` set to your parser's name.
4. Add a small saved response to `fixtures()` in [`core_tests/test_pulse.py`](../core_tests/test_pulse.py) and a test that checks the parsed points, plus one that feeds it a broken response.

## Check it

```sh
python -m rehoboam.pulse --inspect --only unemployment    # fetches just your feed, writes nothing
python -m rehoboam.catalog > docs/SOURCES.md             # regenerates the source list
python -m unittest discover -s core_tests
```

`--inspect` prints the status, latest date, value and robust z-score. If it says `ok`, open a pull request. The template asks for the inspect output and the source's licence or terms. On merge, the next scheduled run starts archiving your source.

## Ground rules

- Use public, keyless sources whose terms allow reuse. Say in the PR if a provider limits reuse, as ICE does for the high-yield spread.
- No personal data: no individual posts, names or accounts. Aggregates only.
- Be polite to providers: one request per run, and respect their rate limits. The fetcher already spaces requests to the same host.
- A failed fetch must show as a failure. Never fill a gap with an old or made-up value.
