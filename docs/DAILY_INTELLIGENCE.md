# Rehoboam: daily intelligence and prospective forecasting

[**Daily intelligence**](https://kulraj69.github.io/vivarium/brief.html) · [**Public track record**](https://kulraj69.github.io/vivarium/brief.html#performance) · [**Research data**](https://github.com/Kulraj69/vivarium/tree/prediction-data/research) · [**Subscribe (Atom)**](https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/research/daily/feed.atom)

The main project is an open-source world-observation and probabilistic forecasting computer. This release adds specialized, auditable models and a daily publication to the existing observation pipeline. It does not implement a game, life simulator, trading bot, or deterministic prediction of the future.

## Architecture

```mermaid
flowchart TD
    A[Public market APIs] --> B[Timestamped normalized market snapshot]
    C[Official world data] --> D[Source health and vintage hashes]
    B --> E[First-issued reference-class forecast ledger]
    D --> F[Native specialist model registry]
    D --> G[Rule-reviewed contract challenger]
    B -->|Exact contract and contemporaneous benchmark| G
    B --> H[Market outcome checks]
    D --> I[Exact native target outcome checks]
    H --> J[Append-only research ledger]
    I --> J
    E --> K[Four separate evaluation lanes]
    F --> J
    G --> J
    J --> K
    D --> L[Freeze first successful UTC daily brief]
    B --> L
    K --> L
    K --> M[Public performance dashboard]
    L --> M
    L --> N[JSON, Markdown, Atom archive]
```

The same six-hour GitHub Actions acquisition runs the original market ledger, independent intelligence, then the research publication step. A successful acquisition publishes all three trees atomically to the `prediction-data` branch; failures leave the previously published evidence intact. No new purchase, credentials, broker or deployment backend is required. GitHub Pages reads the public JSON with no sign-in. A daily edition is the first successful observation of a UTC date, not a guarantee of a midnight delivery; later runs update the live desk and scores, never revise that edition. If no run succeeds that day, no edition is invented.

## Model cards

All probabilities are experimental and current-vintage. Native binary events are strictly **target value > last known reference value**. Target dates identify future observation/reference periods, not data release times or deadlines. Native weekly targets follow each source's reported weekday. Monthly dates mean the first day of the future reference month, not a value observed on that date. The WTI target is the next weekday, which may be a holiday; missing exact target observations are excluded, never filled by interpolation.

| Domain / source | Model family | Estimator and issue target | Limitations |
|---|---|---|---|
| Economy / FRED ICSA | Shrunk AR | log(1+x) level; bounded AR(1) coefficient, recent mean and rolling-origin errors; next weekly period | Revisions, weekly gaps, holidays, nonstationarity |
| Economy / FRED CPIAUCSL | Robust log drift | Median of recent 12 monthly log increments times horizon; rolling-origin log errors; next future monthly period | CPI revisions, changing inflation regime; not headline unadjusted inflation |
| Energy / EIA WCESTUS1 | Seasonal inventory deltas | Historical change over same horizon ending within ±28 calendar days of target day of year; next reporting week | Inventory policy and structural changes |
| Energy / FRED DCOILWTICO | Volatility analog | Historical exact calendar-day spot-price changes standardized by preceding 30-step MAD and rescaled to current volatility | Spot, not futures; holiday exclusions; regime shifts |
| Financial / Coinbase BTC-USD | Volatility analog | Same analog method over exact daily horizon; nonnegative closes | One exchange, discontinuities and regime shifts |
| Earth / USGS | Gamma-Poisson count | Recent 21-day rate and overdispersion; deterministic predictive CDF grid; future UTC day | Counts can be revised; no location, magnitude, individual quake or disaster prediction |
| Trade / GDELT | Shrunk AR | Recent article-coverage level and rolling residuals (only when enough valid data is accessible) | Coverage is not crisis truth, source currently rate-limited |
| Economy / StatCan + Polymarket | December CPI seasonal analogs | Historical December/November all-items NSA CPI ratios applied to latest November; two exact contract comparisons | Limited correlated analogs; first release rounding, rule changes, delayed-release fallback not modeled |

For an empirical predictive sample \(z_1,\ldots,z_n\) and level threshold \(T\), use Laplace smoothing: \(p=(1+\#\{z_i>T\})/(n+2)\). Median and 10th/90th quantiles summarize model distribution; these **are not validated 80% coverage guarantees**. Native baseline applies unconditional exact-horizon historical changes to the same current reference, also with Laplace smoothing. All forecast inputs must be fresh enough under the world source validator and meet model-specific sample minima. No source or insufficient support means abstain. The model registry is in `rehoboam/specialists.py`.

### Reviewed Polymarket contracts

The Canada CPI source is [Statistics Canada table 18-10-0004-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000401), vector 41690973 (Canada all-items, non-seasonally adjusted), via [WDS](https://www.statcan.gc.ca/en/developers/wds). The experiment is restricted to the two version-pinned exact contracts: [annual ≤2.2%](https://gamma-api.polymarket.com/markets/7911547), [monthly ≥−0.4%](https://gamma-api.polymarket.com/markets/7911546). It requires the latest reference period to be November 2026 and at least ten prior December ratios. Apply those ratios to November 2026 CPI; calculate percentage changes relative to December 2025 or November 2026 respectively, round to one decimal (half-up), then evaluate the contract predicate with Laplace smoothing. Join the observed Polymarket YES price only after computing probability. The quote must be within 15 minutes and the contract more than five minutes from close. Terms hash must match code and original market ledger. Settlement follows the exact existing terminal market resolution, not a guessed outcome. These two linked contracts are not independent samples and may share the same macroeconomic shock. Delayed-release fallback is unmodeled. The model abstains for all other contracts; do not equate WTI spot and a crude futures contract.

## Performance: four separate experiments

| Lane | Comparator |
|---|---|
| First-issued paired reference class | Same exact contemporaneous Polymarket contract price |
| Native reference class | Constant 50% |
| Native specialists | Frozen, same-horizon historical-change baseline |
| Rule-reviewed market specialists | Same exact contemporaneous Polymarket YES price |

Score each first lock once. A valid resolution must be binary and observed after issue. Brier loss is mean `(p-y)^2`; log loss uses probability clipped to [0.000001, 0.999999]. Brier skill = 1 − model Brier / comparator Brier, undefined if no scores or comparator Brier is zero. Calibration bins are 0–20%, 20–40%, 40–60%, 60–80%, and 80–100%; empty bins return null, not zero. Cumulative Brier records chronological observation-of-resolution order, displaying last 150 points. Observed model interval coverage on native continuous outcomes is reported with its sample size. First release has **no prospective score yet**; unlocked/ineligible targets are not scored. Each lane preserves separate sample counts; correlated predictions cannot be pooled as independent results. Model superiority requires meaningful counts and out-of-sample validation.

Original reference-class models update weights only upon settlement, while these new specialist versions are fixed and measured separately. Candidate retraining should become a new version with its own prospective ledger; never rewrite original forecasts. Historical analog inputs and rolling residuals come from the current source vintage (which may include revisions). They are not historical real-time backtests, and sample counts are not performance scores.

## Provenance and publication contract

- `research/ledger.json`: frozen specialist locks and first outcomes, with source hashes and version.
- `research/latest.json`: latest acquisition, active specialists, frozen edition, archive index, separately scored lanes.
- `research/snapshots/<run-id>-<attempt>.json`: immutable acquisition report.
- `research/daily/YYYY-MM-DD.json` and `.md`: frozen daily briefing with observations, measured market quote movement, first-issued model divergences, model forecasts and as-of performance.
- `research/daily/index.json` and `feed.atom`: archive and subscription.
- `research/README.md`: readable latest daily edition.

All timestamps are UTC. A reference date is not a retrieval timestamp. Market changes use the actual interval between comparable observations, not an unsupported 24-hour return. Source metadata and source-specific metrics are displayed as observed or estimated. GDELT can be rate limited; NASA FIRMS and SEC EDGAR require configured approved secrets; Metaculus requires authorization and permission. This release does not fake data from any unavailable feed. Scheduled GitHub Actions are research-frequency, not HFT latency. No trading, payments or advice; the intended use is transparent forecasting research.

## Reproduce and verify

```sh
pip install -r requirements-signals.txt
python -m unittest core_tests.test_prediction_markets core_tests.test_independent_forecasts core_tests.test_research_release
# After generating matched market and intelligence snapshots:
python -m rehoboam.research_release publication
# Browser test using the actual published snapshot:
npm install --no-save --ignore-scripts playwright@1.56.1
CHROMIUM_PATH="$(command -v google-chrome)" node scripts/check_research_ui.cjs actual-observations/research/latest.json
```

Next milestones: point-in-time vintages, proper walk-forward backtests, more exact rule-reviewed contracts, stability and coverage checks, report subscriptions, and matched outcome uncertainty analysis. No promotional performance claim before prospective results exist.
