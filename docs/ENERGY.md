# Oil research · experiment protocol

[Dashboard](https://kulraj69.github.io/vivarium/#oil) · [Full comparison ledger](https://github.com/Kulraj69/vivarium/blob/forecast-data/energy-ledger.json) · [Normalized inputs](https://github.com/Kulraj69/vivarium/blob/forecast-data/energy-inputs.json) · [Source definitions](../rehoboam/energy_sources.py) · [Experiment code](../rehoboam/energy.py)

## The decision being tested

Should information on US crude inventories or oil flows change a published Brent event probability? We hold the primary model fixed and test two separate alternatives. The event is an absolute move of at least 10% in the weekly average price from the origin to the Friday three weeks later. It has no direction. This experiment cannot forecast a tick, a trade or a fill.

For the 18 December 2026 origin, the weekly Brent average was $87.20. The comparison covers 2–8 January 2027. The event occurs at a weekly average of $78.48 or lower or $95.92 or higher. The original probability was 21.93%. Storage gave 27.99% and oil flows gave 26.48%. They are separate hypotheses for the same event. The original was issued earlier than the comparisons. Check each issue timestamp before using a row.

## Public inputs

| Input | Units | Transformation | Model |
|---|---|---|---|
| [Brent RBRTE](https://www.eia.gov/dnav/pet/hist_xls/RBRTEw.xls) | USD/barrel | Standardized level and three-week change | All |
| [Cushing](https://www.eia.gov/dnav/pet/hist_xls/W_EPC0_SAX_YCUOK_MBBLw.xls) | thousand barrels | Weekly stock change | Storage |
| [Commercial stocks](https://www.eia.gov/dnav/pet/hist_xls/WCESTUS1w.xls) | thousand barrels | Weekly stock change | Storage |
| [WTI](https://www.eia.gov/dnav/pet/hist_xls/RWTCw.xls) | USD/barrel | Change in Brent less WTI | Flows |
| [Production](https://www.eia.gov/dnav/pet/hist_xls/WCRFPUS2w.xls), [imports](https://www.eia.gov/dnav/pet/hist_xls/WCRIMUS2w.xls), [exports](https://www.eia.gov/dnav/pet/hist_xls/WCREXUS2w.xls), [refinery inputs](https://www.eia.gov/dnav/pet/hist_xls/WCRRIUS2w.xls) | thousand barrels/day | Change in production + imports − exports − refinery inputs | Flows |
| [Refinery utilization](https://www.eia.gov/dnav/pet/hist_xls/WPULEUS3w.xls) | percent | Weekly percentage-point change | Flows |
| [Broad dollar](https://fred.stlouisfed.org/series/DTWEXBGS), [10-year yield](https://fred.stlouisfed.org/series/DGS10) | index, percent | Latest two published daily observations | Context only |

The flow balance omits statistical adjustments and strategic reserve transfers. Cushing is part of national inventories. The storage features can overlap. The US data cover only part of a global market. Satellite brightness does not establish inventory volume. The public forecasts use no private imagery.

## How it runs

```mermaid
flowchart TD
  E[EIA weekly files] --> Q{Schema and date checks}
  F[FRED daily files] --> Q
  Q -->|fail| X[Mark input unavailable]
  Q -->|daily| D[Macro context]
  Q -->|weekly| J[Align on Friday]
  B[Locked Brent issue] --> J
  J --> S[Storage analogs]
  J --> O[Flow analogs]
  S --> G{Reproduce original probability}
  O --> G
  G -->|no| W[Hold experiment]
  G -->|yes and before start| L[Freeze paired issues]
  B --> R[Original outcome resolver]
  L --> P[Matched Brier evaluation]
  R --> P
  P --> U[Public dashboard]
  D --> U
```

The existing stress job checks four times daily. It commits the primary results first. Four concurrent download slots then check ten more series. Weekly inputs need 280 consecutive Friday dates. Daily series may have holidays. All sources reject future dates, conflicting duplicates, invalid values, dates that regress and observations over 14 days old. A missing storage input holds the storage branch while the flow branch can still issue. A failing macro feed does not affect either probability. A failed source retains the prior observation date for diagnostics. It contributes no stale value to a new model.

## Estimator and cutoffs

1. Align at least 240 consecutive common observations. Later dates from another data source cannot enter the current origin. For each historical origin compute the 24-week Brent state and standardize each added change over its own trailing 24 changes. Use a divisor of one for a constant feature.
2. Use the most recent 104 origins whose outcomes have already arrived in the reconstructed index. Count events over all 104, the most recent 12 and the nearest 20 by Euclidean distance. Smooth each proportion with one additional success and one additional failure.
3. Keep the first two estimates and the three weights fixed. Replace only the nearest-neighbor estimate. The difference equals the analog weight times the change in the smoothed nearest-neighbor event rate.
4. Require the primary estimate to reproduce the published control, an unchanged Brent source hash, an aligned origin and a target period that has yet to start. A changed workbook can prevent a comparison even if the published value looks similar. Never backfill a skipped live prediction.
5. Resolve using the primary ledger’s first accepted outcome. A stored outcome stays fixed across revisions. For a pair with event indicator y, Brier loss is (p − y)². Gain equals mean control loss minus mean experimental loss. Positive gain favors the experiment. The two experiments can have different live sample sizes.

## Historical versus prospective evidence

The replay walks forward over 104 target weeks, recomputing the control weights from previously resolved control predictions, initialized equally. The replay uses today’s revised history. Original release times and old vintages cannot be reconstructed from it. A replay can change when the upstream series changes. Never mix these rows with prospective scores. The live dashboard labels pending outcomes and has a separate year selector for replay.

The launch snapshot spans 104 targets including 52 in 2025. The first replay had control loss 0.176798, storage 0.176627 and flows 0.175362. The differences are small, the weekly horizons overlap and serial correlation matters. No statistically established edge follows. Keep the experiments separate until there are enough independent prospective outcomes to evaluate them.

## Reproduce or investigate a failure

```sh
python -m pip install -r requirements-signals.txt
python -m unittest core_tests.test_energy core_tests.test_stress
mkdir -p runs/oil
python -m rehoboam.stress runs/oil
python -m rehoboam.energy runs/oil
```

An empty folder starts a new local prospective ledger. To reproduce an earlier run, check out the appropriate forecast-data commit and use that commit’s normalized arrays. The latest public download may represent a different vintage. In the ledger inspect each model’s status, each source’s date and digest and the target’s evidence hash. The latest 24 paired records are in energy.json. The full energy-ledger.json retains all prospective records and the current rolling replay. Compare historical records using the same commit on both sides.

If a source is unavailable, inspect its code and dates first. If the primary probability fails to reproduce, compare price history and model weights before changing any formula. Never edit an issued row to repair a comparison.
