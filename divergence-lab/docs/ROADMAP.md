# Research and engineering backlog

**Project-direction update (2026-12-20):** Rehoboam is now the primary application and Vivarium its synthetic world engine. See the [Rehoboam architecture, executed experiments and current roadmap](../../docs/REHOBOAM_IMPLEMENTATION.md). The earlier modules, experiments and collaboration research below remain available as the substrate and historical context. The repository remains private; the updated public-facing draft is in the new Rehoboam documentation.

**Cognition update (2026-12-19):** [Cognitive society implementation and next engineering milestones](../../docs/COGNITION_IMPLEMENTATION.md) now covers the first bounded local Ollama policy, persistent synthetic memory/goal/learning state, social interactions and one-way import of resident traits. The validated reference experiments are offline and live-model inference remains pending.

**Implementation update (2026-12-19):** the first executable roadmap increment is now in the independent Python [Vivarium Core](../../docs/CORE_IMPLEMENTATION.md). Follow that document for completed work, tested evidence, current limitations and next engineering tasks; this document preserves the original roadmap and Divergence Lab reference fixtures.

These are proposed releases. The current version is the local simulation and classifier described in the README.

## Week 1 · Publish a reproducible experiment

- Import this directory as a separate project. Run `node --test`, rebuild and compare the checked-in HTML. Verify the real browser at 390, 768 and 1440 px, including keyboard controls, download and mobile chart readability.
- Preserve inputs, model weights, SHA-256 checksums, code revision and run IDs. Add a writer that refuses to overwrite an existing experiment directory.
- Add a second reference case with zero spillover. Explain one surprising outcome through the household ledger.

## Weeks 2–3 · Give households choices and firms accounts

- Add firm records with customer catchment, payroll cash, reserve target and vacancies. Move purchases into firms and pay wages from them. Add an explicit outside sector and a transfer budget. Reconcile the full system to the credit each tick.
- Add a simple finite state machine for suspended work, search, training and re-employment. Use a lagged memory of rejected applications and expected wages, plus a recovery rule. Freeze observations before proposing actions. Resolve oversubscribed vacancies once in deterministic order with a seeded tie-break.
- Require two agents competing for one job to yield one match. Ensure balances, vacancies and total cohort counts reconcile after every run.

## Weeks 4–5 · Build replay and a second shock

- Extract initialize, observe, propose, resolve, commit and measure interfaces. Snapshot all mutable state at day 14. Resume and compare tail checksums with uninterrupted execution.
- Implement higher transport costs as a named scenario with its own version and parameters. Preserve the unchanged first-scenario fixtures.
- Compare responses under the same cap, flag underfunded proposals and report worst-district effects as well as pooled benefit.

## Weeks 6–8 · Collect evidence separately

- Build an as-of dataset with source, reference period, release timestamp, geography, units, sampling uncertainty, revision and checksum. Begin with a public aggregate series that has a matching label and enough history.
- Use rolling forecast origins with a horizon gap. Fit only to what existed at each origin. Reserve the most recent block for final testing. If comparable history is short, keep a descriptive dashboard and accumulate observations.
- Compare a mean, persistence, seasonal baseline and regularized model. Record errors, reliability bins and performance by period. A simulation is not validated by forecasting a different target.

## Weeks 9–12 · Scale only on measured demand

- Move batches to a worker, add typed arrays and test 2,400, 10,000 and 100,000 households. Measure peak memory, runtime percentiles, checksums and cancellation latency. Grow by independent seeds before splitting one city across workers.
- For a shared service, add FastAPI, Postgres metadata, immutable output files and a worker queue with an idempotent job key. Keep the existing engine authoritative until a faster port matches the fixtures.
- Test a language-model policy on a small synthetic cohort. Restrict its output to enumerated actions, reject impossible actions and cache accepted decisions for replay. Upgrade only if it improves a held-out behavioural target against the rule-based model.

## Integration with a larger life simulator

Build a one-way adapter first. Translate a saved world's anonymous sector counts and district resources to a versioned initialization manifest. Record the source revision and unit conversion. Clone it for each branch, run forward, then return district-level deltas. Do not mutate the source world. Only add bidirectional changes after verifying deterministic replay, tick alignment and resource accounting.

## Reading map

- [MiroFish](https://github.com/666ghj/MiroFish) for turning a seed scenario into a simulation and a report.
- [Mesa](https://github.com/mesa/mesa) for general Python agent models.
- [BAM Engine](https://github.com/kganitis/bam-engine) for explicit firms, households and banks.
- [Concordia](https://github.com/google-deepmind/concordia) for separating proposed actions from world resolution.
- [Generative Agents](https://github.com/joonspk-research/generative_agents) for a memory-stream reference.
- [Forecasting with rolling origins](https://otexts.com/fpp3/tscv.html) and [probability calibration](https://scikit-learn.org/stable/modules/calibration.html) for evaluation.

No source code from these projects is bundled.
