# Rehoboam

An open-source experiment in catching a crisis early, testing responses and finding out when a confident recommendation fails. Inspired by the computer in *Westworld*. Built for the fun of it.

![Rehoboam decision challenge. Food stocks have fallen 6.71% and nobody has gone hungry. Would you intervene?](docs/cover.svg)

**[Play Can you beat Rehoboam?](https://kulraj69.github.io/vivarium/)** · [Download for offline play](https://github.com/Kulraj69/vivarium/raw/refs/heads/main/demo/Rehoboam.html) · [Field guide](docs/KNOWLEDGE.md) · [Engineering notes](docs/ARCHITECTURE.md) · [Contribute a case](CONTRIBUTING.md)

Pick a response before the hidden trial is revealed. The response with fewer food and water shortfalls wins. Compare your result, try the alternate ending and copy your score to challenge a friend. Play 30 rounds across three crises. Both sides must keep exports open in two of the cases. The first attempt at each trial counts for this session. A rematch link gives a friend the exact same draw. No account or API key required.

The game scores one draw. The monitor chooses a policy using paired median improvement and safety checks across multiple draws. A single win does not establish that your policy is better overall. The live site uses saved data. Use the local app to generate fresh forecasts.

[Try a shared round](https://kulraj69.github.io/vivarium/#challenge/19/4) · [How scoring works](docs/KNOWLEDGE.md#13--thirty-rounds-and-same-trial-links)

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

Open [Crisis watch](http://127.0.0.1:8790), select **New run**, change severity or seed and run the watch. The initial case is saved. A fresh watch runs locally and can take a minute or more. The [knowledge base](http://127.0.0.1:8790/#guide) is searchable. [Futures](http://127.0.0.1:8790/futures) supports manual scenario comparisons.

For a reproducible JSON result, run the same monitor without the UI.

```sh
python -m rehoboam watch rehoboam_examples/scenario.json --draws 5 --checks 10 --horizon 28 > result.json
```

<details>
<summary><strong>Spoilers · The first warning and the case that fooled it</strong></summary>

The monitor alerted at epoch 16. The no-aid replay experienced its first shortage at 35 and crossed the sustained crisis threshold at 42. Forecast onset was 37. The timing estimate was five steps early.

| Response | Median shortfalls prevented | Wins against no aid | Median public spend | Median export revenue lost |
| --- | ---: | ---: | ---: | ---: |
| Retain essentials | 99.5 | 10/10 | 0 | 1,445 |
| Deliveries | 32 | 10/10 | 838 | 108 |
| Cash aid | −11 | 3/10 | 809 | 14 |
| No aid | 0 | — | 0 | 0 |

The leading response kept food and water in local markets. It sacrificed income. The 95% Wilson interval for improvement over no aid was 72.2–100% under simulated persistence. Each draw varies replenishment loss and decision ordering. The two top options won equally often against no aid. The size of the improvement decided the ranking.

Change just one input, ending the drought at 18 instead of 45, and the monitor issues the same alert but no one ever goes short. **The false alarm is part of the demo.** See [recorded trials](rehoboam_examples/watch.json) and [controls](rehoboam_examples/controls.json).

</details>

## Help break the forecast

Find a missed crisis, report a policy that wins on average but hurts a district, or add uncertainty about recovery time. [Start with the case protocol](CONTRIBUTING.md). Star the project if you want to follow the next experiment.

[Architecture and API](docs/ARCHITECTURE.md) · [Research roadmap](docs/ROADMAP.md) · [Case submission guide](CONTRIBUTING.md) · [Earlier project notes](https://github.com/Kulraj69/vivarium/blob/0e376cd8d2bb64dc5dfc43b767b68d0ff5dc50c0/README.md)

Rehoboam uses synthetic data throughout. It has no validated predictive accuracy for real populations. Recommendations are advisory. No action is automatically applied. The repository URL and internal Python engine retain the historical Vivarium name for compatibility.
