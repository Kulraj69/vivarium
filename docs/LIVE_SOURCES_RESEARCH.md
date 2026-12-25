# Rehoboam live sources and architecture

Researched on 25 December 2026. Feed behaviour was checked with GitHub Actions runs on the `feat/live-sources` branch.

## Bottom line

Add 18 keyless live feeds now and put every source behind one registry and one versioned archive. Then stop relying on GitHub’s own timer.

- **Sources:** market and credit stress from FRED, space weather from NOAA, natural hazards from USGS, NASA and GDACS, conflict news volume from GDELT, and shipping chokepoints from IMF PortWatch. All are free and need no API key.
- **Architecture:** today each engine fetches, checks and stores its own data its own way. The new layer puts all 34 sources in one catalog. Every observation lands in an append-only archive that keeps corrections as new revisions, so any past forecast can be replayed with the data known at the time. This is step 1 of the existing roadmap.
- **Scheduling:** GitHub says scheduled runs can be delayed or dropped under load. An outside timer that calls the workflows directly fixes that for free.
- **Still to add:** prediction-market prices (Kalshi, Polymarket) as a benchmark, WHO outbreak notices, and forecasts on the new feeds.

## Candidate live sources

Eighteen feeds are added on the branch. Four more are worth adding next. All are free and public. All but the last need no API key.

| Source | Domain | What it measures | Cadence | Plan |
| --- | --- | --- | --- | --- |
| [FRED VIXCLS](https://fred.stlouisfed.org/series/VIXCLS) | Markets | Expected S&P 500 volatility (VIX) | Daily | Added |
| [FRED T10Y2Y](https://fred.stlouisfed.org/series/T10Y2Y) | Economy | 10-year minus 2-year Treasury yield, a recession signal when negative | Daily | Added |
| [FRED BAMLH0A0HYM2](https://fred.stlouisfed.org/graph/?g=fVbi) | Credit | US high-yield bond spread | Daily | Added for display only: FRED keeps 3 years since April 2026, and ICE’s licence bars using it as a reference index for financial products |
| [FRED STLFSI4](https://fred.stlouisfed.org/series/STLFSI4) | Finance | St. Louis Fed Financial Stress Index; zero is normal, above zero is above-average stress | Weekly | Added |
| [FRED NFCI](https://fred.stlouisfed.org/series/NFCI) | Finance | Chicago Fed National Financial Conditions Index | Weekly | Added |
| [FRED DCOILWTICO](https://fred.stlouisfed.org/series/DCOILWTICO) | Energy | WTI crude spot price | Daily | Added |
| [FRED DHHNGSP](https://fred.stlouisfed.org/series/DHHNGSP) | Energy | Henry Hub natural gas spot price | Daily | Added |
| [NOAA solar wind](https://services.swpc.noaa.gov/products/solar-wind/) | Space weather | Solar wind speed, averaged by hour | Minutes | Added |
| [NOAA GOES X-rays](https://www.spaceweather.gov/content/data-access) | Space weather | Solar X-ray flux (flare strength), hourly peak | Minutes | Added |
| [USGS significant earthquakes](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php) | Hazards | Significant earthquakes per day | Minutes | Added |
| [NASA EONET](https://eonet.gsfc.nasa.gov/docs/v3) | Hazards | Open wildfire, severe-storm and volcano events | Each run | Added (3 feeds) |
| [GDACS](https://www.elastic.co/docs/reference/integrations/gdacs) | Hazards | Orange and red disaster alerts worldwide | Each run | Added |
| [GDELT DOC 2.0](https://jentic.com/apis/api.gdeltproject.org/gdelt.md) | Conflict | News volume about strikes, missiles and shelling | Daily | Added; one request at a time, at least 5 seconds apart |
| [IMF PortWatch](https://worldbank.github.io/alternative-data-for-crisis/notebooks/disruptions-business-trade/chokepoints-monitor.html) | Shipping | Daily ship transits through Hormuz, Suez and Panama | Daily, a few days behind | Added (3 feeds) |
| [Kalshi market data](https://docs.kalshi.com/getting_started/quick_start_market_data) | Benchmark | Market-implied probabilities for matching thresholds | Live | Next |
| [Polymarket Gamma](https://docs.polymarket.com/market-data/overview.md) | Benchmark | Same, from a second venue | Live | Next |
| [WHO Disease Outbreak News](https://www.who.int/api/news/diseaseoutbreaknews/sfhelp) | Health | Official outbreak notices | Irregular | Next |
| [FRED ALFRED vintages](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) | All FRED series | What each value was on a past date | On release | Next, for honest backtests (needs a free FRED key) |

The 16 sources already in use (4 stress indicators, NOAA Kp, USGS M4.5+ and 10 oil inputs) move into the same registry unchanged.

## Sources to avoid or defer

Skip anything that needs a sign-up, an approval or a paid licence until the free set has a track record. Those sources would also stop anyone else from reproducing the ledger.

| Source | Why not now | Workaround |
| --- | --- | --- |
| [ACLED conflict events](https://acleddata.com/api-documentation/getting-started) | API needs a myACLED account and acceptance of terms that limit reuse | GDELT news volume for now |
| [ReliefWeb API](https://apidoc.reliefweb.int/) | Every request needs a pre-approved appname, enforced since 1 November 2025 | GDACS and EONET cover hazards |
| [EIA API v2](https://www.eia.gov/opendata/documentation.php) | Needs a free key | Keep using EIA’s keyless bulk spreadsheets, as the oil engine already does |
| Kpler, Vortexa, freight indices | Paid | IMF PortWatch for chokepoints |
| GDELT beyond one query | One request every 5 seconds; heavier use gets HTTP 429 | One combined query per run |

## Current architecture and its weak points

Three separate engines each fetch, check and store their own data. They share a few helper functions but no common data layer. The versioned event log in `docs/ARCHITECTURE.md` is designed but not built.

| Weak point | Effect | Fix on the branch |
| --- | --- | --- |
| Each engine has its own fetch code (`sources.download`, `live.read_feed`, the oil pool) | Retries, size limits and error handling differ by engine | Pulse reuses one fetcher; the other engines can move over one at a time |
| History is kept as rolling windows inside each ledger | A revised value overwrites the old one, so the data seen when a forecast was issued can’t be rebuilt beyond its input hash | Append-only archive with revisions and an as-of lookup |
| No single list of sources | Adding a feed means editing an engine; health is spread across three reports | `rehoboam/catalog.py` lists all 34 sources; `docs/SOURCES.md` is generated from it and a test keeps the two in sync |
| Two jobs share one concurrency group | GitHub keeps only one pending run per group and cancels the older one, so a burst of triggers can drop a run | Pulse has its own group and rebases before pushing |
| GitHub’s timer runs the schedule | Runs were 4 to 8 hours apart on 22 to 24 December | Backup forecasts, plus a `tick` trigger for an outside timer |
| Formats are checked only when an engine runs | A changed file breaks the next forecast | Every parser rejects an unexpected shape with a named reason, and the format workflow now checks all pulse feeds on demand |

## Target architecture

One path for every source: a timer starts the run, the catalog says what to fetch, a format check names any fault, and the archive keeps every revision. The forecast engines then read a snapshot of what was known at issue time, instead of fetching for themselves.

```mermaid
flowchart LR
    T[Timer: tick + schedule] --> C[Catalog: 34 sources]
    C --> F[Fetch once per URL]
    F --> K{Format check}
    K -->|fail| S[Named status]
    K -->|pass| A[Append-only archive with revisions]
    A -.->|next| N[As-of snapshot]
    N -.-> E[3 forecast engines]
    E --> L[Locked ledger]
    L --> R[Scoring vs baseline]
    R --> P[Page, health table, Atom]
    S --> P
```

Solid steps run today; dotted steps are next.

The steps up to the archive are built for the 18 new feeds. The remaining step is moving the stress and Earth signals engines onto the archive, so their forecasts can be replayed from stored data alone.

## Scheduling

Use a free outside timer to start the jobs, and keep GitHub’s own schedule as a backup. GitHub documents that scheduled runs can be delayed under load, that the start of each hour is busy, and that queued runs can be dropped. A dropped run doesn’t fail; it just never happens. Scheduled workflows also stop after 60 days without repository activity.

| Option | Cost | Reliability | Setup |
| --- | --- | --- | --- |
| GitHub schedule alone (today) | Free | Ran 9 times in 59 hours on 22 to 24 December | None |
| GitHub schedule plus backup forecasts | Free | Covers gaps of up to about 15 hours for Earth signals | On the `fix/backup-forecasts` branch |
| [Cloudflare Workers cron trigger](https://blog.cloudflare.com/introducing-cron-triggers-for-cloudflare-workers/) calling the GitHub API | Free tier | Runs on Cloudflare’s timer, not GitHub’s queue | One small worker plus a fine-grained token with Actions write access on this repo only |
| Any hosted cron service calling the same API | Usually free | Depends on the service | Same token |

The branch adds a `repository_dispatch` event called `tick` to the Earth signals and pulse workflows. One authenticated POST to `/repos/Kulraj69/vivarium/dispatches` with `{"event_type":"tick"}` starts both. The stress job keeps its own schedule, because its targets are weeks away and a few hours of delay doesn’t cost a forecast.

## What is built and what comes next

The registry, archive, 18 feeds and source-health table are on the [feat/live-sources](https://github.com/Kulraj69/vivarium/compare/fix/backup-forecasts...feat/live-sources) branch. It sits on top of `fix/backup-forecasts`, so merge that one first. Nothing is merged.

| Check | Result |
| --- | --- |
| Unit tests | 84 pass, including 10 new ones for parsers, the archive, retries and the registry |
| Live feed check on GitHub Actions | 18 of 18 feeds fetched and parsed ([run](https://github.com/Kulraj69/vivarium/actions/runs/51729434994)) |
| Browser test of the page | Passes in Chrome; the new table shows all 18 rows from the saved snapshot |
| Archive guarantees | Re-ingesting a batch adds nothing; a correction adds a revision and earlier snapshots stay unchanged |

Three endpoints needed fixing during the live checks. NOAA’s old solar wind files now return 404; the feed uses `json/rtsw/rtsw_wind_1m.json`. GDACS’s app feed stops at 100 events, nearly all green, so the feed uses the search endpoint with a 30-day window. GDELT refused one run with HTTP 429, so that feed now retries twice, 8 and 16 seconds apart.

What the feeds showed on 25 December 2026: 3 ship transits a day through Hormuz on 20 December, against 52 for Suez and 30 for Panama. The US high-yield spread was 3.55%, flagged unusual at 5.1 robust standard deviations above its history. GDACS listed 5 orange alerts in the past 30 days: 4 droughts and 1 earthquake.

Next steps:

- [ ] Merge `fix/backup-forecasts`, then `feat/live-sources`
- [ ] Run Rehoboam pulse once from the Actions tab to start the archive
- [ ] Set up an outside timer that sends `tick` every hour
- [ ] Add Kalshi and Polymarket prices as a benchmark for matching thresholds
- [ ] Move the Earth signals engine onto the archive, then the stress engine
- [ ] After 30 days of archive, add threshold forecasts for two or three of the new feeds
- [ ] Add WHO Disease Outbreak News

## Sources

Feed behaviour (formats, 404s, rate limits, readings) comes from GitHub Actions runs on the branch on 25 December 2026. Repo facts come from the code and run history.

- [GitHub community: scheduled workflows delayed or dropped](https://github.com/orgs/community/discussions/201738)
- [Your GitHub Actions cron job can disappear without failing (HackerNoon)](https://hackernoon.com/your-github-actions-cron-job-can-disappear-without-failing)
- [Monitoring GitHub Actions scheduled workflows (DEV)](https://dev.to/vincentabolarin/how-to-monitor-github-actions-scheduled-workflows-2l5g)
- [Introducing Cron Triggers for Cloudflare Workers](https://blog.cloudflare.com/introducing-cron-triggers-for-cloudflare-workers/)
- [FRED: high-yield spread series notes](https://fred.stlouisfed.org/graph/?g=fVbi)
- [FRED: St. Louis Fed Financial Stress Index](https://fred.stlouisfed.org/graph/?g=1WVrw)
- [FRED: real-time periods and ALFRED](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html)
- [NOAA SWPC data access](https://www.spaceweather.gov/content/data-access)
- [NASA EONET v3 documentation](https://eonet.gsfc.nasa.gov/docs/v3)
- [GDACS integration notes (Elastic)](https://www.elastic.co/docs/reference/integrations/gdacs)
- [GDACS API quickstart](https://data.gdacs.org/Documents/2025/GDACS_API_quickstart_v1.pdf)
- [GDELT DOC 2.0 API notes (Jentic)](https://jentic.com/apis/api.gdeltproject.org/gdelt.md)
- [IMF PortWatch chokepoints methodology (World Bank)](https://worldbank.github.io/alternative-data-for-crisis/notebooks/disruptions-business-trade/chokepoints-monitor.html)
- [Kalshi public market data](https://docs.kalshi.com/getting_started/quick_start_market_data)
- [Polymarket market data overview](https://docs.polymarket.com/market-data/overview.md)
- [WHO Disease Outbreak News API](https://www.who.int/api/news/diseaseoutbreaknews/sfhelp)
- [ReliefWeb API](https://apidoc.reliefweb.int/)
- [ACLED API: getting started](https://acleddata.com/api-documentation/getting-started)
- [EIA API documentation](https://www.eia.gov/opendata/documentation.php)
