# Weekly diesel budget

[Open the fleet calculator](https://kulraj69.github.io/vivarium/#fuel) · [Download observations, issues and results](https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/freight.json) · [Check ingestion runs](https://github.com/Kulraj69/vivarium/actions/workflows/freight.yml)

**Who can use this?** A US freight dispatcher, fleet owner or operations analyst preparing next week's fuel allowance. Select the region where the fleet refuels. Enter expected US gallons and a dollar budget. If even the point estimate is over budget, investigate the gap. If only the upper range is over budget, check supplier quotes before committing. Input amounts stay in the browser. The CSV records the assumptions, target date, source and price vintage.

## From source to decision

```mermaid
flowchart TD
 A["EIA retail diesel workbooks"] --> B["Validate series ID, prices and Monday dates"]
 B -->|Accepted| C["Dated observations by region"]
 B -->|Invalid| D["Flag source error and withhold plan"]
 C --> E["Select rule using 52 known outcomes"]
 C --> F["Replay 104 past weeks"]
 C --> G["Resolve outstanding forecasts"]
 E --> H["Lock next Monday before its date"]
 H --> I["Versioned forecast ledger"]
 G --> I
 F --> J["Historical error and coverage"]
 I --> K["Live scorecard"]
 I --> L["Browser budget calculator"]
 J --> L
 L --> M["Budget check and plan CSV"]
```

The [EIA survey](https://www.eia.gov/petroleum/gasdiesel/diesel_proc-methods.php) reports retail on-highway diesel. It is a proxy for a fleet's fuel expense. Local contract prices, discounts and route mix can change the actual bill. The target is a Monday price, applied to one week of volume. It is a different series from the Atlas's weekly Brent crude shock. The [national series](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EMD_EPD2D_PTE_NUS_DPG&f=W) and five district workbooks require no API credentials. Only observations since the June 13, 2022 survey change are used.

- [Ingestion and scoring](../rehoboam/freight.py) share the [bounded workbook reader](../rehoboam/sources.py). Reject duplicate, missing, future, non-Monday, nonpositive, nonfinite or rolled-back observations. Record workbook SHA-256 and check time. A failed region retains its prior record with an error status. A missing target is never a zero.
- [Scheduled workflow](../.github/workflows/freight.yml) requests updates at 01:37 and 13:37 UTC. GitHub may delay runs. The published branch records each run. One issue per region and target is allowed, strictly before 00:00 UTC of the target Monday. Do not backfill missed windows. The first matching observation settles a forecast. Later revisions cannot change it.
- [Calculator](../vivarium_core/freight.js) accepts a live plan only while its issue is current, the last successful check is within 36 hours, and the provider status is good. It withholds estimates after a deadline or failed load. A delayed Monday release can leave a gap. Historical results remain clearly separated from published estimates. Local amounts never appear in saved view URLs.
- The API contract is `diesel-v1`. The top-level keys include `checked`, `failed` and `regions`. In each region, `observations` are dated USD per gallon. The `issued` list contains real dated forecasts. An absent `actual` means unresolved. The `forward` summary uses settled rows only. The separate `replay` and `historical` keys use the latest vintage.

## Forecast and error

At each origin compare repeating the last price with adding half the latest weekly change. Use the rule with the smaller sum of absolute errors over the previous 52 observed targets. Ties repeat the price. The planning band is the estimate plus or minus the 42nd smallest of the previous 52 absolute errors from this selection procedure. Pricing is continuous in the calculation and rounded for display.

Mean absolute error averages the distance between forecast and outcome in dollars per gallon. Actual coverage is the share of observed prices within the band. Neither the range nor a historical gain is guaranteed to carry forward.

## First published evaluation · 2 January 2027

[Frozen data for this evaluation](https://github.com/Kulraj69/vivarium/blob/53bf4f27ef44e56c673cab6ad7874069e6a14f17/freight.json) · [Ingestion run](https://github.com/Kulraj69/vivarium/actions/runs/53248858072)

Six series, each with 238 weekly observations through 28 December 2026. Replaying the latest 104 known targets tests the algorithm in chronological order on the currently available history. The release did not reconstruct every historical vintage or supplier invoice. The always-half rule was added as a diagnostic comparator after the first run.

|Region|Rehoboam MAE|Last price MAE|Always half MAE|Band coverage|
|---|---:|---:|---:|---:|
|United States|8.67¢|10.13¢|8.54¢|70.2%|
|East Coast|7.29¢|8.54¢|7.29¢|71.2%|
|Midwest|10.11¢|11.79¢|10.10¢|71.2%|
|Gulf Coast|9.25¢|10.42¢|9.12¢|71.2%|
|Rocky Mountain|7.98¢|10.12¢|7.80¢|64.4%|
|West Coast|8.27¢|10.62¢|8.13¢|68.3%|

The adaptive rule beat the unchanged-price benchmark in all six series. The always-half comparison matched or beat the adaptive rule across all six. These series overlap geographically. They are not six independent experiments. Retain both comparisons and collect prospective evidence before promoting the model. The first six published forecasts target January 4. None had settled when issued.

### Worked example

The first US forecast used $4.708 per gallon and estimated $4.669. For 10,000 gallons that is $46,690 versus $47,080 at the prior price. The planning range is $44,815 to $48,565. A $48,000 allowance covers the point estimate but is $565 below the upper end. This difference is a scenario, not realized savings.

### Reproduction

Run from the repository root in a separate scratch directory for data. Do not overwrite an existing ledger.

```bash
python -m pip install -r requirements-signals.txt
python -m unittest core_tests.test_freight
mkdir -p /tmp/rehoboam-diesel
python -m rehoboam.freight /tmp/rehoboam-diesel
```

The [tests](../core_tests/test_freight.py) check origin truncation, failed source validation, duplicate polls, settlement and late revisions. [Browser checks](../scripts/check_freight.cjs) exercise the published data on mobile and desktop, including failed requests and CSV arithmetic. The [live report](https://kulraj69.github.io/vivarium/#fuel) updates as new data arrives.
