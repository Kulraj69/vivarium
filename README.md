# Rehoboam · The Forecast Atlas

[![World mood](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FKulraj69%2Fvivarium%2Fprediction-data%2Fmood%2Fbadge.json)](https://kulraj69.github.io/vivarium/mood.html) [![Live sources](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FKulraj69%2Fvivarium%2Fforecast-data%2Fpulse-badge.json)](https://kulraj69.github.io/vivarium/#source-health) [![Open in GitHub Codespaces](https://img.shields.io/badge/Codespaces-open-24292f?logo=github)](https://codespaces.new/Kulraj69/vivarium) [![MIT licence](https://img.shields.io/badge/licence-MIT-0c6b57)](LICENSE)

**What did the model predict before the data came out?** Rehoboam publishes dated forecasts for oil, jobs, geopolitical news coverage and supply chains. Each estimate stays on the record when the outcome arrives.

[Open the Atlas](https://kulraj69.github.io/vivarium/) · [Explore regional trends](https://kulraj69.github.io/vivarium/trends.html) · [Follow new forecasts and results](https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/atlas.atom) · [Check the ledger](https://github.com/Kulraj69/vivarium/tree/forecast-data) · [Architecture](docs/ARCHITECTURE.md) · [Methods](docs/CRISIS.md) · [Roadmap](docs/ROADMAP.md)

[![Rehoboam Forecast Atlas with an engraved globe, indicator histories and a dated Brent forecast](docs/atlas.jpg)](https://kulraj69.github.io/vivarium/)

## Get started, integrate and save

- [Start here](https://kulraj69.github.io/vivarium/?panel=guide) opens a short guide to forecasts, attention and performance. Browse without signing in.
- [Connect a feed](https://kulraj69.github.io/vivarium/?panel=data) offers six JSON snapshots and two Atom feeds. Copy a URL, cURL command, Python example or browser JavaScript. Test feed checks reachability and basic shape. Always check the issue date separately.
- [My desk](https://kulraj69.github.io/vivarium/?panel=account) saves a link to your current view. Choose **Save on device** for this browser or **Save to account** to name it and sync it through [ChatGPT sign-in](https://rehoboam-my-desk.kulraj-1343.chatgpt.site/). Removing a local save leaves account copies untouched. Live topics and markets can expire. Saved views link to data and do not archive it.
- Under **My desk**, expand **Usage analytics** to opt in or out. [Account architecture, analytics and deployment](services/desk/README.md) covers the privacy boundary and how to run the tests.

## Try one forecast in a minute

I built this as a side project after watching *Westworld*. I kept coming back to one question. Would a forecasting computer admit where it got things wrong?

1. Open [the Brent forecast for 2–8 January 2027](https://kulraj69.github.io/vivarium/#monitor/energy/2027-01-08). Rehoboam put a **21.9%** chance on a weekly average at least 10% away from $87.20 per barrel. Both $78.48 and $95.92 count as crossing the threshold.
2. Choose **Copy brief** for a source, issue time and link to this exact forecast. For a spreadsheet, filter the ledger by Energy and export CSV.
3. Choose **Follow forecasts** and paste the Atom link into your reader. The next forecast and the eventual outcome are separate entries. Polls without changes stay quiet.

If you write a weekly briefing, [tell me what you would need to cite one forecast](https://github.com/Kulraj69/vivarium/issues/new?template=atlas-feedback.md). If you work on forecasting, [challenge the baseline](docs/CRISIS.md). You can also star the repo to find it again.

## Use the data in one line

Every number here is an open file with no key, updated by scheduled jobs: world mood by country and source, 36 live signals with full revision history, trending searches in 12 countries, and every forecast with its outcome. [Endpoints and formats](docs/API.md).

```sh
pip install "git+https://github.com/Kulraj69/vivarium#subdirectory=clients/python"
rehoboam-data summary                      # the state of the world in three lines
rehoboam-data rows hormuz --csv > hormuz.csv
```

```js
import * as rd from "https://cdn.jsdelivr.net/gh/Kulraj69/vivarium@main/clients/js/rehoboam-data.mjs";
const { overall } = await rd.mood();
```

You can put a [live card](docs/API.md#embeds) on your site with one iframe, or a [live badge](docs/API.md#live-badges) in your README. To add a feed, [add a live source](docs/ADD_A_SOURCE.md); it usually takes one line. [Show what you built](https://github.com/Kulraj69/vivarium/issues/new?template=built-with.yml) and it can be listed here. See [CONTRIBUTING](CONTRIBUTING.md) for other ways to help.

## What the Atlas measures

Select a domain to see the source history, target window, threshold and model weights. Each numbered arc is a share of one quadrant. Its length measures probability, independent of the geography beneath it. Each release can introduce a different target week or month, so the change across issues compares distinct events.

| Domain | What counts as stress | Source |
| --- | --- | --- |
| Economy | Weekly US initial claims at least 15% above the four-week mean at issue | US Labor Department via FRED |
| Geopolitics | A week of geopolitical risk coverage at or above its trailing 90th percentile | Caldara and Iacoviello |
| Energy | A weekly Brent average at least 10% above or below the price at issue | US EIA |
| Supply chains | Monthly global pressure at least one standard deviation above average | New York Fed |

The worker checks for new releases four times per day. Forecasts cover future weeks or months. Rehoboam locks each probability before the target period begins, measures the eventual error and adjusts three model weights independently for each domain.

The forecasts measure **indicator thresholds**. They do not establish the probability of war, recession or a system-wide emergency. Revised historical replays appear separately from prospective results. Predictive skill is still an open question.

[Stress protocol](docs/CRISIS.md) · [Forecast engine](rehoboam/stress.py) · [Latest JSON](https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/stress.json) · [Scheduled runs](https://github.com/Kulraj69/vivarium/actions/workflows/stress.yml)

```sh
python -m pip install -r requirements-signals.txt
mkdir -p runs/stress
python -m rehoboam.stress runs/stress
python -m rehoboam.feed runs/stress
```

## Regional trends and keyword research

[Explore 12 countries](https://kulraj69.github.io/vivarium/trends.html?geo=ALL) · [Google Ads and X setup](docs/TRENDS.md) · [Public trends snapshot](https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/attention/latest.json)

Select a trending Google search to see related headlines, other countries with the same term, links to X discussions and a search of observed markets. Browse Mastodon hashtags and Hacker News threads with their own metrics. The public collector runs on a two-hour schedule. Official X rankings require opt-in access. Import historical Google Ads Keyword Planner metrics privately in the browser to compare monthly demand with current search activity.

## Prediction market observatory

[Open the prediction market atlas](https://kulraj69.github.io/vivarium/markets.html) · [Public immutable evidence ledger](https://github.com/Kulraj69/vivarium/tree/prediction-data/markets) · [Integration architecture and research protocol](docs/PREDICTION_MARKETS.md)

Polymarket, Kalshi and Manifold public read-only observations form a separate external intelligence layer: binary questions, UTC snapshots, domain filters, comparable history, large probability changes and first-observation settlement scoring. Market prices are not Rehoboam’s forecasts, and no orders, wallets or betting functions are included. Cross-provider disagreements are shown only for reviewed equivalent questions. The acquisition workflow runs four times daily.

## Independent intelligence: prospective forecast experiment

[Open the live independent forecasting lab](https://kulraj69.github.io/vivarium/intelligence.html) · [Evidence and scores](https://github.com/Kulraj69/vivarium/tree/prediction-data/intelligence) · [Model card and source register](docs/INDEPENDENT_FORECASTS.md)

Rehoboam computes price-blind forecasts using historical terminal labels, a reviewed FRED policy-rate model and independent data-series forecasts. Every paired estimate is locked against a contemporaneous Polymarket observation of the identical contract. The engine learns from confirmed future outcomes by reweighting experts; Brier and log loss are measured on identical outcomes, never backfilled. World-source coverage includes FRED, World Bank, IMF, GDELT, EIA, USGS, Coinbase and Copernicus metadata, with conditional NASA FIRMS and EDGAR adapters. Metaculus remains permission-gated. The reference-class forecasts are experimental, not evidence of an edge.

## Daily intelligence and public track record

[**Read the daily intelligence brief**](https://kulraj69.github.io/vivarium/brief.html) · [**Audit live performance**](https://kulraj69.github.io/vivarium/brief.html#performance) · [Model cards & architecture](docs/DAILY_INTELLIGENCE.md) · [Atom feed](https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/research/daily/feed.atom)

Rehoboam publishes the first successful UTC daily edition from its real world and market observations. Domain-specific models forecast jobless claims, US CPI, crude inventory, WTI spot, BTC daily close and earthquake counts, and abstain when data are unavailable. A rule-reviewed Canadian CPI challenger produces price-blind probabilities against two exact Polymarket contracts. Four separate prospective scorecards report Brier loss, log loss, calibration, model-band coverage and benchmark comparison only after real outcomes settle. The frozen research ledger, markdown editions and raw JSON live on the [prediction-data branch](https://github.com/Kulraj69/vivarium/tree/prediction-data/research). Current-vintage historical analogs are not proof of forecasting skill.

## Market microstructure for HFT research

[Read the illustrated handbook](https://kulraj69.github.io/vivarium/handbook.html) · [GitHub documentation](docs/HFT.md) · [C++ replay and Python tools](hft/) · [Recorded run](https://github.com/Kulraj69/vivarium/actions/runs/51655054318)

Replay best quotes, measure local feature costs and compare midpoint versus microprice with simulated feed delays. On one historical AAPL session, the midpoint produced lower error across all ten comparisons. The separate weekly context service has explicit expiry. There is no order routing.

![AAPL replay across five feed delays](docs/figures/delay.svg)

### Durable market capture and passive execution experiments

[Passive execution research and charts](https://github.com/Kulraj69/vivarium/tree/execution-research/hft/execution-results) · [Live capture evidence ledger](https://github.com/Kulraj69/vivarium/tree/execution-research/hft/capture-ledger) · [Engineering methods](docs/EXECUTION_LAB.md)

The next phase adds a rotating, disk-backed collector with independent wire replay, sealed manifests and quota controls, plus a passive post-only order study using visible execution messages, two queue-ahead assumptions, partial fills and ten-level liquidation. Bounded GitHub capture checks recur twice daily; continuous raw collection runs locally. The research remains read-only.

### Exchange feeds and depth-10 execution research

[Measured report and charts](https://github.com/Kulraj69/vivarium/tree/market-research/hft/results) · [Full architecture and reproduction guide](docs/MARKET_REPLAY.md) · [Research workflow](https://github.com/Kulraj69/vivarium/actions/workflows/market-research.yml)

The next-phase research layer consumes Kraken and Coinbase public L2 updates with integrity checks and replays five public historical NASDAQ depth-10 samples. The latency study distinguishes feed delay from order-arrival delay and checks displayed liquidity, spread crossing and hypothetical fees. Actual input availability and results are published by CI; no raw provider data or orders are published.


## Oil research

[Compare the three Brent estimates](https://kulraj69.github.io/vivarium/#oil) · [Source register and protocol](docs/ENERGY.md) · [Public data](https://github.com/Kulraj69/vivarium/tree/forecast-data)

The energy page compares the original forecast with storage and oil-flow experiments. Ten additional public series have source links and observation dates. Choose a replay year, export the matched weeks and compare squared probability errors. Historical results use revised data. Only issued predictions count toward live performance.

## Earth signals

The [Earth signals view](https://kulraj69.github.io/vivarium/#live) uses the separate [six-hour protocol](docs/LIVE.md).

| Public source | Question for each six-hour UTC window |
| --- | --- |
| [NOAA Space Weather Prediction Center](https://www.swpc.noaa.gov/products/planetary-k-index) | Will the estimated planetary Kp index reach 3 or more? |
| [USGS earthquake catalog](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php) | Will at least four earthquakes of magnitude 4.5 or higher be recorded worldwide? |

A scheduled job asks GitHub to check both feeds twice an hour. GitHub skips many of those runs, so each run also files backup forecasts for later windows. Each published forecast stays fixed. Once a window closes and observations have had two hours to arrive, the engine measures its error, flags surprising outcomes and adjusts the weights of three simple models. The dashboard shows those weights, pending results, forecast history and the error of a simple baseline.

These are experimental estimates of aggregate activity. They have no established predictive advantage and cannot locate or time an individual earthquake. Use official services for warnings.

```mermaid
flowchart TD
    A[NOAA] --> C[Validate and aggregate]
    B[USGS] --> C
    C --> D[Closed windows]
    D --> E[Three probability estimates]
    E --> F[Locked forecast]
    D --> G[Later observation]
    F --> H[Measure error]
    G --> H
    H --> I[Update model weights]
    I --> E
    H --> J[Public audit]
    F --> J
```

### Run the Earth signals engine

Python 3.12 and the standard library are enough. The first command starts an independent local ledger. Subsequent runs reuse it. The public schedule runs separately on GitHub.

```sh
python -m rehoboam.live runs/observations --init
python -m rehoboam.live runs/observations
python -m unittest discover -s core_tests -p test_live.py
```

[Inspect the code](rehoboam/live.py) · [Read the latest JSON](https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/live.json) · [See each scheduled run](https://github.com/Kulraj69/vivarium/actions/workflows/forecast.yml)

## Live sources

The [source health table](https://kulraj69.github.io/vivarium/#live) tracks 36 more public feeds every three hours:

- **Markets and finance:** VIX, the 10-year yield, the 10y–2y curve, 5-year breakeven inflation, high-yield spreads, SOFR, two Fed stress indices, the yuan and bitcoin (all FRED)
- **Prediction markets:** Kalshi's market-implied next Fed upper bound, unemployment rate, GDP growth and WTI settlement (the median of each strike ladder), and the probability of a 2027 recession
- **Energy:** daily WTI and Henry Hub
- **Hazards and health:** significant earthquakes, NASA EONET wildfires, storms and volcanoes, GDACS orange and red alerts, active tropical cyclones, US volcanoes at elevated alert, and WHO outbreak notices
- **Space weather:** solar wind and X-rays
- **Conflict:** GDELT conflict news volume
- **Shipping:** daily ship transits through Hormuz, Bab el-Mandeb, Suez, the Cape of Good Hope, Panama, Malacca, the Taiwan Strait and the Bosporus (IMF PortWatch)

None needs an API key.

Every value lands in an append-only archive on the forecast-data branch. A correction adds a revision instead of overwriting, so any past forecast can be replayed with what was known at the time. A reading is flagged when it sits more than 3.5 robust standard deviations from its own history. These feeds are monitored, not forecast yet.

[Source registry](docs/SOURCES.md) · [Research and source choices](docs/LIVE_SOURCES_RESEARCH.md) · [Collector](rehoboam/pulse.py) · [Latest report](https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/pulse.json)

```sh
python -m rehoboam.pulse --inspect      # fetch and parse every feed, write nothing
python -m rehoboam.pulse runs/pulse     # archive and report locally
python -m unittest core_tests.test_pulse
```

GitHub can skip scheduled runs for hours. To drive the Earth signals and pulse jobs from an outside timer, send `{"event_type":"tick"}` to `POST /repos/Kulraj69/vivarium/dispatches` with a fine-grained token that has Actions write access to this repository only.

## Synthetic scenario lab

The [scenario lab](https://kulraj69.github.io/vivarium/#watch) tests intervention logic on a separate synthetic supply system.

- **Detect** a sustained resource decline using only the observations so far.
- **Forecast** how often it develops into a shortage if nobody intervenes.
- **Compare** cash aid, direct deliveries, retaining essentials and leaving trade alone.
- **Verify** the leading response against fresh draws. Inspect the uncertainty, cost and harm checks.
- **Audit** what actually happened in the original synthetic episode after freezing the decision.

### Run your own scenario

Use Python 3.12 from the repository root.

```sh
python -m pip install -r requirements-core.txt
python -m rehoboam
```

Open [Scenario lab](http://127.0.0.1:8790/#watch), select **New run**, change severity or seed and run the watch. The initial case is saved. A fresh watch runs locally and can take a minute or more. The [knowledge base](http://127.0.0.1:8790/#guide) is searchable. [Futures](http://127.0.0.1:8790/futures) supports manual scenario comparisons.

For a reproducible JSON result, run the same monitor without the UI.

```sh
python -m rehoboam watch rehoboam_examples/scenario.json --draws 5 --checks 10 --horizon 28 > result.json
```

<details>
<summary><strong>Reference experiment and false alarm</strong></summary>

The monitor alerted at epoch 16. The no-aid replay experienced its first shortage at 35 and crossed the sustained crisis threshold at 42. Forecast onset was 37. The timing estimate was five steps early.

| Response | Median shortfalls prevented | Improvements over no aid | Median public spend | Median export revenue lost |
| --- | ---: | ---: | ---: | ---: |
| Retain essentials | 99.5 | 10/10 | 0 | 1,445 |
| Deliveries | 32 | 10/10 | 838 | 108 |
| Cash aid | −11 | 3/10 | 809 | 14 |
| No aid | 0 | — | 0 | 0 |

The leading response kept food and water in local markets. It sacrificed income. The 95% Wilson interval for improvement over no aid was 72.2–100% under simulated persistence. Each draw varies replenishment loss and decision ordering. The two top options improved on no aid equally often. The size of the improvement decided the ranking.

Change just one input, ending the drought at 18 instead of 45, and the monitor issues the same alert but no one ever goes short. **The false alarm is part of the demo.** See [recorded trials](rehoboam_examples/watch.json) and [controls](rehoboam_examples/controls.json).

</details>

### Offline calibration experiment

Run `python -m rehoboam.calibration` to replay the saved observations. After 20 warm-up episodes, the mean squared probability error over 75 further episodes was 0.4756 for raw stress projections, 0.2523 after correction and 0.2532 for a simple frequency baseline. The corrected estimate closely tracks that baseline. The experiment has yet to demonstrate a reliable advantage over it.

## Test the model

Find a missed crisis, report a policy that helps on average but hurts a district, or add uncertainty about recovery time. [Start with the case protocol](CONTRIBUTING.md).

[Runtime and API](docs/FORECAST_LAB.md) · [Research roadmap](docs/ROADMAP.md) · [Case submission guide](CONTRIBUTING.md) · [Earlier project notes](https://github.com/Kulraj69/vivarium/blob/0e376cd8d2bb64dc5dfc43b767b68d0ff5dc50c0/README.md)

The scenario lab uses synthetic data throughout. Recommendations are advisory. No action is automatically applied. The repository URL and internal Python engine retain the historical Vivarium name for compatibility.

## Reproduce the Atlas

Run the following from the repository root to rebuild the self-contained HTML with the checked-in observations. Opening the file directly uses the snapshot. HTTP builds request the public report and visibly mark a saved copy when the network is unavailable. The CSV export covers the selected domain or all domains in the current report, up to 24 issues per indicator. Older links on the web can also load the full forecast ledger.

```sh
python -c "from pathlib import Path; from vivarium_core.projection_ui import render_watch; Path('demo/Rehoboam.html').write_text(render_watch(True))"
python -m unittest discover -s core_tests
```

## Maintaining the public interface

The public pages share [navigation markup](vivarium_core/interface.py), [styles](demo/desk.css) and [navigation and UTC formatting](demo/desk.js). Atlas sections have a separate navigation bar. The daily brief and its [track record](https://kulraj69.github.io/vivarium/brief.html#performance) share one document.

Run these commands from the repository root after editing the interface. The rebuild uses Pandoc for the handbook. The check can run without Pandoc.

```sh
python scripts/sync_interface.py
python scripts/sync_interface.py --check
```

The rebuild embeds assets in the portable Atlas and handbook, updates the other four pages and versions their asset URLs. Commit the generated files together with the source changes. The [browser checks](scripts/check_desk_ui.cjs) compare navigation, content width, heading size and background at six viewport widths. They also test the track record deep link.

## Atlas credits

The map uses [Natural Earth 1:110m land](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_land.geojson). Coordinates in [coasts.json](vivarium_core/coasts.json) are flattened longitude and latitude pairs in hundredths of a degree. The embedded fonts are subsets of [EB Garamond](https://github.com/google/fonts/tree/main/ofl/ebgaramond) under the [SIL Open Font License](vivarium_core/fonts/OFL.txt). See the [launch notes](docs/LAUNCH.md) for the first reader experiment and sample posts.

## Mood and psychology

[Explore the psychology of public attention](https://kulraj69.github.io/vivarium/mood.html?signal=curiosity&compare=sources&geo=ALL#psychology). Compare 27 language signals across sources or regional news feeds, see how one text can shift a score, and test whether higher search activity coincides with stronger language. These are measurements of sampled writing. They cannot tell us how a population feels.

[Mood](https://kulraj69.github.io/vivarium/mood.html) shows how public writing feels: the headlines behind each country's trending searches, each country's Google News top stories, popular posts on Mastodon, Bluesky and Lemmy, and Hacker News titles, scored by an open GoEmotions classifier into joy, sadness, anger, fear, disgust, surprise and neutral. Beside them sit consumer sentiment, economic policy uncertainty, the crypto Fear & Greed index, news tone, Bluesky's trending topics and Wikipedia's most-read pages. A What changed panel flags any emotion that moves well outside its usual range for a source or country. Only aggregates are published. [Method and limits](docs/MOOD.md).
