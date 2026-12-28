# Rehoboam · Independent intelligence and prospective forecasting

[Public experiment](https://kulraj69.github.io/vivarium/intelligence.html) · [Market observatory](https://kulraj69.github.io/vivarium/markets.html) · [Evidence](https://github.com/Kulraj69/vivarium/tree/prediction-data/intelligence)

## Scientific question

Can a source-aware independent statistical model produce calibrated probabilities of real events, and how do its forecasts compare to contemporary public markets? We do not assume an advantage or promise performance. Current odds, spreads, volumes, embeddings of live odds, and liquidity are excluded from the predictive model. Historical *terminal binary outcomes* from the market are labels, not historical predictions. This is price-blind, not fully independent of the market's outcome taxonomy.

```mermaid
flowchart TD
  A[Public source APIs] --> B[World source adapters]
  B --> C[Timestamped world observations]
  H[Historical terminal market outcomes] --> D[Reference-class model]
  C --> D2[Reviewed FRED rate-history model]
  C --> N[Native time-series models]
  D --> E[Price-blind probability]
  D2 --> E
  Q[Current normalized Polymarket quote] --> F[Pair only after prediction]
  E --> F
  F --> L[Immutable first issue ledger]
  R[Confirmed terminal resolution] --> S[Paired Brier and log scoring]
  L --> S
  S --> W[Expert weight update for future forecasts]
  W --> D
  N --> V[Native outcome ledger]
  C --> V
  V --> N
```

## Source register

Adapters use fixed endpoints, bounded byte budgets, no secrets in evidence, no payment or order APIs. Data retrieved at run time is not confused with data known at a historical date. Failed/stale sources are visible; no invented values. Sources other than explicit model inputs are contextual rather than causal features.

| Source | Adapter | Data | Model role |
|---|---|---|---|
| Polymarket Gamma | existing prediction markets + terminal labels | exact binary question, rules hash, timestamp, price, outcome | historical outcome labels and same-contract benchmark; no current prices in prediction |
| Kalshi, Manifold | existing observatory | normalized public quotes | contextual comparison; not claimed equivalent |
| [FRED](https://fred.stlouisfed.org/) | CSV | US target rate, claims, CPI, WTI spot (EIA via FRED) | reviewed Fed-rate model, native claims/CPI; WTI contextual |
| [World Bank](https://datahelpdesk.worldbank.org/knowledgebase/articles/1886674-new-features-and-enhancements-in-the-v2-api) | v2 indicators | real GDP growth, US/China/India/world | annual context, not resolution labels |
| [IMF DataMapper](https://www.imf.org/external/datamapper/api/help) | v2 | GDP growth estimates/projections for US/China/India/world | context; forecasts distinct from observed values |
| [GDELT](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) | DOC 2.0 timeline | percent of monitored news mentioning trade tariffs or supply chain disruption | native coverage model; news attention, not event incidence |
| [EIA](https://www.eia.gov/dnav/pet/hist_xls/WCESTUS1w.xls) | published workbook | weekly US commercial crude inventory | native inventory forecast; supplements existing oil module |
| [USGS](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php) | M4.5+ monthly GeoJSON | count of closed UTC days | native counts, not earthquake location prediction |
| [Coinbase Exchange](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles) | public candles | BTC-USD closed daily candles | native benchmark research, not a trading instruction |
| [Copernicus](https://documentation.dataspace.copernicus.eu/APIs/OData.html) | public Sentinel-1 OData | bounded catalogue page of acquisition IDs/dates | metadata only, no satellite imagery processing or oil-volume inference |
| [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/area) | VIIRS area CSV | historical completed-day hotspots in California region | optional context, requires `FIRMS_MAP_KEY` |
| [SEC EDGAR](https://www.sec.gov/about/webmaster-frequently-asked-questions) | submissions JSON | NVIDIA latest periodic/event filing metadata | optional context, requires `SEC_USER_AGENT` with approved contact |
| [Metaculus](https://www.metaculus.com/api/) | intentionally disabled | no data retrieved | authenticated API, written permission for model development and appropriate data tier needed; no scraping workaround |

## Forecast engine

1. Fetch closed Polymarket questions by bounded domain searches and closed-market listing. Require explicit resolved terminal binary outcomes, exact title/terms fingerprint, close and closed timestamps at least one day before run. No open prices are training labels. De-duplicate provider IDs. Cap historical set at 1,200. Group sibling markets by source event where available; missing group IDs fall back to record identity, so independence is not guaranteed.
2. Compute smoothed global terminal-label frequency, domain rate, lexical-neighbor rate (Jaccard title tokens; minimum 0.22 similarity; shrink toward domain). At least 15 distinct historical groups; otherwise abstain absent a reviewed external model. These models can be weak for highly specific events. Training distribution and selection bias do not justify causal or calibrated claims.
3. A reviewed Polymarket 2026 no-Fed-rate-cut proposition is pinned to exact rules fingerprint. If matched, the FRED upper-bound target rate history estimates the probability of no cut in the remaining calendar-year window; effective-date proxy can differ from announcement timing. It is blended with reference-class estimates; cannot silently remap a changed contract.
4. Join contemporaneous exact Polymarket quote **after** probability computation. Maximum 15 minutes old, strict same terms as settlement ledger, minimum five minutes before close. Freeze the first pair per market ID, not each refresh; retain immutable run snapshots. Current rows may show first-issued pairs, not new current prices. Compare signed model-minus-market differences, not arbitrage signals.
5. Use confirmed binary verdicts from the existing market ledger only when issuance predates the verdict observation and the rules match. Changed/nonbinary outcomes excluded. Brier loss is (p-y)^2, log loss uses bounded probabilities for finite scores. Report paired counts, not scores if n=0. Experts are reweighted using negative exponential cumulative prospective Brier loss (last 120 same-domain scored observations, modest learning rate 0.25 and 10% floor mass). No retroactive forecast modification. Outcome selection bias and correlated contracts remain limitations. Repeated evaluation is chronological, not proof of significance.
6. Native forecasts set a strict threshold (last observed value), future target date aligned to the stream cadence, and forecast the binary event that the future value exceeds that threshold. Smoothed historical horizon-matched increase frequencies over full and recent history, with prospective Brier reweighting. Missing target observation is not a negative result. Native scores remain separate.

## Engineering acceptance criteria

- Price perturbation from 0.02 to 0.98 does not affect the model output for identical titles, labels, independent evidence, and prior scored ledger.
- Refuse stale quotes, changed contract fingerprints, already-resolved/too-close targets, invalid future observations, insufficient label support.
- First issue never rewritten; scores calculated against original pair; terminal binary outcome only.
- Native target and threshold retained until a future release is received; source hash retained at resolution.
- Unit tests exercise leakage, group support, paired settlement, native settlement, missing evidence and future-date rejection. Live workflow stores source health, run ID, SHA-256 digests, training labels and original estimates.
- Browser dashboard shows unavailable state, no synthetic placeholder odds.

## Run and operate

```bash
pip install -r requirements-signals.txt
python -m unittest core_tests.test_prediction_markets core_tests.test_independent_forecasts
python -m rehoboam.market_ledger /tmp/research/markets --identity 1-1 --run local
python -m rehoboam.independent_forecasts /tmp/research/intelligence /tmp/research/markets --identity 1-1 --run local
```

On GitHub, the existing prediction-markets workflow runs four times daily. It checks out the publication branch, observes quotes, checks terminal resolutions, ingests public evidence and issues forecasts, then publishes the market and intelligence directories. The run snapshot has its exact training labels and inputs; the latest JSON is only the current run's view. Source snapshots retain normalized values and response digests (not full raw payloads). Git history is auditable, not cryptographically immutable or protected against repository administrator rewriting. To extend NASA FIRMS, obtain the free key and store it as a repository Actions secret. For EDGAR, configure a legitimate contact user agent as a secret; never paste it in a public issue. For Metaculus request written permission and the appropriate data access separately. No accounts were created or API credentials requested automatically.

## Research limitations and upcoming work

- Reference classes do not read news articles or reason causally over world-state evidence; outside supported source-specific models, these are modest statistical baselines. Expand rule-reviewed adapters (inflation intervals, monetary policy, commodity bounds) and calibrate them on prospective data.
- Market comparison is observational; prices are not executable, and outcomes are adjudicated by the venue. No trading advice, simulated P&L, orders, accounts or wallet access.
- Once enough independent settled events accrue, add block-bootstrap confidence intervals and calibration reliability bins; compare fixed versus adaptive models using pre-registered time splits. No claim to outperform Polymarket before that experiment.
- Existing Atlas, oil, stress, and exchange replay projects remain unchanged. Copernicus metadata does not measure physical inventory; proprietary order books, images, and low-latency data require separate data access.
