# Rehoboam research roadmap

## 0.5 · A decision with an audit trail

The current release can detect degrading food or water supply, forecast a sustained shortage, pair four responses, withhold weak recommendations and compare the warning with an independent continuation of the original scenario. The four published test cases include a false alarm.

## 0.6 · Predict recovery as well as failure

The two reference endings have identical observations. No detector can distinguish them at epoch 16 without more information. Generate multiple recovery dates per observed state. Keep a persistent stress branch for comparison. Explicitly score a short intervention followed by a fresh check, including the income lost before recovery.

Publish the rate of unnecessary interventions, missed crises, lead time and avoided shortfalls on held-out seeds. Preserve an untouched scenario set and a simple last-observation baseline. Report inconclusive and censored episodes separately.

## 0.7 · Show who pays

Report shortages, peak demand, deaths and changes in income by district. Expose objectives that prioritize revenue, scarce public funds or the worst affected district. Display trade-offs instead of hiding them in one weighted score. Test finite freight routes and time to delivery.

Acceptance requires a scenario where the overall winner fails a district-level check and a visible explanation of that failure.

## 0.8 · A challenge anyone can submit

Define a versioned input for stock, demand and replenishment time series so a new case can be studied independently of the original generator. Add a benchmark runner that evaluates forecast timing and scoring against hidden endings, with deterministic replay. Validate on held-out synthetic cases before considering external data.

A useful first submission is a small case that changes a decision. See the [contribution guide](../CONTRIBUTING.md).
