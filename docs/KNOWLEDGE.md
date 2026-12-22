# Rehoboam field guide

## 01 / Trace a forecast

Open Scenario lab to inspect the saved run. At epoch 16, no one has gone without food or water, but food stocks have fallen 6.71% in three steps. Inspect the no-aid path and the intervention paths. Look for changes in unmet needs, public cost and export revenue.

An epoch is one model step. No conversion to calendar time is implied. A shortfall means one person missed food, water or both in one epoch. Five people missing both essentials in one epoch counts as five shortfalls.

## 02 / What triggers an investigation?

Rehoboam tracks total food and water and measures how much the system replenishes at each step. Four readings establish three consecutive changes. If either stock declines on all three steps and drops at least 6% overall, the monitor investigates. A current unmet need can also trigger an investigation after warm-up.

For each possible replenishment loss from 0% to 100%, the monitor reconstructs three steps of expected supply, capped by available storage. It picks the smallest loss that minimizes absolute error across goods and steps. A full store can hide a decline in replenishment. This is an estimate under known supply rules.

## 03 / Crisis and warning time

A crisis starts on the first of two consecutive epochs in which at least 10% of the starting population lacks food or water. One bad epoch does not qualify. Starting population equals the final count plus deaths minus births.

The monitor projects a no-aid future in each search draw. At least half must cross that threshold to issue an alert. Expected onset is the median among the draws that crossed it. After an inconclusive scan, Rehoboam waits eight epochs and tries again if a signal persists. It stops at the first alert, three investigations or the episode end.

The audit finishes the original no-aid episode after the decision is frozen. A positive lead means the warning preceded crisis onset. A negative value indicates a late detection. A missing onset can mean a false alarm or a forecast extending past the recorded period.

## 04 / How the futures are paired

Every response starts from a copy of the same observed state. The forecast assumes that measured replenishment loss persists for the horizon, with an integer perturbation from minus five to plus five percentage points per draw, clipped to 0–100%. It also varies the order of labor and social decisions.

Within each draw the four options share the same perturbation and ordering seed. The monitor replaces the scenario's original shock schedule before forecasting. It cannot learn the actual recovery date. It can still be wrong if conditions recover much faster or deteriorate more sharply than assumed.

## 05 / Four response rules

No aid leaves the ordinary market and existing community assistance in place. It supplies the baseline for every paired comparison.

Cash aid tops up the lowest balances toward 16 credits before shopping. The transfer cannot exceed the per-person allowance or remaining public funds. Additional money may fail if there are no goods to buy.

Deliveries buy available surplus after normal purchasing and gathering. The cheapest eligible supplier must hold more than three units. Each shipment costs its price plus one credit. Water takes priority. Travel is instantaneous in this model.

Retain essentials pauses external food and water exports for the forecast period. Domestic trade continues. This uses no public funds but sacrifices export revenue. The reported revenue difference includes indirect changes to other exports too.

## 06 / What counts as best?

For each draw, subtract the response's shortfalls from the matched no-aid count. Positive values mean fewer shortfalls. Rank eligible responses by the median of those paired differences. Break ties by lower median public spending, then fixed order starting with no aid.

A response fails eligibility if it increases total health-related deaths across the draws or increases the mean shortage rate. The rate divides shortfalls by all person-epochs exposed. Aggregate checks can still conceal harm in individual runs or districts.

The objective values fewer shortfalls above export revenue. A policy can lead while being costly. Consider how the ranking could change if lost income, unequal outcomes or the worst single epoch mattered more.

## 07 / Read the confidence level

Selection and validation use separate random streams. A validation improvement requires fewer shortfalls, a lower shortage rate and no additional health-related deaths compared with no aid in the same draw. The displayed 95% Wilson interval estimates sampling uncertainty in the fraction of improvements under these assumptions.

High requires at least ten checks and a lower interval bound of at least 65%. Moderate requires at least six checks, 60% improved outcomes and a lower bound of at least 35%. Both require a positive median improvement and the same eligible policy in search and validation. Otherwise Rehoboam withholds intervention and shows low confidence. These are design thresholds.

The interval concerns improvement against no aid. It does not estimate the chance that a response beats every rival. Ten improvements out of ten still leave a lower bound around 72%. The interval cannot account for missing mechanisms, calibration errors or a different population.

## 08 / Walk through the reference case

The monitor flags the episode at step 16. All five initial draws cross the crisis threshold. Their median onset is 37. The audit records the first shortfall at 35 and crisis onset at 42. The warning leads the crisis by 26 steps and predicts onset five steps too early.

Retaining essentials prevents a median 99.5 shortfalls across ten validation draws, with a median 1,445 credits of export revenue lost. Deliveries prevent 32 at a median public spend of 838 credits. Both beat no aid in ten draws. Cash raises the median paired shortfall count by 11. A median can be fractional even though each run has integer counts.

## 09 / Run an experiment locally

From the repository root, use Python 3.12. Run python -m pip install -r requirements-core.txt and then python -m rehoboam. Open http://127.0.0.1:8790/#watch and use New run. The offline case supports exploration, while new simulations require the local engine.

Try severity 0% as a negative control, then compare 65%, 75% and 85% at the same seed. Change one input at a time. Repeat across seeds before drawing conclusions. A zero public budget disables cash and deliveries. Retention remains available because it changes exports.

## 10 / Reproduce and debug

Export JSON to keep the configuration, observations, search results, validation trials, event hashes and audit. Rerun the same scenario with the same code, seed, horizon and draw counts. Compare the checkpoint and individual event hashes before interpreting differences.

A 403 response usually means the host or origin differs from localhost or 127.0.0.1 on port 8790. A 422 means a field or limit failed validation. A 429 means the process is busy. The local server accepts one experiment at a time. Leave the tab open while a new run completes.

## 11 / Limits and open questions

This prototype watches a synthetic food and water system. It does not monitor live populations, send alerts to third parties or implement its recommendations. It cannot anticipate every sudden disruption. Supply, demand and trading behavior come from a simplified model.

Stress-test restoration timing, delivery delays, export contracts, local shortages and unequal harm. Measure false alarms and misses on untouched cases. A useful contribution includes a scenario where the method fails, an explanation and a test that reproduces it.

## 12 / One warning, two endings

The early-recovery control changes only the first unaffected epoch from 45 to 18. At the alert, the first 16 observations are identical. Every forecast and policy score is identical as well. On the long path the first shortage occurs at epoch 35. On the short path the system recovers before any shortage occurs.

This is a false alarm. The improvement interval measures performance when supply loss persists. It does not include uncertainty over the recovery date. A strong next experiment would draw several recovery dates per observed state and score the price of unnecessary intervention.

Two further controls replace the drought with ordinary conditions or a trade restriction. Neither produced an alert or a sustained shortage with seed 42. Four handpicked cases cannot establish accuracy across other seeds.

## 13 / Calibration and feedback

Each synthetic episode provides three no-aid projections and a later observation. Group episodes by the number of projections that predict crisis onset within 28 steps. If two projections flag a crisis, the raw estimate is two thirds. The corrected estimate averages six copies of the raw estimate with all previously observed outcomes in that group.

The baseline uses the overall crisis frequency with one initial positive and one initial negative example. Brier loss is the mean squared difference between the predicted probability and the binary outcome. Lower is better. All three estimates are evaluated before updating the frequency counts.

Only episodes that trigger an investigation are included. Seed order stands in for observation order. Results say little about missed crises outside this sample, real-world accuracy or the causal effects of interventions.

## 14 / System boundary

The observatory reads a public ledger maintained by a scheduled GitHub Actions job. It uses the NOAA estimated planetary Kp index and USGS earthquake catalog. The scenario lab and offline calibration use synthetic data. Interventions in that lab have no effect on real observations or actions.

## 15 / How the live computer learns

Each forecast targets one UTC block of six hours. For NOAA, a positive outcome means at least one of two three-hour Kp readings reached 3. For USGS, it means at least four distinct earthquakes of magnitude 4.5 or higher were recorded worldwide in the block.

The model blends three estimates from the last 20 completed blocks. It uses the full five days, the most recent day, and earlier cases where the outcome two blocks before matched the latest completed block. All frequencies include one positive and one negative example for smoothing. The block in progress is excluded.

The service waits two hours after a block ends before accepting an observation. It compares the issued probability with the binary result. If an estimate was 10% and the event happened, the residual is +0.90 and the squared error is 0.81. The next forecast gives lower weight to estimates with greater total error over the last 60 resolved predictions. Each feed learns independently.

## 16 / Reading divergence

An absolute residual of at least 0.75 marks a surprising outcome. A separate review flag appears when the last 12 forecasts have a mean squared probability error more than 0.05 worse than the five-day frequency baseline. These thresholds are research choices. Neither flag is a hazard warning.

Missing observations remain unscored. A window expires if it falls outside the available history without a resolution. Source revisions after the first valid resolution do not rewrite the model’s record. The public ledger preserves the original estimate.

## 17 / Data freshness

The scheduler checks every hour, subject to delays. The public dashboard checks the ledger every five minutes while visible. All times are UTC. A saved copy or a delay warning means the current data could not be confirmed. The offline HTML opens with the initial dated snapshot.

The global catalog count cannot identify where or when a particular earthquake will happen. These predictions are unvalidated research outputs. Refer to official monitoring services for alerts.

## 18 / Stress monitor

The four numbered arcs show the estimated probability of each indicator crossing its own threshold. Each arc has its own 0–100% scale. They are independent display sectors. The globe provides geographic context only. Arc positions do not locate crises and the probabilities do not sum to a global risk estimate.

Select a domain to inspect its current issue, target dates and latest observations. A forecast uses only the releases available when it was published. If the same source later revises that release, the recorded prediction stays fixed.

## 19 / Stress indicators

Economy tracks US initial unemployment claims. Geopolitics measures the frequency of adverse geopolitical coverage in newspapers. Energy tracks the weekly average Europe Brent spot price. Supply chains tracks the New York Fed’s monthly Global Supply Chain Pressure Index. Each series is a limited proxy for its domain.

The worker checks for updates every six hours. Three series use complete weeks. The supply chain series uses months. Publishing new forecasts depends on new releases. The six-hour Earth signals forecasts follow a separate clock.

## 20 / Reading the audit

The ledger keeps forecasts pending until the target observations arrive. On resolution, the system updates each model’s influence based on its past errors. The replay diagnostic uses revised historical observations. It is separate from the prospective record. No model has established live forecasting skill yet.
