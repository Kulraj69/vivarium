# Stress forecasts

[Monitor](https://kulraj69.github.io/vivarium/) · [Forecast records](https://github.com/Kulraj69/vivarium/blob/forecast-data/stress-ledger.json) · [Compact JSON](https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/stress.json) · [Scheduled job](https://github.com/Kulraj69/vivarium/actions/workflows/stress.yml)

Rehoboam asks four questions that can be checked against future observations. The probabilities apply to the published indicators only. A reading above a threshold is evidence of a specific type of stress. On its own it cannot establish a recession, military escalation, energy emergency or supply network collapse.

## Targets and clocks

The target date is the last day of a complete reporting period. Each lead is measured from the latest available observation. Publication lags mean that the time from issuance to the target can vary.

| Domain | Observation | Event at target | Lead |
| --- | --- | --- | --- |
| Economy | US Department of Labor [seasonally adjusted initial claims via FRED](https://fred.stlouisfed.org/series/ICSA) | Weekly count ≥ 115% of the four-week mean at issue | 3 weeks, ending Saturday |
| Geopolitics | [Caldara and Iacoviello GPR](https://www.matteoiacoviello.com/gpr.htm), mean of seven daily GPRD readings | Weekly mean ≥ the 90th percentile of the previous 104 complete weeks at issue | 2 weeks, ending Sunday |
| Energy | US EIA [weekly Europe Brent spot price FOB](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=RBRTE&f=W), USD per barrel | Weekly average at least 10% above or below the origin price | 3 weeks, ending Friday |
| Supply chains | Federal Reserve Bank of New York [Global Supply Chain Pressure Index](https://www.newyorkfed.org/research/policy/gscpi) | Monthly index ≥ 1 standard deviation above its historical average | 2 months, calendar month end |

The thresholds are engineering choices, independent of official alert definitions. GPR reflects reporting intensity. News coverage, source revisions, changing conventions and delays can affect results. US labor conditions are a regional measure. Brent covers a single oil benchmark. Monthly supply data can miss brief disruptions. Probabilities across domains have different event definitions and horizons. Do not sum them.

The GPR data used in the first release were downloaded on December 22, 2026. See Dario Caldara and Matteo Iacoviello, “Measuring Geopolitical Risk,” American Economic Review, 2022. Later retrieval dates appear as UTC Unix seconds in the ledger. Source timestamps, raw file digests and aggregated inputs allow an audit of forecast decisions. Each Git commit preserves a state of the ledger. The raw workbooks themselves are not mirrored.

## Lifecycle

1. [Download](../rehoboam/sources.py) a FRED CSV and three workbooks. Check expected series names, numeric values, period boundaries, duplicate dates, stale reports and continuity. Require the last 280 consecutive periods, with all seven days available for every GPR week. Reject claims or Brent more than 14 days old, weekly GPR more than 7 days old and monthly pressure more than 45 days old.
2. Resolve only previously issued targets that have a matching observation. The first valid reading we ingest fixes the outcome. Missing periods stay unscored. Source revisions may change the input to a later prediction. The released threshold, estimate and result never change.
3. Only issue a new forecast if the target period is still entirely in the future and there is no existing record for that source and target. Retries and revisions cannot create duplicates. A missed period remains a gap.
4. Publish the full stress-ledger.json and its smaller stress.json in one commit on forecast-data. Keep the last valid values and flag any failed source separately. The job reports degraded operation after publishing successful feeds. The UI labels saved copies, report delays longer than 12 hours and stale sources.
5. GitHub Actions requests a check at 02:19, 08:19, 14:19 and 20:19 UTC. Runner queues can delay checks. New source periods drive issuance. The dashboard reads the report every five minutes while visible. The hourly NOAA and USGS service shares a serialized writer group with this job.

## Model and error accounting

For each origin, [the model](../rehoboam/stress.py) reconstructs historical events using the thresholds at their historical origins, with the same reporting horizon. Only events whose target observations are already available can enter the training set. Estimates use (hits + 1) / (cases + 2).

- **Historical frequency** uses 104 eligible examples. This is also the reference baseline.
- **Recent frequency** uses the most recent 12 of those examples.
- **Similar conditions** uses the 20 nearest earlier origins by Euclidean distance. Features are the current deviation from the 24-period mean and the three-period change, both divided by the trailing 24-period population standard deviation. A constant series uses a divisor of one.

The initial weights are equal. For each model, sum squared probability errors over at most the last 60 resolved live forecasts for that domain. Weight is proportional to the exponential of minus this sum. Older mistakes eventually leave the window. Model weights change without altering any past predictions. This adaptive procedure can perform worse than its baseline.

Flag a **divergence** when the absolute difference between the binary outcome and the published probability is at least 0.75. Flag a **model review** after 12 resolved forecasts if the last 12 have a mean Brier loss more than 0.05 above the historical frequency baseline. These checks diagnose errors, they do not automatically declare crises or execute interventions.

### Retrospective check

The replay walks forward through the most recent 52 weekly or 24 monthly outcomes in the current vintage. At each origin it withholds all later observations, including unresolved labels from earlier projections. It initializes independent weights. The results never enter live learning. This is a revised-data diagnostic. It cannot reproduce all historical publication delays or revisions.

The first claims replay contained **zero** threshold crossings. Historical frequency outperformed the blend there. The absence of positives leaves our ability to anticipate an actual labor shock untested. Always compare the live loss and baseline on the same resolved windows.

## Run independently

Use Python 3.12 from the repository root. The public dashboard reads the public data branch. Running locally creates a separate history.

```sh
python -m pip install -r requirements-signals.txt
python -m unittest discover -s core_tests -p test_stress.py
mkdir -p runs/stress
python -m rehoboam.stress runs/stress
```

The dashboard’s dotted rotating globe uses public-domain [Natural Earth land geometry](https://www.naturalearthdata.com/about/terms-of-use/). Each quadrant is one probability scale. Outer ticks trace the last 40 observations in that series, normalized within that series. Neither marks event locations. Rebuild the mask from [ne_110m_land.geojson](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_land.geojson) with `python scripts/land_mask.py ne_110m_land.geojson > vivarium_core/land.b64`.
