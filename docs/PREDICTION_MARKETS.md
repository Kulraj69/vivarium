# Rehoboam · the prediction market observatory

[Public dashboard](https://kulraj69.github.io/vivarium/markets.html) · [Public observation and settlement ledger](https://github.com/Kulraj69/vivarium/tree/prediction-data/markets) · [Automated runs](https://github.com/Kulraj69/vivarium/actions/workflows/prediction-markets.yml)

Rehoboam's forecast Atlas is the primary forecasting computer. This separate, read-only external intelligence tier observes public market prices and community predictions. It does not trade, give betting recommendations, connect wallets, or treat a price as a calibrated real-world probability. Its first phase focuses on binary global economy, energy, trade and technology questions rather than sports or entertainment.

## Architecture

```mermaid
flowchart TD
  P[Polymarket Gamma public API] --> N[Validate binary semantics and quote]
  K[Kalshi public markets and series] --> N
  M[Manifold public community predictions] --> N
  N --> D[Confirm selected source record and hash resolution terms]
  D --> S[Immutable timestamped snapshot]
  S --> H[Same-question probability history and change flags]
  S --> L[Lock first eligible quote]
  L --> R[Explicit source settlement after close]
  R --> B[Brier score and baseline per provider]
  H --> UI[Public Market Observatory]
  B --> UI
  S --> C[Human-reviewed equivalence registry]
  C --> UI
```

| Provider | Public read-only API | Observed probability | Volume/liquidity semantics |
|---|---|---|---|
| Polymarket | [Gamma market discovery](https://docs.polymarket.com/market-data/discover-markets), [market details](https://docs.polymarket.com/market-data/market-details) | YES outcome price, using the outcome label rather than array position | Provider-reported USD |
| Kalshi | [Markets](https://docs.kalshi.com/api-reference/market/get-markets), [Series](https://docs.kalshi.com/api-reference/market/get-series-list) | Midpoint of valid two-sided YES dollar quote | 24-hour contracts (not USD) |
| Manifold | [Community forecast API](https://docs.manifold.markets/api) | Source probability | Provider units (not USD comparable) |

Requests are bounded, throttled per provider and retried once for selected temporary errors. Topic search and series discovery are deterministic, not exhaustive. Up to 24 per source are chosen with domain diversity and ranked using within-provider volume/liquidity, then confirmed by exact source identifier. No authentication or account actions. We record source status, query failures, eligibility and confirmed counts. Empty and partial responses are not replaced by stale prices or mock data. Source title is displayed as untrusted text; raw resolution rules are hashed, not redistributed. Provider restrictions and data terms apply.

Each normalized row includes source and ID, title/domain, UTC fetch and close times, probability basis, quote spread (where valid), activity units, public data endpoint and SHA-256 of source, title, deadline and reported resolution text. For Polymarket, reject non-YES/NO contracts, incoherent outcome prices and non-open resolution states. For Kalshi reject absent, one-sided or crossed quotes; for Manifold reject resolved/non-binary/unlisted records. Exclude expired records and horizons over 730 days. Question titles are topic-filtered, not a claim of expert-curated coverage. Source clocks are retrieval times, not exchange ticks.

## Time-series ledger

- Every run publishes `markets/snapshots/RUN-ATTEMPT.json` once. The current view is `latest.json`; an unavailable source is not silently carried forward.
- Histories show up to 36 comparable snapshots. Changes are calculated only for identical provider ID, resolution fingerprint and probability basis, using the last earlier observation within 36 hours; the elapsed time is displayed. Absolute change ≥10 percentage points is an alert. No 24-hour label is fabricated. No first-snapshot alert.
- Market odds and Manifold probabilities are separate from Rehoboam's independently issued stress forecasts. No market odds are added into a crisis model before a point-in-time evaluation.
- `forecast-ledger.json` locks the first valid pre-close quote with a terms fingerprint per source market (maximum 5,000 tracked IDs, no rewriting). A bounded resolver checks up to 18 due IDs per run, oldest checks first. Only explicit final binary outcomes with unchanged terms are scored; changed terms are excluded. Non-binary, disputed, non-explicit, void or unsupported resolutions remain unscored. Do not infer settlement from a price reaching 0/1. Source resolution corrections are not automatically rewritten.
- Brier score = mean squared error of first locked probability versus source outcome, per provider. Baseline is 0.25 (constant 0.5). No performance claims at small sample size; correlated threshold contracts are not independent. Selection and varying lead times matter.

## Cross-source comparison contract

`rehoboam/prediction_pairs.json` starts empty. A reviewed pair may be added only after inspecting both official rules and verifying identical YES proposition, threshold, observation window, data source, exceptions, and settlement criteria. Example shape (illustrative placeholders, **not a live match**):

```json
[
  {
    "ids": ["Polymarket:SOURCE_ID", "Kalshi:SOURCE_TICKER"],
    "terms_hashes": ["EXACT_SHA256_FROM_CURRENT_SNAPSHOT", "EXACT_SHA256_FROM_CURRENT_SNAPSHOT"],
    "title": "Reviewed common proposition",
    "review_note": "Reviewer, date, checked resolution criteria and source"
  }
]
```

The runtime additionally requires different providers, equal close timestamps, unchanged fingerprints and observations within 15 minutes. Without a reviewed pair, the UI displays no gap. No arbitrary average across unrelated markets or different liquidity units. This is a measurement, not an arbitrage or execution signal.

## Run

```sh
python -m unittest core_tests.test_prediction_markets
python -m rehoboam.market_ledger runs/predictions --identity 1-1 --run local
```

The GitHub workflow observes four times daily (00:43, 06:43, 12:43, 18:43 UTC, subject to runner scheduling) and on relevant code pushes/manual dispatch. It publishes to the independent `prediction-data` branch; raw normalized data, not private accounts or raw full provider responses. The public static page fetches the latest committed ledger. It marks snapshots over 12 hours old as stale and shows unavailable status on failure.

## Next research

Add metrical community forecasts and additional lawful public sources with identical read-only adapters; create an evidence-backed reviewed cross-source registry, store provider-specific calibration by lead time, use market expectations as an independent comparator only for Rehoboam forecasts that match precisely, and evaluate any market-conditioned model prospectively before modifying the main stress engine.
