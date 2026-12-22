# Rehoboam engineering roadmap

The [computer architecture](ARCHITECTURE.md) sets the target. The [runtime reference](FORECAST_LAB.md) covers the current Python system. Keep the reference simulations as reproducible regression tests.

| Order | Deliverable | Evidence required to advance |
| --- | --- | --- |
| Built | Synthetic monitor, paired interventions and audit | Reproduce the saved alert, the identical-prefix false alarm and the export constraint tests. |
| Built | Offline feedback experiment | Forecast before observing each outcome. Publish the raw error, corrected error and simple baseline together. |
| Running | NOAA Kp and USGS catalog adapter, forecast ledger, scheduled worker and error-based weighting | [Inspect the ledger](https://github.com/Kulraj69/vivarium/tree/forecast-data) and track prospective skill against the baseline. |
| Running | Weekly and monthly stress forecasts in four domains | [Track prospective outcomes](CRISIS.md) against the baseline. Evaluate the first true positive as well as false alarms. |
| 1 | Full observation archive | Use one aggregate public series. Re-ingest a batch twice and prove counts stay fixed. Replay a correction and show the earlier snapshot is unchanged. |
| 2 | Recovery drills | Simulate restart during each write. Exactly one issued prediction must survive per target, cutoff, horizon and model revision. Label missing data separately. |
| 3 | Historical evaluation | Freeze a chronological test range and baseline before tuning. Publish all eligible cutoffs, misses, false alarms and coverage, including failures. |
| 4 | Validate divergence thresholds | Inject stale data, a unit change and a genuine sustained forecast error. Only the last should trigger model review. |
| 5 | Shadow deployment | Run alongside the baseline without external actions. Test rollback and compare held-out performance with uncertainty before promotion. |
| 6 | Scenario research | Vary recovery dates, budget and delivery lags. Report district harms and export trade-offs. Keep counterfactual outputs separate from observed outcomes. |

Defer distributed workers and accelerators until profiling identifies a bottleneck. Record peak memory, disk growth, throughput and end-to-end delay on a named machine.
