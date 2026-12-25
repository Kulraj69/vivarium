# Live forecasting protocol

[Earth signals](https://kulraj69.github.io/vivarium/#live) · [Engine](../rehoboam/live.py) · [Hourly job](../.github/workflows/forecast.yml) · [Forecast records](https://github.com/Kulraj69/vivarium/blob/forecast-data/ledger.json) · [Job history](https://github.com/Kulraj69/vivarium/actions/workflows/forecast.yml)

## What is observable

| Feed | Value in each half-open six-hour UTC block | Positive outcome |
| --- | --- | --- |
| [NOAA SWPC estimated planetary Kp](https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json) | Maximum of the two completed three-hour readings | Peak ≥ 3 |
| [USGS weekly catalog](https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson) | Distinct IDs with event type earthquake and magnitude ≥ 4.5, grouped by origin time | Count ≥ 4 worldwide |

These are experimental aggregate thresholds. Kp 3 is a modeling choice. A global catalog frequency cannot identify a specific earthquake, location or hazard. This project has no warning or emergency response function. See the [NOAA product description](https://www.swpc.noaa.gov/products/planetary-k-index) and [USGS feed format](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php).

## Clock and data contract

A GitHub Actions schedule requests a check at minutes 07 and 37 of every hour. GitHub runs scheduled jobs on a best-effort basis: between 22 and 24 December 2026 it started the job only 9 times in 59 hours, with gaps of up to eight hours. The backup forecasts below exist for that reason. Each cycle retrieves both public feeds, normalizes the latest 24 closed blocks and commits one transaction to the forecast-data branch. The dashboard reads live.json, a compact view of ledger.json. If a refresh fails, the interface marks its last readable report as saved. If a report is more than three hours old it shows a delay. A separately downloaded HTML copy starts with the first dated snapshot.

- UTC windows start at 00, 06, 12 and 18. The primary forecast for the next window can be issued from two hours after the current window opens until 15 minutes before it ends. One published record per feed per window. Missed windows are never backfilled.
- Each run also issues backup forecasts for the two windows after that, from the same observations, and stores them separately under `early`. If a window reaches 15 minutes before its start without a primary forecast, the most recent backup becomes its published record, keeping its original issue time and its `gap`. Backups that are not needed stay archived and are never scored. Primary records are unchanged by this, so the primary history stays comparable with earlier results. `backups` in live.json counts scored records that came from a backup.
- For example, a run at 08:37 uses completed blocks through 06:00, excludes the in-progress block and targets 12:00–18:00. The earliest resolution is 20:00. A retry at 09:37 cannot alter the 08:37 probabilities.
- NOAA needs two distinct completed samples per included block. USGS needs a fresh weekly bulletin with matching feature count and unique event identities after deduplication. An unavailable or rejected feed cannot settle outcomes or issue a new prediction. The other feed continues. A missing outcome ages out without a label when the corresponding block falls outside the retained series.
- The first eligible valid reading fixes the label. Later catalog changes can affect future model inputs. A revised observation never rewrites a previously resolved label. Late additions and incomplete reporting can therefore affect the interpretation of results.
- Records include the original input values, issue and resolution times, UTC cutoff, model probabilities, mixture weights and normalized JSON input digests. Prior versions of the aggregate observations remain in Git history. The raw source bodies are not archived. All machine timestamps are Unix seconds.

## Learning rule

For a primary target starting at block t, the latest usable block is t−2. A backup issued g blocks ahead uses t−g, and records g as `gap`. Convert the last 20 complete blocks to binary outcomes using the feed threshold. Every expert uses the smoothed probability (hits + 1) / (cases + 2).

1. **Five-day frequency** uses all 20 observations and serves as the baseline.
2. **Recent frequency** uses the most recent four observations.
3. **Conditional frequency** considers each historical pair `gap` blocks apart (two for primary forecasts) whose earlier value matches the latest available binary value. Estimate the frequency of a positive later value in these pairs.

All experts start equally weighted. For each expert, sum squared probability errors over the last 60 resolved forecasts for this feed. Its new weight is proportional to exp(−sum of errors). Normalize the three weights to sum to one. The published probability is the weighted mean. Errors can move the weights in either direction. This is online ensemble learning with fixed component definitions. There is no model training from generated outcomes.

A resolved forecast records observed value, binary result, residual y − p, Brier loss (y − p)² and baseline loss. Mark a surprise for |y − p| ≥ 0.75. Flag review when the mean of model loss minus baseline loss over the most recent 12 resolved predictions exceeds 0.05. Both are heuristics. A surprise does not imply a failing sensor or a causal explanation.

## Reproduction and operations

```sh
python -m unittest discover -s core_tests -p test_live.py
python -m rehoboam.live runs/observations --init
python -m rehoboam.live runs/observations
```

The first command tests window boundaries, stale inputs, duplicate records, fixed predictions, delayed labels, reweighting and drift. The next two commands need outbound access to NOAA and USGS. The first creates a ledger if absent. Future invocations require the ledger to exist, so losing state cannot silently restart learning. The local dashboard reads the public branch by default. Local runs write JSON only.

The scheduled job checks out the code and data separately and serializes writers. It uses the repository token with contents write access and pushes only to forecast-data. A rejected push leaves remote state intact. Re-run the workflow from Actions after checking the latest data commit. A failed source keeps its previous values with a status message. If both feeds fail, the job records the outage and fails visibly. Check the latest success timestamp and workflow schedule if reports stop changing.

A new target definition or model version requires a separate evaluation history. Prospective performance is unknown until outcomes accumulate. Compare matched periods and look for consistent differences across many windows before claiming an advantage.
