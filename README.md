# Rehoboam

**An open-source forecasting computer for economic, geopolitical, energy and supply chain stress. Every prediction has a public record.**

[Live stress monitor](https://kulraj69.github.io/vivarium/) · [Forecast ledger](https://github.com/Kulraj69/vivarium/tree/forecast-data) · [Architecture](docs/ARCHITECTURE.md) · [Methods](docs/CRISIS.md) · [Roadmap](docs/ROADMAP.md)

[![Stress forecasts](https://github.com/Kulraj69/vivarium/actions/workflows/stress.yml/badge.svg)](https://github.com/Kulraj69/vivarium/actions/workflows/stress.yml)
[![Observation workflow](https://github.com/Kulraj69/vivarium/actions/workflows/forecast.yml/badge.svg)](https://github.com/Kulraj69/vivarium/actions/workflows/forecast.yml)

I started Rehoboam as a side project after watching *Westworld*. I wanted to build a computer that could put a probability on a future event, publish it before the event happened and explain how the result changed its next prediction.

## Global stress monitor

[Open the monitor](https://kulraj69.github.io/vivarium/) and select a domain. The globe rotates and the four surrounding arcs show the forecast probabilities. Each domain has its own scale. Select a channel to see its target window, source history and model weights. The ledger keeps the original prediction available for comparison with the eventual observation.

| Domain | What counts as stress | Source |
| --- | --- | --- |
| Economy | Weekly US initial claims at least 15% above the four-week mean at issue | US Labor Department via FRED |
| Geopolitics | A week of geopolitical risk coverage at or above its trailing 90th percentile | Caldara and Iacoviello |
| Energy | A weekly Brent average at least 10% above or below the price at issue | US EIA |
| Supply chains | Monthly global pressure at least one standard deviation above average | New York Fed |

The worker checks for new releases four times per day. Forecasts cover future weeks or months. Rehoboam locks each probability before the target period begins, measures the eventual error and adjusts three model weights independently for each domain.

The forecasts measure **indicator thresholds**. They do not establish the probability of war, recession or a system-wide emergency. Revised historical replays appear separately from prospective results. Predictive skill is still an open question.

[Stress protocol](docs/CRISIS.md) · [Forecast engine](rehoboam/stress.py) · [Latest JSON](https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/stress.json) · [Scheduled runs](https://github.com/Kulraj69/vivarium/actions/workflows/stress.yml)

```sh
python -m pip install -r requirements-signals.txt
mkdir -p runs/stress
python -m rehoboam.stress runs/stress
```

## Earth signals

The [Earth signals view](https://kulraj69.github.io/vivarium/#live) uses the separate [six-hour protocol](docs/LIVE.md).

| Public source | Question for each six-hour UTC window |
| --- | --- |
| [NOAA Space Weather Prediction Center](https://www.swpc.noaa.gov/products/planetary-k-index) | Will the estimated planetary Kp index reach 3 or more? |
| [USGS earthquake catalog](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php) | Will at least four earthquakes of magnitude 4.5 or higher be recorded worldwide? |

A scheduled job checks both feeds hourly. Each published forecast stays fixed. Once a window closes and observations have had two hours to arrive, the engine measures its error, flags surprising outcomes and adjusts the weights of three simple models. The dashboard shows those weights, pending results, forecast history and the error of a simple baseline.

These are experimental estimates of aggregate activity. They have no established predictive advantage and cannot locate or time an individual earthquake. Use official services for warnings.

```mermaid
flowchart TD
    A[NOAA] --> C[Validate and aggregate]
    B[USGS] --> C
    C --> D[Closed windows]
    D --> E[Three probability estimates]
    E --> F[Locked forecast]
    D --> G[Later observation]
    F --> H[Measure error]
    G --> H
    H --> I[Update model weights]
    I --> E
    H --> J[Public audit]
    F --> J
```

### Run the Earth signals engine

Python 3.12 and the standard library are enough. The first command starts an independent local ledger. Subsequent runs reuse it. The public schedule runs separately on GitHub.

```sh
python -m rehoboam.live runs/observations --init
python -m rehoboam.live runs/observations
python -m unittest discover -s core_tests -p test_live.py
```

[Inspect the code](rehoboam/live.py) · [Read the latest JSON](https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/live.json) · [See each scheduled run](https://github.com/Kulraj69/vivarium/actions/workflows/forecast.yml)

## Synthetic scenario lab

The [scenario lab](https://kulraj69.github.io/vivarium/#watch) tests intervention logic on a separate synthetic supply system.

- **Detect** a sustained resource decline using only the observations so far.
- **Forecast** how often it develops into a shortage if nobody intervenes.
- **Compare** cash aid, direct deliveries, retaining essentials and leaving trade alone.
- **Verify** the leading response against fresh draws. Inspect the uncertainty, cost and harm checks.
- **Audit** what actually happened in the original synthetic episode after freezing the decision.

### Run your own scenario

Use Python 3.12 from the repository root.

```sh
python -m pip install -r requirements-core.txt
python -m rehoboam
```

Open [Scenario lab](http://127.0.0.1:8790/#watch), select **New run**, change severity or seed and run the watch. The initial case is saved. A fresh watch runs locally and can take a minute or more. The [knowledge base](http://127.0.0.1:8790/#guide) is searchable. [Futures](http://127.0.0.1:8790/futures) supports manual scenario comparisons.

For a reproducible JSON result, run the same monitor without the UI.

```sh
python -m rehoboam watch rehoboam_examples/scenario.json --draws 5 --checks 10 --horizon 28 > result.json
```

<details>
<summary><strong>Reference experiment and false alarm</strong></summary>

The monitor alerted at epoch 16. The no-aid replay experienced its first shortage at 35 and crossed the sustained crisis threshold at 42. Forecast onset was 37. The timing estimate was five steps early.

| Response | Median shortfalls prevented | Improvements over no aid | Median public spend | Median export revenue lost |
| --- | ---: | ---: | ---: | ---: |
| Retain essentials | 99.5 | 10/10 | 0 | 1,445 |
| Deliveries | 32 | 10/10 | 838 | 108 |
| Cash aid | −11 | 3/10 | 809 | 14 |
| No aid | 0 | — | 0 | 0 |

The leading response kept food and water in local markets. It sacrificed income. The 95% Wilson interval for improvement over no aid was 72.2–100% under simulated persistence. Each draw varies replenishment loss and decision ordering. The two top options improved on no aid equally often. The size of the improvement decided the ranking.

Change just one input, ending the drought at 18 instead of 45, and the monitor issues the same alert but no one ever goes short. **The false alarm is part of the demo.** See [recorded trials](rehoboam_examples/watch.json) and [controls](rehoboam_examples/controls.json).

</details>

### Offline calibration experiment

Run `python -m rehoboam.calibration` to replay the saved observations. After 20 warm-up episodes, the mean squared probability error over 75 further episodes was 0.4756 for raw stress projections, 0.2523 after correction and 0.2532 for a simple frequency baseline. The corrected estimate closely tracks that baseline. The experiment has yet to demonstrate a reliable advantage over it.

## Test the model

Find a missed crisis, report a policy that helps on average but hurts a district, or add uncertainty about recovery time. [Start with the case protocol](CONTRIBUTING.md).

[Runtime and API](docs/FORECAST_LAB.md) · [Research roadmap](docs/ROADMAP.md) · [Case submission guide](CONTRIBUTING.md) · [Earlier project notes](https://github.com/Kulraj69/vivarium/blob/0e376cd8d2bb64dc5dfc43b767b68d0ff5dc50c0/README.md)

The scenario lab uses synthetic data throughout. Recommendations are advisory. No action is automatically applied. The repository URL and internal Python engine retain the historical Vivarium name for compatibility.
