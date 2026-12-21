# Rehoboam

An open-source forecasting computer inspired by *Westworld*. The engineering question is how early a system can detect a disruption, explore responses and learn from its forecasting errors.

**[Explore the architecture](https://kulraj69.github.io/vivarium/)** · [Computer blueprint](docs/ARCHITECTURE.md) · [Forecast lab](https://kulraj69.github.io/vivarium/#watch) · [Calibration results](https://kulraj69.github.io/vivarium/#learning) · [Field guide](docs/KNOWLEDGE.md)

The prototype runs on a CPU. It monitors a synthetic supply system, saves a checkpoint, projects several futures and compares the warning with a separate replay. The public site contains saved results. The local Python service runs new experiments. Continuous data collection and production deployment are proposed.

```mermaid
flowchart TD
    A[Observed stocks and flows] --> B[State at warning time]
    B --> C[No-aid forecast]
    B --> D[Matched interventions]
    C --> E[Validation and harm checks]
    D --> E
    E --> F[Recommendation or abstention]
    A --> G[Later observations]
    F --> H[Forecast audit]
    G --> H
```

## What can you do with it?

- **Detect** a sustained resource decline using only the observations so far.
- **Forecast** how often it develops into a shortage if nobody intervenes.
- **Compare** cash aid, direct deliveries, retaining essentials and leaving trade alone.
- **Verify** the leading response against fresh draws. Inspect the uncertainty, cost and harm checks.
- **Audit** what actually happened in the original synthetic episode after freezing the decision.

## Run your own scenario

Use Python 3.12 from the repository root.

```sh
python -m pip install -r requirements-core.txt
python -m rehoboam
```

Open [Forecast lab](http://127.0.0.1:8790/#watch), select **New run**, change severity or seed and run the watch. The initial case is saved. A fresh watch runs locally and can take a minute or more. The [knowledge base](http://127.0.0.1:8790/#guide) is searchable. [Futures](http://127.0.0.1:8790/futures) supports manual scenario comparisons.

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

## Learning from forecast errors

Run `python -m rehoboam.calibration` to replay the saved observations. After 20 warm-up episodes, the mean squared probability error over 75 further episodes was 0.4756 for raw stress projections, 0.2523 after correction and 0.2532 for a simple frequency baseline. The corrected estimate closely tracks that baseline. The experiment has yet to demonstrate a reliable advantage over it.

## Test the model

Find a missed crisis, report a policy that helps on average but hurts a district, or add uncertainty about recovery time. [Start with the case protocol](CONTRIBUTING.md).

[Runtime and API](docs/FORECAST_LAB.md) · [Research roadmap](docs/ROADMAP.md) · [Case submission guide](CONTRIBUTING.md) · [Earlier project notes](https://github.com/Kulraj69/vivarium/blob/0e376cd8d2bb64dc5dfc43b767b68d0ff5dc50c0/README.md)

Rehoboam uses synthetic data throughout. It has no validated predictive accuracy for real populations. Recommendations are advisory. No action is automatically applied. The repository URL and internal Python engine retain the historical Vivarium name for compatibility.
