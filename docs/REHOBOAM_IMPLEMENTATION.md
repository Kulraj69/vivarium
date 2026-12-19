# Rehoboam — conditional futures over living worlds

**Project positioning:** Rehoboam is the main application; Vivarium is its synthetic world engine. This is a personal research/passion project inspired by the fictional Westworld computer, not a claim to predict or control actual people. Its core question is: *given a precisely specified world and a digital history, how might its possible futures diverge under different assumptions?*

The root local interface is now Rehoboam. The previous browser village, economic lab and cognitive lab remain available as earlier experiments. The new civilization is a single authoritative state and tick loop, combining ecology, persistent agent cognition, families, generations, firms, markets, communities and a conserved monetary ledger. It is a new unified kernel, not the old browser and Python simulations running in lockstep. Earlier visual assets and fixed-array benchmark were preserved; no proprietary interface or game assets copied.

## Run the observatory

From the repository root with Python 3.12:

```sh
python -m pip install -r requirements-core.txt
python -m uvicorn vivarium_core.api:app --host 127.0.0.1 --port 8790
```

Open http://127.0.0.1:8790/ or /rehoboam. Set the founder count, seed, life-cycle epochs, common checkpoint, shock type/intensity and response budget. The observatory renders baseline, disruption and response lines; select a branch, scrub time, play the history, inspect residents and their retained memories, and view actual births, deaths, new companies, communities and trade. The map is an original data visualization of district resource stocks, firm markers, resident status and lineage generation. The original economic dashboard continues at /economy, agent lab at /cognition, and the original village at port 8787. The main application is local-only. The UI exposes only offline matched projections to prevent unnoticed combinations of live-model stochasticity and scenario effects.

## Rehoboam architecture

```mermaid
flowchart TD
    A[Scenario and source state] --> W[Vivarium unified civilization]
    W --> C[Immutable common checkpoint]
    C --> B[Baseline]
    C --> S[Disruption]
    C --> R[Capped response]
    B --> K[Measured trajectories]
    S --> K
    R --> K
    K --> D[Divergence and paired differences]
    K --> E[Seed sensitivity ensemble]
    D --> U[Rehoboam observatory]
    E --> U
    W --> M[Cognition and bounded optional Ollama]
    M --> W
    W --> L[Conserved money and physical goods]
    W --> G[Lineage, firms, communities and trade]
```

### Kernel

Each life-cycle epoch is an abstract model clock, not a real year or a calibrated biological age. Founders, their descendants, companies, communities, districts, public support and outside-sector accounts exist in the same authoritative state.

- **Ecology and needs:** district food, water and timber have finite stocks and carrying capacities, with explicitly recorded regeneration. Residents require food and water; resource scarcity can impair health. Energy, shelter, skills, purchases, foraging, building and aging affect outcomes. An emergency gather policy is bounded by local stock and stamina. All goods and money are integers.
- **Reproduction and generations:** paired residents can mutually propose the family intention. Eligibility requires adult synthetic age, health, energy, shelter, funds, no immediate hunger/thirst and cooldown; population is capped. Both parents fund a child with 12 credits, transfer inherited bounded traits with seeded variation, and contribute a bounded initial skill/knowledge event. New residents receive unique IDs and parent links; adult independence develops over epochs. Death via model health or age settles money and goods to an existing living child or community. The state tracks extinct lineages and parent/child IDs, and inherited firm ownership. The simplified inheritance rules are artificial, not a biological genetics simulation.
- **Economy:** food, water, timber and tool firms employ adults subject to local vacancies and available payroll, produce or purchase stock, sell physical items, exchange between districts and export surplus to a finite outside-sector account. Workshops convert timber to tools, recording both sink and source. Firms may be founded using actual resident capital. Firm labor capacity depends on living district population. There is no debt, credit creation, bankruptcy or strategic pricing equilibrium yet.
- **Communities:** initial local communities and later resident-founded associations have conserved treasuries, membership, dues and bounded aid. Mutual social interactions can establish or join an institution; finite relationship maps track synthetic trust. Teaching, help and chat are resolved only with compatible paired intentions. Peer pairing rotates within a district and periodically prefers familiar peers.
- **Cognition:** bounded memories include real modeled outcomes, peer, goal, action, reward, hunger and hydration. Retrieval uses the existing importance/recency/goal/peer score. Hand-authored primary policies occasionally consult learned contextual action values with seeded exploration; the estimate updates from observed reward. Goals include survival, career, learning and cooperation. Optional local Ollama uses the existing validated Decision provider and enumerates allowed actions (including family/community intentions). Models cannot mint money, bypass eligibility, or perform external actions. Per-epoch and total call caps, explicit fallback and hash-keyed replay preserve auditability. This is adaptive synthetic behavior, not LLM fine-tuning.
- **Accounting:** every debit has a matching credit, and no account or stock may become negative. Total money includes agents, firms, communities, public and outside accounts. Physical conservation for each good is initial stock + recorded sources - recorded sinks = ending stock across residents, firms, communities and ecology. A hash-chained event log records payments and key events. Snapshots include all state, stable IDs, logs, model transcript, and a SHA-256 digest; deterministic resume restores sorted entity iteration. These are integrity controls, not tamper-proof signed records.

### Forecasting / actual inference contract

1. Run one initial state to a common pre-intervention checkpoint.
2. Clone and hash the snapshot. Each branch inherits the same population, memory, firms, communities, capital, inventory and history.
3. Baseline has no shock or support; disruption applies the selected shock without support; response applies the identical shock with bounded public transfers. The public budget exists in every initial state.
4. Drought reduces food and water regeneration by the configured percentage. Trade interruption reduces maximum cross-district wholesale shipment size by the same percentage. Ordinary export, local trade and resource paths remain available. Support pays toward a small cash floor during the active shock only; dues and peer/community aid operate across all arms.
5. Use seeded substreams keyed by epoch, entity and operation to reduce accidental random-state drift. A different number of descendants can still lead to different matched peer sets; no claim of identical counterfactual behavior after intervention.
6. Report population, shortfall count (residents unable to obtain either food or water that epoch), births/deaths, generations, companies, communities, health, prices, trade and social outcomes. The divergence index is the sum of absolute normalized differences from baseline for population, shortfall, mean health, companies and skill, dividing each by max(1, |baseline|). It is a heuristic distance, not a probability or calibrated risk score. “Avoided shortfall epochs” is disruption total minus response total; negative values mean modeled response performed worse.
7. Offline seed ensembles measure nearest-rank-like empirical 10/50/90th order-statistic ranges over configured seeds. These small simulation ranges are not statistical confidence intervals or real-world probabilities. Preserve surprising/negative results rather than hide them.

No real individual data, social ranking, surveillance or decisions about real people. Real-world accuracy would require a meaningful aggregate label, legitimately sourced data, as-of temporal splits, preregistered validation and appropriate baselines; no such accuracy is claimed here.

## Command-line experiments

```sh
python -m vivarium_core.rehoboam_cli forecast rehoboam_examples/scenario.json
python -m vivarium_core.rehoboam_cli ensemble rehoboam_examples/scenario.json --seeds 5
python -m vivarium_core.rehoboam_cli run rehoboam_examples/scenario.json --out runs/rehoboam-world
python -m vivarium_core.rehoboam_cli verify runs/rehoboam-world
python -m vivarium_core.rehoboam_cli run rehoboam_examples/scenario.json --until 8 --out runs/rehoboam-checkpoint
python -m vivarium_core.rehoboam_cli resume runs/rehoboam-checkpoint/snapshot.json --out runs/rehoboam-resumed
python -m vivarium_core.rehoboam_cli forecast rehoboam_examples/life.json --life-save data/world.json
```

The migration imports 11 original synthetic residents and their skill/health/energy/goal categories, legacy IDs/generation metadata, and integer food/water/wood ecology totals. It distributes totals over districts and expands carrying capacities if needed. Monetary balances and firm's initial stock are newly seeded; old memory-event text, ages, locations and family links are not mapped. Source bytes are unchanged. After import the new world owns reproduction, economic and social state together. This is one-way migration, not continuous synchronization with the old game.

Local model experiments are separate from matched projections:

```sh
ollama pull qwen2.5:3b
ollama serve
# separate shell:
python -m vivarium_core.rehoboam_cli run rehoboam_examples/ollama.json --out runs/rehoboam-local
python -m vivarium_core.rehoboam_cli run rehoboam_examples/ollama.json --replay runs/rehoboam-local/transcript.json --out runs/rehoboam-replayed
```

The existing native local Ollama transport is reused; real live inference was not verified in this environment. The new tests validate injected model decisions and replay. Replay fails on missing/mismatched records and does not secretly contact live models. The cognitive world engine has an explicit live model budget, whereas the primary forecast interface remains deterministic offline. The previous 100,000-household benchmark was the simple fixed-array economy, not this dynamic civilization. This implementation caps at 1,024 living residents, 365 epochs, 256 firms, and 128 communities (browser limits 180/96/72/36); it has not been benchmarked at those maximums. The new engine uses Python entity objects to support mutations, not the older fast NumPy path.

## Repository map

| File | Purpose |
|---|---|
| vivarium_core/rehoboam.py | Dynamic authoritative world, cognition, ecology, generations, companies, institutional and trading resolver, fork/forecast |
| vivarium_core/rehoboam_io.py | Migration, archives, verification and ensemble |
| vivarium_core/rehoboam_cli.py | Main CLI, replay, run, forecast, ensemble, import and resume |
| vivarium_core/rehoboam_api.py | Constrained local forecasting API |
| vivarium_core/rehoboam_dashboard.html | Main scenario trajectories, branch/map, time scrubber, identity/lineage and event inspector |
| core_tests/test_rehoboam.py | Ten new tests for evolution, resources, inheritance, archive, paired branches, replay, model-call budget, API and migration |
| rehoboam_examples/ | Reproducible configs, result summaries, matched experiments, five-seed ensemble and exact reference archive |

The API and node syntax were tested. A real browser rendering attempt was blocked because the installed Chromium launcher points to a missing executable; interactive visual layout has not been visually verified. The observatory UI is original and contains no fake screenshots or preloaded invented metrics.

## Roadmap centered on Rehoboam

| Priority | Next milestone | Acceptance criteria |
|---|---|---|
| P0 | Forecast reliability | True checkpoint replay, matched histories and conserved accounts for every branch; expand regression fixtures and outcome definitions. Primitive version implemented. |
| P0 | Unified evolving world | Birth/death, lineage, stocks, companies, communities and trade in one tick loop; run many seeds, add explicit reproduction demographics and institution budgets. Primitive version implemented. |
| P0 | Forecast observability | Branch trajectory, divergence indices, time scrubber, inspection, archive and ensemble. Implemented; browser visual verification pending. |
| P1 | Behavior and institutions | Improve learned state/action policy, heterogeneous prices, vacancy creation, firm exits, workforce budgets, family aid and trade network. Compare to transparent null models. |
| P1 | Scenario planner | Arbitrary future intervention constraints, fixed common checkpoint, alternative policies under equal budgets, interval calibration and sensitivity to parameters, not leaderboard-style single seed. |
| P1 | Live model experiments | Pin installed Ollama weights; evaluate actual token spend, latency, coercion-resistant structured proposals, action validity and outcome differences under matched model-call budgets. |
| P2 | Evidence | Add permitted public aggregate data with source/version, no real-person profiles, rolling-origin forecast baselines and reliability checks. |
| P2 | Infrastructure | Background worker queue, immutable artifacts, cancellation, database metadata, exact state/ledger transitions before speed optimization. |
| P3 | Research frontier | Agent-based macroeconomic calibration, multigenerational culture and skills, larger districts, research collaborations and scientific publication. |

Earlier [core plan](CORE_IMPLEMENTATION.md), [cognition plan](COGNITION_IMPLEMENTATION.md) and [landscape](RESEARCH_LANDSCAPE.md) remain relevant to the Vivarium substrate; Rehoboam is now the primary project direction.

## Reference results (seed 42, 48 founders, 72 abstract epochs)

| Branch | Births | Deaths | Final residents | Max generation | Total shortfall epochs | Companies | Active communities | Trade units |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 60 | 76 | 32 | 5 | 0 | 50 | 14 | 285 |
| Drought | 53 | 76 | 25 | 4 | 107 | 49 | 13 | 454 |
| Drought + response | 45 | 76 | 17 | 5 | 110 | 47 | 10 | 351 |

The finite support rule **increased** the modeled shortfall total by three resident-epochs in this seed. A five-seed run produced avoided-shortfall order-statistic bounds -55 / 22 / 49 (p10/p50/p90 labels), which means the modeled response is sensitive to assumptions and initial variation. It does not consistently improve outcomes; investigate the policy mechanism and compare more seeds before interpreting it. No external policy recommendation follows.

- [Exact reference run](../rehoboam_examples/reference-run.zip) (verified archive).
- [Reference summary](../rehoboam_examples/reference-summary.json), [branch trajectory JSON](../rehoboam_examples/forecast-results.json), [five-seed ensemble](../rehoboam_examples/ensemble-results.json), [legacy village projection](../rehoboam_examples/life-results.json).
- 35 Python tests executed, 34 passed and one optional Mesa skipped. The default 72-epoch interactive API returned a real result with 72 frames per branch; the JavaScript passed syntax checking. Real browser visual QA was not possible because Chromium was missing.
