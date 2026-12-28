# Regional trends and keyword research

[Open Trends](https://kulraj69.github.io/vivarium/trends.html) · [India](https://kulraj69.github.io/vivarium/trends.html?geo=IN) · [All countries](https://kulraj69.github.io/vivarium/trends.html?geo=ALL) · [Public snapshot](https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/attention/latest.json) · [Source history](https://github.com/Kulraj69/vivarium/commits/prediction-data/attention/latest.json)

## Reading the board

Choose a country, search the topic list and headlines, then select a row to see its evidence. **Search X** opens a live search for the term on X. **Find markets** searches the observed market questions for that text. Either search can have no results. Related stories provide context for an observed search spike. They cannot establish the cause of the spike or represent public opinion.

The activity filters count rows in the selected feed, region and search results. **New entries** were absent from that feed’s previous successful sample. **Climbing** means a better rank than in that sample. Both filters require comparable observations. Open the topic to check the comparison timestamp in UTC.

**Multi-country** finds the same normalized title in at least two countries on the same source. The match ignores case, repeated spaces and leading hash marks. It does not translate or infer related subjects. Select another country under **Across countries** to inspect its original feed row. The bars scale to the largest reported search bucket for that topic. A match alone cannot show which country saw the topic first.

The country list covers India, the United States, the United Kingdom, Canada, Australia, Singapore, Japan, Germany, France, Brazil, South Africa and the United Arab Emirates. India is the default. All countries combines the covered country feeds and keeps each country's own positions. Repeated phrases in different countries remain separate. Global discussion sources display their own scope. Choosing a country from the global discussion view returns you to regional search topics.

| Source | Unit | Scope and interpretation |
| --- | --- | --- |
| [Google Trends](https://support.google.com/trends/answer/3076011) | Estimated search traffic bucket | The public Trending Now RSS export gives a sample of recent queries per country. A label such as 200+ is an approximate bucket. The feed position is distinct from traffic order. |
| [X](https://docs.x.com/x-api/trends/get-trends-by-woeid) | Regional position and optional post count | The official Trends endpoint returns a location-specific list. Treat reported counts as provider totals with unspecified geographic scope. |
| [Mastodon](https://docs.joinmastodon.org/methods/trends/) | Tag uses and accounts | The mastodon.social instance supplies recent UTC days. The current day can be incomplete. |
| [Hacker News](https://github.com/HackerNews/API) | Comments and points | A sample from the first 18 top story IDs. Thread counts accumulate over the life of a story. |
| [Google Ads](https://support.google.com/google-ads/answer/3022575) | Average monthly searches, competition and top-of-page bid ranges | Local export from Keyword Planner, using the advertiser's chosen date range, language, network, targeting and account currency. |

List bars show the relative size of the displayed metric within the filtered results. Position change measures the difference in feed order between successful samples for the same source, country and normalized topic. A new entry means it was absent from the previous sample. Comparisons are suppressed for intervals below one minute or over 24 hours. Matching uses normalized spelling, whitespace, case and an optional leading hashtag. Translations and related concepts can remain unmatched.

## Google Ads

**Import an export.** In [Keyword Planner](https://ads.google.com/aw/keywordplanner/home), choose one target country and download historical keyword metrics. In Trends, select **Import Google Ads**, choose that country and open your CSV or tab-separated file. The parser accepts English headers and UTF-8 or BOM-marked UTF-16 text. The first ten lines should contain the header. The file limit is 5 MB and 10,000 keyword rows.

Required columns are `Keyword` and `Avg. monthly searches`. Optional columns include `Currency`, `Competition`, `Top of page bid (low range)`, `Top of page bid (high range)` and `Region` (two-letter code). If the export omits a country code, the selected country is your assertion of its geographic scope. Importing another file replaces the previous one. The first occurrence of a duplicate keyword wins. Numeric sorting accepts plain numbers and comma-grouped thousands. Ranges are shown as supplied.

The browser reads the file into tab memory. It neither uploads the contents nor stores them in the address bar, cookies or local storage. **Clear import** and a page reload remove the imported data. Exact normalized matches in the same country show ad metrics inside the public topic panel. The public snapshot never contains the import.

**Optional read-only API export.** The helper queries [Google Ads historical metrics](https://developers.google.com/google-ads/api/docs/keyword-planning/generate-historical-metrics) for one country's current Google Trends terms. Supply a short-lived Google Ads OAuth token in `GOOGLE_ADS_ACCESS_TOKEN` and the authorized customer ID in `GOOGLE_ADS_CUSTOMER_ID`. Set `GOOGLE_ADS_DEVELOPER_TOKEN` when required for the API account, and `GOOGLE_ADS_LOGIN_CUSTOMER_ID` for manager access. See [authorization and headers](https://developers.google.com/google-ads/api/rest/auth). Keep all credentials on the local machine.

```sh
python -m rehoboam.keyword_planner IN --currency INR
```

Use the actual account currency. The default path is `runs/planner-IN.csv` under the ignored runs directory. Import that file in the board. This single Google Search request uses API v26 and excludes adult keywords. Google can group near-duplicate terms. Identical estimates on close variants may refer to the same searches, so avoid summing them. Missing estimates remain absent. No campaign writes or ad spend are issued.

## X / Twitter

The official X collector starts disabled. The X tab always offers a link to the independent [Trends24](https://trends24.in/) directory when rankings are unavailable. Rehoboam does not collect or mirror that site's data. Google, Mastodon and Hacker News observations keep their own source labels.

To enable official X data for publication, first check your API plan, [request charges](https://docs.x.com/x-api/getting-started/pricing) and rights to publish the aggregate terms. Under **Settings → Secrets and variables → Actions** add a repository secret called `X_BEARER_TOKEN` and a repository variable called `X_TREND_REGIONS` with a comma-separated selection such as `IN,US`. Both settings are needed. Trigger **Regional attention data** in Actions or wait for its next run.

Each enabled country adds one X Trends request per run, with up to twenty results. A two-hour schedule targets 12 runs per day. Manual dispatches and collector code changes can add requests. Remove the variable to stop future requests. Snapshots are public in Git history. The collector stores aggregate trends and search links only. It does not retrieve individual X posts, profile people, or classify sentiment.

## Publication and failures

```mermaid
flowchart LR
  G[Country RSS] --> V[Validate source and time]
  X[Optional X Trends] --> V
  H[Hacker News] --> V
  M[Mastodon] --> V
  V --> D[Compare within source and country]
  D --> J[Public JSON on prediction-data]
  J --> T[Trends dashboard]
  J --> A[Atlas trend strip]
  P[Private Keyword Planner export] --> B[Browser memory]
  B --> T
```

The [collector workflow](../.github/workflows/attention.yml) is scheduled every two hours at minute 18 UTC. Actions can start late. Each run publishes `attention/latest.json` on `prediction-data`, using the same concurrency group as the market workflow. Each source has an independent status. If all feeds fail the previous snapshot stays intact. The board flags data over six hours old and the Atlas suppresses its stale topic strip. Refresh requests the latest published snapshot. It cannot force a provider poll.

This release keeps attention data separate from the forecast ledger. A useful follow-up would be a prospective test of whether a particular regional search signal improves a matched outcome forecast, using only observations actually available at the time.

## Reproduce

```sh
python -m unittest core_tests.test_attention core_tests.test_keyword_planner
python -m rehoboam.attention runs/attention
npm install --no-save --ignore-scripts playwright@1.56.1
CHROMIUM_PATH="$(command -v google-chrome)" node scripts/check_trends_ui.cjs runs/attention/latest.json
```

The UI test uses a published or locally collected snapshot, exercises country and global source switching, tests a temporary private export, checks several viewport widths, and verifies failure states. Open the static dashboard with a local web server using `python -m http.server 8000 --directory demo` and visit `http://localhost:8000/trends.html`.
