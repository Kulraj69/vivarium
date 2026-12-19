# Vivarium · Divergence Lab

**What happens to people whose paychecks never stopped?** Suspend some call-centre wages in a synthetic city, watch the effects spread through local spending and compare alternative responses. The experiment runs offline. The MIT-licensed code is independent of any other Vivarium project.

![Simulated households arranged by district](docs/observatory.png)

## Try it in a minute

Open [index.html](index.html) locally in a modern browser. No server, installation, telemetry, model key or GPU is needed.

1. Keep seed **42** and move the timeline to **day 56**. The no-support shock shows 768 households short on essentials, of which 307 have service jobs. Select **With support** to compare the same day.
2. Set **Spending feedback** to zero and press **Run three futures**. On the same day the shock branch now shows 461. This is an experiment on a mechanism built into the model.
3. Reset, inspect household **2** on day 45, then open **Experiments**. Run the 20-seed comparison, the feedback comparison and the day-21 forecast check.
4. **Export run** saves the last committed configuration and all daily aggregates. Unapplied changes stay out of the export. Use the `config` object alone as a new CLI scenario.

The three branches share a seed, household characteristics and expense draws. Neither the population nor the response rules come from observations. No output estimates a real person's behaviour. See the [model specification](docs/MODEL.md) and [development plan](docs/ROADMAP.md).

## Run from source

Requires Node.js 20+ for development. There are no npm dependencies. Run commands from the extracted project root.

```sh
node --test
node scripts/build.js
node scripts/run.js examples/default.json
node scripts/run.js examples/default.json 100 > my-results.json
node scripts/run.js examples/default.json 1 full > my-run.json
node scripts/sweep.js 20 > my-policies.csv
node scripts/train.js > my-model.json
```

The build combines the layout, CSS, shared engine, forecast model and interface into one HTML file. Edit the sources, then rebuild. To replace the fitted model, validate the newly generated JSON, copy it to `examples/forecast.json`, rebuild and rerun all tests. A simulator change requires a new version, fresh evaluation and a review of the reference results.

## Repository map

| Path | Responsibility |
| --- | --- |
| `src/engine.js` | Seeded population, three independent simulations, daily accounting, traces, summaries |
| `src/forecast.js` | Five aggregate features through day 21 and logistic inference |
| `src/app.js` | Canvas ring, time series, inspector, experiment controls, JSON export |
| `src/layout.html` and `src/style.css` | Browser interface and responsive layout |
| `scripts/run.js` | Full single-run export or nearest-rank statistics over consecutive seeds |
| `scripts/sweep.js` | Cost and avoided household-days for 13 responses at four feedback levels |
| `scripts/train.js` | Fit, score, calibration bins and stronger-feedback test |
| `examples/` | Configuration, 100 matched worlds, 52 policy rows and fitted model |
| `test/` | Engine invariants, forecast cutoff, regression checks and a UI contract test with stand-in DOM nodes |
| `docs/` | Equations, experiment plan and roadmap |

## Use as a module

```js
const V = require('./src/engine')
const result = V.run({seed:42, cut:65, feedback:100}, {trace:1})
console.log(V.summary(result))
console.table(V.arms.map(arm => ({arm, ...result[arm].trace[44]})))
```

The API uses zero-based household indexes. The interface uses one-based IDs. Day 45 is series index 44. Use `V.simulate(input, 'response')` to run one branch. A run stores daily aggregates by default. Set `frames:true` for the compact per-household status arrays used in the UI.

## Reproduce the reference experiment

With the supplied configuration, the 90-day totals are 6 baseline, 25,167 shock and 1,795 supported household-days short. A single household can count on many days. Across 100 paired seeds from 42 to 141, the median difference between shock and support is 26,738 household-days. The central simulation range is 24,390 to 28,636 using nearest-rank P10 and P90. All amounts are fictional credits.

The classifier predicts one aggregate threshold inside this simulator. Its Brier loss on 300 held-out simulated cities was 0.0766. On 300 more with a different spending rule strength it rose to 0.1161. See [forecast limits](docs/MODEL.md#forecast). No observational accuracy claim follows.

## Contributing

Open a small change with a motivating question, expected direction, a counterexample and a deterministic test. Keep experiments synthetic. If changing an equation, compare old and new outcomes on the same seeds. New branches must preserve pre-intervention history. The checked-in workflow runs tests and verifies the HTML build on pushes and pull requests.

Licensed under [MIT](LICENSE). The project is ready to import into a separate repository such as `vivarium-divergence`. The offline ZIP does not depend on any hosted service.
