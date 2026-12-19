# Vivarium — research landscape and engineering decisions

**Project-direction update (2026-12-20):** Rehoboam is now the primary application and Vivarium its synthetic world engine. See the [Rehoboam architecture, executed experiments and current roadmap](REHOBOAM_IMPLEMENTATION.md). The earlier modules, experiments and collaboration research below remain available as the substrate and historical context. The repository remains private; the updated public-facing draft is in the new Rehoboam documentation.

Last checked: 2026-12-19. This is an implementation and collaboration shortlist, not a claim that these projects validate Vivarium's forecasts. External repositories are references, not vendored dependencies.

## Research thesis

Vivarium is a reproducible artificial society in which agents act under environmental constraints, resources are conserved where appropriate, agents accumulate memory and skills, and alternative interventions are evaluated against a shared seeded baseline. The long-term aim is calibrated, uncertainty-aware aggregate forecasting. The present system is a synthetic experimental lab, not a digital twin of Earth or a system that can predict an individual person's future.

Two complementary experiments belong in the same project:

- **Life and emergence:** Can persistent objectives, memory, changing resources and interactions produce observable adaptation, specialization and cooperation?
- **Counterfactual laboratory:** Given an explicit economic shock, what differs between matched baseline and intervention runs? How sensitive are results to assumptions and stochastic variation?

Do not conflate visual realism, conversational fluency, agent count and empirical predictive validity.

## 15 open-source / publicly available code references

The licenses below are the upstream self-described licenses where noted; check the actual LICENSE, dependencies, datasets and model licenses at the pinned commit before reusing anything. A public repository alone is not permission to copy its code. Keep AGPL components out of a differently licensed release until compatibility is reviewed; a process boundary alone is not a licensing exemption.

| Project / repository | What it overlaps with | What to inspect / build in Vivarium |
|---|---|---|
| [MiroFish](https://github.com/666ghj/MiroFish) (AGPL-3.0) | Scenario-driven social simulation grounded in a knowledge graph and agent profiles; reports | Compare scenario ingestion and evidence-linked reports; implement our own adapter to turn a structured synthetic shock into a reproducible scenario. Do not assume outcomes are forecasts. |
| [Generative Agents](https://github.com/joonspk-research/generative_agents) | The Stanford small-town memory, reflection and planning research prototype | Memory retrieval ablation, importance/recency baseline, daily planning; inspect the [paper](https://arxiv.org/abs/2304.03442). No reuse of their town art. |
| [Stanford GenAgents](https://github.com/StanfordHCI/genagents) (MIT) | Simulated responses to social science instruments; 1,000-person research project | Learn evaluation methodology and subject-level held-out evaluation. Do not import private interview material. |
| [Google DeepMind Concordia](https://github.com/google-deepmind/concordia) (Apache-2.0) | Composable agents plus a separate game-master/environment resolution layer | Design a world-authoritative action resolver with deterministic conflict resolution, and check the [research](https://deepmind.google/research/publications/64717/). |
| [CAMEL OASIS](https://github.com/camel-ai/oasis) (Apache-2.0) | Scalable social-media/network simulation | Build a bounded communication adapter for aggregate rumor or information diffusion. Upstream reported scale is not an apples-to-apples speed claim. |
| [AgentSociety](https://github.com/tsinghua-fib-lab/AgentSociety) (Apache-2.0) | Large multi-agent social science and urban scenarios | Study environmental/agent separation, interaction logs and reproducible social experiments. Benchmark the same scenario with the same model/call budget. |
| [Mesa](https://github.com/mesa/mesa) | General Python agent-based modeling | Write a minimal Mesa reference example for one resource shock, compare state transitions, event order and seed reproducibility with our engine. |
| [Mesa-Geo](https://github.com/mesa/mesa-geo) | Geospatial agent-based modeling | Add synthetic geospatial movement and travel costs only after the grid experiment passes tests. |
| [BAM Engine](https://github.com/kganitis/bam-engine) (MIT) | Vectorized bottom-up macroeconomic simulation with firms, households and banks | Reference accounting, labor matches, wage shocks, firm budgets and explicit credit constraints. Build a conservation ledger. [Citation and authorship](https://bamengine.org/cite/). |
| [AgentTorch](https://github.com/AgentTorch/AgentTorch) (AGPL-3.0) | Tensorized population modeling and differentiable simulation | Compare vectorized state update and calibration; benchmark 2.4k / 10k / 100k agents with the same model and output. See [lab documentation](https://lpm.media.mit.edu/docs/). |
| [JaxLife](https://github.com/luchris429/JaxLife) | Artificial life, learning and open-ended adaptation | Benchmark nutrient cycles, survival and skill acquisition. Compare learned and rule-based agents. [Paper](https://arxiv.org/abs/2409.00853). Verify reuse permissions. |
| [Sakana AI ASAL](https://github.com/SakanaAI/asal) | Automated discovery of artificial-life systems | Develop novelty/diversity metrics and search over resource ecology parameters, rather than hard-coding desirable stories. [Paper and examples](https://pub.sakana.ai/asal/). |
| [Neural MMO](https://github.com/NeuralMMO/environment) (MIT) | Multi-agent reinforcement-learning games | Compare population policies under resource scarcity; evaluate survival, diversity and specialization separately. |
| [AI Town](https://github.com/a16z-infra/ai-town) (MIT) | Persistent interactive LLM character world, transactional backend and memory | Study model-provider and UI/event transport separation. Build original geometric characters and terrain; no asset copying. |
| [MATSim](https://github.com/matsim-org/matsim-libs) | Agent-based mobility and transportation | Later-stage urban mobility calibration; do not require a real road network in v0. Alternative: [CityFlow](https://github.com/cityflow-project/CityFlow) for traffic-specific experiments. |

Companion references: [Mesa examples](https://github.com/mesa/mesa-examples), [AgentTorch documentation](https://lpm.media.mit.edu/docs/), [Concordia paper](https://deepmind.google/research/publications/64717/). Pin upstream revisions in an experiments manifest when a comparison is actually performed.

## Organizations and research teams

| Team / company | Relevance | Specific collaboration angle |
|---|---|---|
| [MiroFish / BaiFu](https://github.com/666ghj) | Closest adjacent scenario-oriented open project | Interoperable scenario schema and one shared synthetic evaluation fixture |
| [CAMEL-AI](https://www.camel-ai.org/about) | Agent infrastructure and OASIS | Test message diffusion with bounded model calls and reproducible seeds |
| [Stanford HCI / GenAgents](https://github.com/StanfordHCI/genagents) and [Simile](https://www.simile.com/) | Generative agent behavior evaluation and commercial human-response simulation | Ask which aggregate and held-out behavioral tests are credible; respect private data and proprietary code |
| [DeepMind Concordia](https://github.com/google-deepmind/concordia) | Separation of agent intentions and world adjudication | Contribute a small world-resolution fixture, if accepted |
| [Tsinghua FIB Lab](https://github.com/tsinghua-fib-lab) | Social and urban agent-based simulation | Common scenario schema and urban validation ideas |
| [MIT AgentTorch](https://github.com/AgentTorch/AgentTorch) | Efficient population modeling | Matched benchmark and calibration methodology |
| [Sakana AI / ASAL](https://pub.sakana.ai/asal/) | Artificial-life research | Novelty and emergent behavior measurement |
| [Aaru](https://getaaru.com/) | Commercial simulated population responses | Request general validation protocol or a scoped nonconfidential research conversation, not private source or data |
| [AnyLogic](https://www.anylogic.com/use-of-simulation/agent-based-modeling/) | Commercial simulation and established ABM workflows | Compare a transparent toy benchmark and calibration practices |
| [CSTEP](https://cstep.in/) | Indian science and public-policy research organization; potential domain partner | Choose one aggregate policy outcome and appropriate accessible data, not individual prediction |
| [Metaculus](https://www.metaculus.com/api/) | Probabilistic forecasting and proper scoring workflows | Ask about licensed evaluation access. The API terms require written permission for relevant AI/ML uses; do not collect or use data for those purposes without it. |

These are potential contacts, not confirmed partners. Company product claims are not independent validation of Vivarium or their products.

## Architecture direction and integration boundary

```mermaid
flowchart LR
    S[Scenario + seed] --> W[World kernel]
    W --> O[Agent observations]
    O --> P[Rule, RL or LLM policy]
    P --> A[Typed action proposals]
    A --> R[World-authoritative resolver]
    R --> W
    W --> L[Immutable experiment events / ledger]
    L --> B[Branch runner + evaluation]
    B --> U[Uncertainty and dashboard]
```

- Kernel owns clocks, terrain, resource quantities, employment, assets, transfers and validation. The model may propose actions; it never writes authoritative state.
- Cheap rule-based policies execute most actions; models are optional for sparse decisions. Throttle calls, validate structured responses, record provider/model/version/temperature, and use deterministic fallback on failure. Cache explicitly and record cache provenance.
- World snapshots plus event logs support branch replay. Paired branches share initial conditions and common random numbers where feasible, with separate recorded random streams.
- Keep model inference, reproducible fast simulation and visualization independently runnable. Add multiprocessing/vectorization only after correctness.
- Build auditable calibration on aggregate, legally accessible data. Separate fitting, evaluation, temporal holdout and distribution-shift tests. Never use synthetic-only performance as evidence of real-world accuracy.

## First engineering experiments

| Order | Experiment | Acceptance criterion (target, not current result) |
|---|---|---|
| 1 | Deterministic economic kernel, inspired by BAM/Mesa | Same snapshot + seed reproduces outcome; no invalid balances, double-spending or duplicate jobs; ledger reconciles |
| 2 | Action resolver, inspired by Concordia | Two agents compete for one resource/job; exactly one succeeds; all decisions have reason codes |
| 3 | Memory/goal ablation, inspired by Generative Agents | Three policies (no memory, short-term, reflection) evaluated with equal resource/model-call budgets over at least 20 seeds; report distribution, not a cherry-picked trajectory |
| 4 | Artificial-life evaluation, inspired by JaxLife/ASAL/Neural MMO | Track population, skill diversity, ecological stress, resource replenishment, cooperation proxies and survival; compare null policy |
| 5 | Vectorized population study, inspired by AgentTorch | Record wall clock, peak RAM, calls and cost per simulated day at 2.4k, 10k and 100k; document limitations and failure boundaries |
| 6 | Communication and social experiment, inspired by OASIS/MiroFish | Explicit network topology, synthetic messages and controlled intervention; compare message reach against a non-LLM diffusion baseline |
| 7 | External evaluation | Pre-register outcome, horizon, train/holdout split, baseline, Brier/MAE as appropriate and uncertainty calibration. Only use permitted aggregate datasets; publish failure cases |

See [outreach plan](OUTREACH_PLAN.md), [tracked contacts](OUTREACH_TRACKER.csv), [project brief](PROJECT_BRIEF.md), and the [existing 12-week roadmap](../divergence-lab/docs/ROADMAP.md).
