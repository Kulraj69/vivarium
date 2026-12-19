# Vivarium Core 0.2 — implementation and engineering plan

**Project-direction update (2026-12-20):** Rehoboam is now the primary application and Vivarium its synthetic world engine. See the [Rehoboam architecture, executed experiments and current roadmap](REHOBOAM_IMPLEMENTATION.md). The earlier modules, experiments and collaboration research below remain available as the substrate and historical context. The repository remains private; the updated public-facing draft is in the new Rehoboam documentation.

**Cognition-phase update (2026-12-19):** [Cognitive agents and social world](COGNITION_IMPLEMENTATION.md) are now implemented as an extension of this kernel, with optional local Ollama decisions, memory, goals, contextual learning, mutual peer interaction, offline matched branches and an actual one-way life-save trait import. The original fast core remains unchanged in behavior. Live model validation and bidirectional synchronization remain pending; read the new document for current progress.

This is the first executable roadmap increment. It is an independent synthetic economy kernel, alongside the original Living Systems town and the JavaScript Divergence Lab. Existing engines, assets and reference data remain unchanged. The core is not a faithful model of a real economy, is not a personal profiling system, and contains no real persons or individual traces.

## Run locally

From the repository root, on Python 3.12:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-core.txt
python -m unittest discover -s core_tests -v
python -m vivarium_core.cli run core_examples/wage.json --out runs/wage-42
python -m vivarium_core.cli verify runs/wage-42
python -m vivarium_core.cli run core_examples/transport.json --out runs/transport-42
python -m vivarium_core.cli sweep core_examples/wage.json --seeds 20
python -m vivarium_core.benchmark --days 30
python -m uvicorn vivarium_core.api:app --host 127.0.0.1 --port 8790
```

Open http://127.0.0.1:8790 for the new observatory or /docs for the OpenAPI interface. The API is a bounded local synchronous service, not a multi-tenant deployment. It runs one experiment at once and rejects large interactive jobs. CLI supports larger experiments. On Windows activate the virtual environment using its Scripts directory. The existing app remains at port 8787.

## Architecture

```mermaid
flowchart TD
    C[Scenario config + PCG64 substreams] --> I[Initialize world arrays]
    I --> L[Capacity constraints and layoffs]
    L --> O[Frozen observations]
    O --> P[Rule or memory policy]
    P --> R[Deterministic job resolver]
    R --> X[Production and outside sales]
    X --> W[Wages and capped transfers]
    W --> M[Food market and transport]
    M --> V[Conservation checks]
    V --> H[Daily metrics + journal hashes]
    H --> S[Verified snapshots / branch comparisons]
    S --> A[Local FastAPI / observatory]
    S --> E[Multi-seed and scikit-learn evaluation]
    S --> D[Optional Mesa DataCollector]
```

### Modules and integrations

| Location | Responsibility |
|---|---|
| vivarium_core/engine.py | NumPy vectorized fixed-width integer arrays, household/firm state, deterministic policy/resolution, conserved money and stocks |
| vivarium_core/experiments.py | Exclusive experiment writer, SHA-256 manifest, verification, multi-seed evaluation, one-way life-save aggregate adapter |
| vivarium_core/cli.py | Run, sweep, verify, resume, bridge and Mesa commands |
| vivarium_core/api.py / dashboard.html | Actual FastAPI service and an original interactive economic observatory |
| vivarium_core/mesa_adapter.py | Optional Mesa Model and DataCollector integration; Mesa does not own the kernel state |
| vivarium_core/evaluation.py | Actual scikit-learn StandardScaler + LogisticRegression, proper Brier scores and baseline comparison on synthetic data |
| vivarium_core/benchmark.py | Independent processes at multiple population sizes, wall time and peak process RSS |
| core_tests/ | Invariants, overload and conflict rejection, paired pre-shock histories, budget/recovery, snapshot replay, manifest and API tests |
| core_examples/ | Configs, measurements, forecast weights/evaluation, 20-seed results, life manifest and compressed exact reference run |

We directly use [NumPy](https://github.com/numpy/numpy), [FastAPI](https://github.com/fastapi/fastapi), [scikit-learn](https://github.com/scikit-learn/scikit-learn) and the optional public [Mesa](https://github.com/mesa/mesa) API. They are declared external dependencies, not copied source. The Mesa bridge follows its [Model/DataCollector documentation](https://mesa.readthedocs.io/stable/overview.html). Run separately with:

```sh
python -m pip install -r requirements-mesa.txt
python -m vivarium_core.cli mesa core_examples/wage.json
python -m pip install -r requirements-evaluation.txt
python -m vivarium_core.evaluation
```

Mesa was not available in the local execution environment and installation did not resolve a distribution. The actual adapter code and comparison test are checked in; that test is skipped here and the workflow is configured to install Mesa and exercise it. We do not claim Mesa runtime validation. NumPy, FastAPI and scikit-learn executed successfully locally. BAM Engine, Concordia, AgentTorch and Generative Agents inspired the economic, world-adjudication, vectorization and memory design respectively; none of their code is copied, linked or claimed integrated. Pin and review licenses before incorporating upstream components.

## Model semantics

One household represents one synthetic economic agent. There are two firms per district (export and food), a government reserve and a finite outside sector. Initial population and skills are generated from labeled random streams. Wages, food price and reserve allocations are fictional integer credits.

At each tick:

1. Apply job capacity. During a wage shock export vacancies fall by the configured fraction; on recovery they reopen. Tie-breaking uses a seed/day-specific permutation. No worker occupies multiple jobs.
2. Freeze agent observations. Agents propose work, search, training or rest. The memory policy reduces expected wages after rejected job applications, sometimes trains, and periodically retries export jobs after acquiring relevant skill. It is a hand-authored state machine, not neural learning.
3. Resolve job competition by skill, seeded priority and stable ID. Households apply within their own district. A vacancy cannot be awarded twice.
4. Outside sector buys export output. Food firms buy inputs and produce integer food units. Wages are paid from firm balances, with unpaid wages recorded. The outside sector is explicitly funded at initialization.
5. If the scenario is active the government may distribute bounded support toward immediate food cost, lowest cash first, until its finite reserve runs out. No credit is created.
6. Each household can buy at most one food unit at a fixed price plus transport. Affordable buyers compete for available district stock. Money flows to firms and outside sector; goods are consumed immediately. Record shortfalls, not biological hunger or deaths.
7. Verify nonnegative balances, total cash conservation, stock conservation, legal employment and budget reconciliation.

For every batch of postings, total outgoing plus nonnegative balances are checked before atomically applying debits and credits. The journal stores day, reason, number and total value of postings, plus SHA-256 of ordered individual debit/credit postings, chained across batches. Individual postings are *not* persisted as a full transaction log; exact replay recreates them. Inventory identity: initial stock + production - units consumed = ending stock. Money identity: households + firms + government + outside = initial total. Snapshots persist all state plus the accumulated summaries and journal. They are restored with schema, shape, journal-chain and accounting validation; the experiment manifest also checks file bytes. These are integrity checks, not signed or adversarial-proof audit records.

Reference branches initialize identical budgets and agents, use the same labeled daily random streams, and differ only in scenario/support parameters. Compare paired runs, not policy-independent causal claims. Snapshot resume preserves the exact tail with the same configuration, not arbitrary interactive branching of the scenario after a checkpoint.

## Data and result provenance

- [Wage example](../core_examples/wage.json) and [transport example](../core_examples/transport.json).
- [Reference summary](../core_examples/reference-summary.json) and [exact archived run](../core_examples/reference_run.zip). Extract the ZIP into a new directory and run verify. Manifest includes code hash, Python/NumPy versions, run ID, checksums, configs, and final snapshots for all three arms.
- [20-seed paired sweep](../core_examples/sweep.json): all row-level aggregate results and 10th/90th percentile simulation range.
- [Benchmark](../core_examples/benchmark.json): 2,400 / 10,000 / 100,000 household worlds, 30 days, one CPU process per size, no LLM calls. Wall clock excludes snapshot serialization; RSS includes serialization. Other experiments ran concurrently on the host, so treat results as preliminary host-specific samples rather than rigorous performance percentiles.
- [Synthetic evaluation](../core_examples/evaluation.json): 80 training seed worlds, 40 disjoint ordinary test worlds and 40 shifted transport test worlds. Features come exclusively from days 1–14; target mean shortfall share on days 21–30 >= 25%. The training event rate is 97.5%, so low ordinary Brier loss does not show broad predictive skill. Distribution shift substantially worsens calibration; persistence outperforms the learned model on shifted data. Model weights and reliability bins retained. No real-world validity established.
- [Life-save bridge example](../core_examples/bridge-manifest.json): source SHA-256, anonymous population and resource totals, explicit population multiplier and config. Resources are context only, not converted into monetary balances. Source JSON is never mutated and no individual histories are exported.

## Roadmap execution status and next steps

| Roadmap tranche | Status | Remaining work / acceptance |
|---|---|---|
| Week 1: reproducible experiment | Implemented in core | Exclusive writer, version/hash, reference archive. Real device/browser visual QA, raw postings export and richer provenance remain. |
| Weeks 2–3: accounts / behavior | First working increment | Firms, wage/food/transport flows, constrained job resolution, memory and training. Add heterogeneous firms, vacancy creation, prices, housing, savings, credit and debt ledgers. Tests must conserve each stock and prevent unauthorized negative balances. |
| Weeks 4–5: replay / second shock | First working increment | Exact snapshot resume and transport shock. Next implement branch-at-checkpoint with compatible inherited assumptions, stronger scenario schema/version, policy alternatives under common budget, district-level normalized welfare metrics. |
| Weeks 6–8: evidence | Synthetic prototype only | Implement versioned, as-of public aggregate data ingestion after license review; temporal holdouts and persistence/seasonal baselines for the identical empirical target. No person-level data. |
| Weeks 9–12: scaling | Preliminary CPU benchmark and local API | Measure multiple repetitions, p50/p95, memory, worker cancellation and fixed workload on isolated host. Add process worker queue, idempotent run creation, immutable object store and database metadata. Compare exact fixtures before replacing old engine. |
| Life-world integration | Read-only source aggregate adapter | Add explicit quantity/scale mapping and district-level return deltas; no bidirectional state edits until tick and units are reconciled. |
| Language-model / ALife research | Existing town bridge preserved, new economy policy deliberately deterministic | Implement optional bounded model policy using typed actions, validated fallback and recorded decisions; compare with rule policy before making claims. Compare emergent behavior metrics against JaxLife and ASAL; evaluate upstream license compatibility. |

### Next engineering backlog

1. **Economic correctness:** full posting export option (bounded), independent ledger replay and tamper tests; housing and household consumption basket, heterogeneous productivity and wage bids; validate accounting before performance optimization.
2. **Experiments:** branch from a specific checkpoint with a manifest linking parent state, intervention and config; calculate paired intervals and worst-district *rates* across seeds; evaluate alternative support allocations rather than treating modeled policy differences as empirically causal.
3. **Artificial life:** define energy, learning and ecology balance, common life-world interface and multi-generation experimental metrics. Keep synthetic identities and goals only.
4. **Open-source integrations:** install/test Mesa using CI; implement an independent small reference fixture in Mesa for cross-engine comparisons. Evaluate Concordia public API for typed proposed actions and MiroFish/CAMEL scenario fixtures only after reviewing interfaces and licenses. Benchmark comparable workloads rather than importing whole applications or cloning their interfaces.
5. **Evidence:** choose an aggregate public series with licensed access, exact labels and preregistered horizon; hold back a final temporal block; record base rates, Brier/calibration, MAE, sensitivity, failure cases and source versions.
6. **Deployment:** move from local synchronous FastAPI to queued jobs and explicit auth, quotas, cancellation, storage limits, sandboxed optional model inference and versioned APIs. Do not expose the current local server publicly.

Track actual collaboration proposals in [research landscape](RESEARCH_LANDSCAPE.md) and [outreach tracker](OUTREACH_TRACKER.csv). Existing [12-week roadmap](../divergence-lab/docs/ROADMAP.md) remains the research direction. The above statuses distinguish executable results from planned work.
