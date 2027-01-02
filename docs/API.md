# Open data API

Everything Rehoboam computes is published as plain files on two data branches. You can read them from a browser, a notebook, a spreadsheet script or a cron job. There's no key, no sign-up and no rate limit beyond GitHub's own. CORS is open, so `fetch()` works from any web page.

## Quick start

```sh
curl -s https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/mood/latest.json | jq .overall
```

```python
# pip install "rehoboam-data[pandas] @ git+https://github.com/Kulraj69/vivarium#subdirectory=clients/python"
import rehoboam_data as rd
print(rd.summary())
rd.series("hormuz")            # daily ship transits, latest revision per day
rd.frame("mood_history")       # pandas DataFrame of every mood run (needs the [pandas] extra)
```

```js
import * as rd from "https://cdn.jsdelivr.net/gh/Kulraj69/vivarium@main/clients/js/rehoboam-data.mjs";
const mood = await rd.mood();
```

On the command line, `rehoboam-data summary`, `rehoboam-data list` and `rehoboam-data rows sofr --csv > sofr.csv` cover most needs.

## Endpoints

Base URL: `https://raw.githubusercontent.com/Kulraj69/vivarium/<branch>/<path>`. The client name works in both clients, as in `rd.get("stress")`.

| Client name | Branch / path | What it holds | Updated (UTC) |
| --- | --- | --- | --- |
| `mood` | `prediction-data/mood/latest.json` | Emotion mix of trending headlines, Google News top stories, Mastodon, Bluesky, Lemmy and Hacker News, by source, country and topic; shifts; Bluesky trends; sentiment indices | Every 3 h at :43 |
| `mood_history` | `prediction-data/mood/history.jsonl` | One line per mood run: overall, source, country and top-story shares | Every 3 h |
| `trends` | `prediction-data/attention/latest.json` | Trending searches in 12 countries with the headlines behind them | Every 2 h at :18 |
| `markets` | `prediction-data/markets/latest.json` | Prediction-market snapshots, locked forecasts and calibration | 00:43, 06:43, 12:43, 18:43 |
| `forecasts` | `prediction-data/intelligence/latest.json` | Reference-class forecasts, outcomes and scores | Same as markets |
| `research` | `prediction-data/research/latest.json` | Daily research editions and specialist performance | Same as markets |
| `pulse` | `forecast-data/pulse.json` | Latest value, freshness, percentile and robust z-score of 36 live sources | Every 3 h at :17 |
| *(archive)* | `forecast-data/archive/<key>.jsonl` | Full history of one live source, every revision kept | With pulse |
| `stress` | `forecast-data/stress.json` | Economy, geopolitics, energy and supply-chain threshold forecasts | 02:19, 08:19, 14:19, 20:19 |
| `stress_ledger` | `forecast-data/stress-ledger.json` | Every stress forecast with its outcome and score | Same as stress |
| `energy` / `energy_ledger` | `forecast-data/energy.json`, `energy-ledger.json` | Weekly Brent forecasts, model weights and outcomes | Same as stress |
| `earth` / `earth_ledger` | `forecast-data/live.json`, `ledger.json` | Six-hour geomagnetic and earthquake forecasts and outcomes | Every 30 min |
| `feed` | `forecast-data/atlas.atom` | Atom feed of new forecasts and results | Same as stress |

GitHub skips some scheduled runs under load, so treat the times as targets. Check freshness before trusting a value:

- **JSON snapshots** carry a timestamp (`checked` in Unix seconds, or `published_at` in ISO 8601) and a format marker (`version` or `schema`).
- **JSONL lines** carry their own time: `t` (ISO 8601) in mood history; `t` (the observed period), `seen` (Unix seconds when fetched) and `rev` in the archive.
- **The Atom feed** uses the standard `<updated>` element on the feed and on each entry.

## Formats worth knowing

**Archive lines** (`archive/<key>.jsonl`) look like `{"t": "2026-12-30", "v": 4.2, "rev": 1, "seen": 1798574062, "digest": "…"}`. A corrected value arrives as a new line with a higher `rev`, and old lines are never edited. To replay what was known at a moment, keep lines with `seen` before it. To get the current history, keep the highest `rev` for each `t`. `rd.series()` does that for you. The list of keys is `rd.series_keys()`, or the `feeds` object in `pulse.json`.

**Mood shares** are fractions of 1 across joy, sadness, anger, fear, disgust, surprise and neutral. `polarity` is joy minus the four negative emotions, from −1 to +1. `shifts.items` lists emotions at least 3.5 robust standard deviations from their median over up to 56 earlier runs. `shifts.pending` names groups that don't have enough history yet. See [MOOD.md](MOOD.md) for the method and its limits.

**Pulse feeds** carry `value`, `asof`, `status` (`ok`, `late` or an error), `percentile` and `z` against that feed's own history, and `unusual` when `|z| ≥ 3.5`.

## Live badges

Any README can show a badge that updates itself:

```markdown
![World mood](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FKulraj69%2Fvivarium%2Fprediction-data%2Fmood%2Fbadge.json)
![Live sources](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FKulraj69%2Fvivarium%2Fforecast-data%2Fpulse-badge.json)
```

## Embeds

Put a live card on a blog, in Notion or on a dashboard:

```html
<iframe src="https://kulraj69.github.io/vivarium/embed.html?card=mood" width="540" height="190" style="border:0" loading="lazy" title="World mood by Rehoboam"></iframe>
<iframe src="https://kulraj69.github.io/vivarium/embed.html?card=sources&theme=dark" width="540" height="230" style="border:0" loading="lazy" title="Live world signals by Rehoboam"></iframe>
```

`card` is `mood` or `sources`. `theme` is `light` or `dark`.

## Terms

The code is MIT-licensed. Rehoboam's derived numbers (shares, scores, forecasts) are free to reuse with a link back. Each upstream source keeps its own terms, and [SOURCES.md](SOURCES.md) names every provider. One example: the ICE high-yield spread may be shown but not used as a reference index for a financial product. No post text, author names or links to individual posts are ever published. Please don't try to rebuild them.

If you build something with this data, [open an issue](https://github.com/Kulraj69/vivarium/issues/new?template=built-with.yml) and it can be listed in the README.
