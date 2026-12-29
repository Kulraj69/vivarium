# Rehoboam computer architecture

**Engineering objective** — Build a machine that records what it knew at a given time, forecasts a measurable event, detects unexpected outcomes and improves future probability estimates. Every warning should be reproducible from its original evidence.

[Explore the interface](https://kulraj69.github.io/vivarium/) · [Current code and API](FORECAST_LAB.md) · [Methods](KNOWLEDGE.md) · [Implementation sequence](ROADMAP.md)

## 1. What runs today

The [stress monitor](CRISIS.md) checks four public datasets for new weekly and monthly releases. Its forecast worker and the hourly Earth signals worker share a single serialized writer group and publish separate ledgers. The UI shows original probabilities, later outcomes and retrospective tests separately.

The [Earth signals loop](LIVE.md) runs on GitHub Actions. It records NOAA and USGS observations, issues fixed forecasts and updates per-feed model weights after observed outcomes. A separate [data branch](https://github.com/Kulraj69/vivarium/tree/forecast-data) stores the ledger. GitHub Pages reads a compact view, with a clearly dated fallback if the request fails. The system has no demonstrated forecasting advantage over its baseline.

The optional local Python service runs synthetic interventions and an independent offline calibration experiment. The workstation design below is a proposed extension for heavier workloads.

### Source registry and observation archive

[rehoboam/catalog.py](../rehoboam/catalog.py) lists every public source: 18 pulse feeds plus the 16 the stress, Earth signals and oil engines collect. [docs/SOURCES.md](SOURCES.md) is generated from it, and a test fails if the two drift apart.

The pulse job fetches each URL once, parses it with a format check that names what changed, and appends accepted values to `archive/<feed>.jsonl` on the data branch. Each line carries the period, value, revision number, receipt time and payload digest. Re-ingesting the same batch adds nothing. A changed value adds a revision, and `archive.as_of(records, t)` returns what was known at time `t`. This is roadmap step 1, built for the pulse feeds first. [LIVE_SOURCES_RESEARCH.md](LIVE_SOURCES_RESEARCH.md) explains which feeds were chosen, which were deferred and why. The stress and Earth signals engines can move onto it one at a time.

```mermaid
flowchart LR
    R[Catalog] --> F[Fetch once per URL]
    F --> P{Parser format check}
    P -->|Fail| S[Status with reason]
    P -->|Pass| A[Append-only archive]
    A --> H[Pulse report: freshness and unusual readings]
    A -.-> E[Forecast engines, next]
    S --> H
    H --> U[Source health table]
```

### Oil experiment boundary

The [oil research pipeline](ENERGY.md) runs after primary publication. It validates eight additional EIA series and two daily FRED series in a four-worker pool. Weekly data join on the Brent origin. Only the nearest-neighbor estimate changes. Each experiment independently reproduces the original before locking a candidate. Its result is matched to the primary resolution. Missing feeds and late releases stay visible.

```mermaid
sequenceDiagram
    participant A as Primary engine
    participant L as Public ledger
    participant E as Oil experiments
    participant U as Dashboard
    A->>L: Commit issue and source hash
    E->>L: Read locked Brent issue
    E->>E: Check inputs and reproduce control
    alt Before target and eligible
      E->>L: Append storage or flow pair
    else Missing data or late
      E->>L: Record status
    end
    U->>L: Read versioned snapshot
    A->>L: Record first accepted result
    E->>L: Score only matching pairs
```

### Market research boundary

![Local event clock and public release clock](figures/clocks.svg)

See the [research handbook](HFT.md) for the data contract, failure behavior, matched replay, benchmark limitations and interface wireframes. The weekly context process writes atomic local snapshots. The C++ loop reads quote rows independently and never calls the network.

## 2. Physical design

Start with one Linux workstation. These are planning estimates, with no measured throughput guarantee.

| Component | Initial allocation | Responsibility |
| --- | --- | --- |
| CPU | 8 physical cores | Reserve two cores for ingestion, queries and the OS. Start at four forecast processes. Profile before adding more. |
| Memory | 32 GB | Budget 8 GB for the OS and page cache, 8 GB for state and service processes, and 4 GB per forecast worker. Measure peak resident memory. |
| Storage | 1 TB NVMe plus separate backup | Append input revisions, checkpoint files, forecast records and outcome records. Keep a restore-tested copy off the host. |
| Network | Standard Ethernet | Outbound feed fetches with timeouts. Keep the experimental API on loopback. Serve reviewed static reports separately. |
| GPU | Optional | Profile matrix-heavy workloads first. The current Python simulation requires no accelerator. |

At 100,000 observations per day and 1 KiB per observation, raw input is about 35 GiB per year. A planning factor of three for metadata, indexes and staging brings that to roughly 105 GiB. Measure actual snapshot and model growth separately. Stop scheduling large runs before free space falls below the reserved recovery budget.

## 3. Data flow and isolation

```mermaid
flowchart TD
    A[Source adapters] --> B{Schema and freshness}
    B -->|Fail| X[Quarantine]
    B -->|Pass| C[Versioned event log]
    C --> D[State at cutoff]
    D --> E[Baseline and forecast models]
    D --> F[Isolated scenario workers]
    E --> G[Issued forecast ledger]
    F --> H[Scenario report]
    G --> I[Human review]
    H --> I
    C --> J[Outcome resolver]
    G --> K[Error and divergence monitor]
    J --> K
    K --> L[Candidate calibration]
    L --> M{Time-based evaluation}
    M -->|Approved| N[Model registry]
    M -->|Rejected| O[Retain current revision]
    N --> E
```

The forecast ledger contains predictions about observable events. A scenario report describes consequences conditional on assumptions. Only the observed path can supply a real outcome. Keep projected observations out of the ingestion and training streams.

### Ingestion and memory

Use an append-only record store and a small relational index. Start with compressed files and SQLite, one writer and independent read-only jobs. Switch to a multi-writer service only when the write queue or contention warrants it.

| Record | Required fields | Invariant |
| --- | --- | --- |
| Observation | source, source key, revision, event time, release time, received time, units, value, payload digest | Repeated imports are idempotent. Corrections add revisions. |
| Snapshot | cutoff, input revision IDs, transformation version, quality flags, digest | Only data released and received by the cutoff can appear in a live snapshot. |
| Forecast | target version, cutoff, horizon, issue time, snapshot ID, model revision, probability, baseline, seed | Persist before the target window begins. Reject duplicates by target, cutoff, horizon and model revision. |
| Scenario | snapshot ID, intervention, assumptions, random stream, resource costs, outcomes | Simulated data stays in a separate namespace. |
| Resolution | forecast ID, observed value, label version, resolved time, quality status | Pending and unavailable labels remain distinct from a negative event. |
| Model | revision, training cutoff, evaluation window, metrics, approval, previous revision | Switch an active pointer atomically and keep the previous model available. |

Use UTC. Derive current state by selecting the latest eligible revision for each source key. For connected systems, maintain time-valid links such as supplier → district alongside stock and flow estimates. Store missingness and age next to every derived feature. A graph database is optional.

Example failure test — At 10:00 the computer knows inventory is 100. At 12:00 a correction revises it to 80. Replaying the 11:00 forecast must still use 100. When reconstructing from historical release archives, label the result a backtest and document the assumed ingestion delay.

### Compute and scheduling

1. Write and validate the input batch. Quarantine broken units, mismatched keys or implausible timestamps. If required feeds are stale, mark the run unavailable.
2. Seal an immutable snapshot. Submit jobs keyed by target, snapshot, horizon and model revision. Retry expired leases using the same job ID and seed.
3. Compute a simple baseline on every run. Fit model parameters only on outcomes available by the cutoff. Freeze predictions and input provenance before observing results.
4. For interventions, fork isolated copies with matched perturbations. Reject infeasible options first. Use independent draws for validation and surface uncertainty, cost and harm alongside the recommendation.
5. Resolve the prediction when its target matures. Recompute diagnostics without changing the original record. A revised label creates another resolution version.

A failed worker must leave either a complete result or a retriable job. Bound concurrent jobs using measured peak memory and cancel incomplete batches at the deadline. Never present a partial draw count as complete.

## 4. An additional economic forecasting task

Proposed pilot — estimate the probability that the **next first release** of a chosen monthly aggregate series is below the preceding first release. One candidate is the US industrial production index via the [FRED observations API](https://fred.stlouisfed.org/docs/api/fred/series_observations.html). Verify release history, permitted use and revision coverage before ingestion. This pilot tests data integrity and predictability. A single decline is not a crisis label.

Issue once per release cycle after the prior value is available. Archive first releases separately from revisions. Compare a smoothed historical event frequency and a regularized model using lagged changes. Predeclare the training window, validation window, final untouched dates and handling of missing releases. If a vintage is unavailable, mark that cutoff unscorable. Never silently substitute a later revision.

## 5. Divergence and learning

Separate data failure from model error. A missing feed triggers a data-quality incident. For a resolved binary event, log the residual `y − p` and the Brier loss `(p − y)²`. Compare rolling mean loss with the baseline over identical resolved windows. Use lead time, miss rate and false alarms for warning decisions. For continuous targets also report coverage and width of prediction intervals. Set alert thresholds using earlier validation data and record the expected false-alarm rate.

The current [calibration experiment](../rehoboam/calibration.py) evaluates shortage onset within 28 synthetic steps. Three stress projections supply a raw probability `p`. For each of the four possible values, keep the number of prior episodes `n` and prior crises `k`. The corrected estimate is `(6p + k) / (6 + n)`. The baseline is `(1 + total prior crises) / (2 + total prior episodes)`. Compute estimates before applying the current label.

```sh
python -m rehoboam.calibration
# Optional, recompute the saved sample using four CPU processes
python -m scripts.build_calibration
```

Of 96 seeds, 95 triggered investigation. With 20 warm-up episodes and 75 subsequent evaluations, raw Brier loss was **0.4756**, corrected loss **0.2523** and baseline loss **0.2532**. In 86 of 95 episodes all three projections anticipated a crisis, yet only 44 of those episodes had one. The stress assumption omits early recovery. Calibration mostly learns the underlying frequency. The tiny observed advantage over that baseline does not establish predictive skill. Seed order is artificial and the sample omits untriggered episodes.

For future deployment, compare candidate changes against a frozen baseline in chronological windows. Include uncertainty on paired differences, using blocks when outcomes overlap. Require useful improvement without unacceptable subgroup harm or increased missed events. Run the candidate in parallel before human approval. Roll back on sustained regression. The computer has no actuator or authority to implement an intervention.

## 6. A trace through the working prototype

At epoch 16, food stocks have declined by 6.71% over three steps. The monitor projects sustained shortage onset at 37. The separate no-aid replay records the first shortfall at 35 and sustained onset at 42. An early recovery changes none of the observations available at 16, yet removes the crisis entirely. This is the reason to test recovery uncertainty before trusting a high conditional confidence level.

See [the saved forecast](../rehoboam_examples/watch.json), [controls](../rehoboam_examples/controls.json) and [runtime tests](../core_tests/test_watch.py).
