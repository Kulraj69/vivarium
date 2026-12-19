# Vivarium cognition phase — living agents inside the counterfactual economy

**Project-direction update (2026-12-20):** Rehoboam is now the primary application and Vivarium its synthetic world engine. See the [Rehoboam architecture, executed experiments and current roadmap](REHOBOAM_IMPLEMENTATION.md). The earlier modules, experiments and collaboration research below remain available as the substrate and historical context. The repository remains private; the updated public-facing draft is in the new Rehoboam documentation.

This increment connects two parts of Vivarium without pretending they are already a global digital twin. The original browser village remains the visual artificial-life simulator, Core 0.2 remains the fast synthetic economic kernel, and CognitiveWorld subclasses that kernel. A one-way import carries original synthetic residents' IDs, skill and goal categories and coarse memory event counts into the economic model. It does not synchronize the two engines in real time, reuse the original map coordinates, or transfer original food/wood into monetary credits.

## Quick start

From the repository root with Python 3.12:

```sh
python -m pip install -r requirements-core.txt
python -m unittest discover -s core_tests -v
python -m uvicorn vivarium_core.api:app --host 127.0.0.1 --port 8790
```

Open http://127.0.0.1:8790/cognition (Agent lab). Select an agent in the inspector or click a node in the network. Run offline or explicitly select **Use local Ollama**. The app presents goals, money, skills, memories, learned values, trust edges, actual social events and model attempt/success counts. The normal economic observatory is still at http://127.0.0.1:8790/. The original village is still launched by python server.py on port 8787.

### Ollama

Install Ollama from https://ollama.com/download, then download an actual local model. The default illustrative model is qwen2.5:3b; substitute a model installed on your hardware.

```sh
ollama pull qwen2.5:3b
ollama serve
```

If the app already runs the Ollama server, the second command is unnecessary. In another terminal:

```sh
python -m vivarium_core.cognition_cli run cognition_examples/town.json --cognition cognition_examples/ollama.json --out runs/cognition-ollama
python -m vivarium_core.cognition_cli verify runs/cognition-ollama
```

The transport uses the native [Ollama chat endpoint](https://docs.ollama.com/api/chat) and [JSON-schema structured outputs](https://docs.ollama.com/capabilities/structured-outputs). It uses fixed HTTP loopback, no redirects, no proxy, no keys, and no tool calls. Only synthetic observations are sent. Install local weights (do not configure a local proxy to a cloud model). Temperature zero and deterministic sampling seeds are requested but do not guarantee repeatable fresh LLM inference across hardware or versions. Replay uses recorded decisions instead.

The current runtime has no Ollama daemon or weights. Two attempted real loopback requests were refused and correctly used deterministic fallbacks. Unit tests inject a fake response transport to check request construction, output parsing, invalid action rejection, call budgets and exact replay. The run archive below is explicitly offline. No live language-model generation was claimed or substituted with the fixture.

### Offline, reproducible, and paired experiments

```sh
python -m vivarium_core.cognition_cli run cognition_examples/town.json --cognition cognition_examples/offline.json --out runs/cognition-offline
python -m vivarium_core.cognition_cli verify runs/cognition-offline
python -m vivarium_core.cognition_cli branches cognition_examples/town.json --cognition cognition_examples/offline.json > paired-cognition.json
```

Checkpoint and continue offline, or record a full live run and replay it with its transcript:

```sh
python -m vivarium_core.cognition_cli run cognition_examples/town.json --cognition cognition_examples/offline.json --until 10 --out runs/checkpoint
python -m vivarium_core.cognition_cli resume runs/checkpoint/snapshot.json --out runs/resumed
python -m vivarium_core.cognition_cli run cognition_examples/town.json --cognition cognition_examples/ollama.json --replay runs/cognition-ollama/transcript.json --out runs/replayed
```

For live-mode snapshots, resume with --replay pointing to a compatible recorded tail, or explicitly with --live for fresh calls and a possibly different tail. A missing/mismatched replay entry fails; there is no implicit live inference on replay. A transcript is keyed by day and agent and includes the observation hash and validated decision or fallback, sampling seed, configured model ID and reported token counts where available. The model ID is recorded, not a model weights digest. Live LLM branches are not claimed paired/deterministic; the branches command currently uses offline policies only.

### Import the original life simulator

```sh
python -m vivarium_core.cognition_cli import-life cognition_examples/life-import.json --cognition cognition_examples/offline.json --life-save data/world.json --out runs/life-cognition
```

The checked-in life save contains 11 synthetic residents. The adapter imports one resident to one household in a single district. Its configuration must match resident count. It maps the max legacy integer skill divided by four, capped at 20, initial goal categories and recognized memory-event type counts. It preserves source IDs and hash in provenance, but not names, raw texts, personal data or coordinates. Existing source save is never mutated. The original resources/health/births cannot yet interact with this economy. This is a real one-way bridge, with an explicitly uncalibrated mapping, not continuous bidirectional synchronization.

## Engineering architecture

```mermaid
flowchart TD
    L[Original life save] --> B[Optional one-way typed import]
    B --> W[Economy and world state]
    W --> O[Frozen observations and district peer pairing]
    M[Bounded episodic memory] --> R[Importance, recency, goal, peer retrieval]
    R --> O
    Q[Goal state and learned action values] --> O
    O --> P[Seeded adaptive policy]
    O --> G[Budgeted local Ollama]
    G --> V[Strict enum/schema validation and transcript]
    V --> P
    P --> J[Authoritative job resolver]
    J --> S[Wages and capped support]
    S --> T[Mutual social intent resolver]
    T --> F[Food market and conserved ledger]
    F --> Y[Measure real simulated outcome]
    Y --> M
    Y --> Q
    Y --> W
    Y --> A[Snapshot and inspector reports]
```

### Agent data model and cognitive loop

Each resident has economic attributes (job, credits, district, skills), a persistent synthetic cooperation trait, a current goal and goal age, a bounded episodic memory, per-context learned economic/social action values, a bounded relationship map and cumulative reward.

- Goals are survive, career, learn and cooperate. Needs and previous rejects influence suggested goals. A validated model can choose another enumerated goal; changes/age are tracked. Goals are not generated as arbitrary executable instructions.
- Memory retains up to 40 recent outcome records by default. Each stores the actual chosen action, observed food access, job match, skill change, received/given credits, social result, reward, model/fallback provenance and peer message when an interaction succeeds. The retrieval score is weighted importance + goal and peer relevance + bounded recency. Five records feed the next observation.
- Context is employed, unemployed or low cash. Offline action selection combines hand-authored action priors, learned action estimates and seeded exploration. Integer learning update Q := floor((3Q + 100 * reward)/4). Food access, job match, skill gain and social outcome determine reward; repeated rejected searches lose reward. Social action values are separately updated. This is contextual reward learning, not neural-network fine-tuning or general-purpose self-improvement.
- Day-level peer matches are deterministic within a district, with at most one peer per day; no unrestricted model-selected recipients. A voluntary chat requires mutual chat. Teaching requires teach + learn and a skill gap of at least two; the learner receives one skill point, capped at 20. Help requires offer + request; it transfers up to 20 credits toward the recipient's food cost, and the donor retains two meals' cash. The authoritative ledger debits and credits exactly the same amount. Mutual interactions increase bounded synthetic trust; relation storage is capped and older edges may be evicted. Peer messages are untrusted memory data, never model instructions.
- Model output is exactly a goal, allowed labor action, allowed social intention, reason and bounded message. Model-selected employment never directly changes a job, cash, skill or resource. The same world resolver adjudicates it. No execution of generated text. Agents already employed can only work in this model because the existing economy pays them while assigned to a job.
- Model calls are budgeted per day and in total, selected round-robin, include failed calls, and are synchronous. Rejected JSON, invalid enums, connection failures and timeouts fall back to the seeded policy. The interactive API is limited to 80 households, 30 days, 24 total calls and a 20-second per-call socket timeout; the CLI cognitive limit is 512 households and 120 days. A fresh live run may be slow depending on model/hardware. Neither a 100k cognitive population nor a 100k LLM workload has been benchmarked.

### Implemented modules

| Path | Responsibility |
|---|---|
| vivarium_core/cognition.py | CognitiveWorld, memory ranking, goal evolution, contextual value learning, deterministic social matching and outcome accounting |
| vivarium_core/cognition_provider.py | Structured Ollama adapter, validated Decision, strict transcript replay |
| vivarium_core/cognition_io.py | Run archive/verification, life-save bridge, offline counterfactual branches |
| vivarium_core/cognition_cli.py | CLI run/resume/replay/verify/branches/import-life |
| vivarium_core/cognition_api.py | Local FastAPI route and interactive budget constraints |
| vivarium_core/cognition_dashboard.html | Network, selected-agent inspection, actual social events, model metrics and export |
| core_tests/test_cognition.py | Memory, learning, conservation, mutual interactions, replay, model response contract, local request guard and life import |
| cognition_examples/ | Configurations, offline archives, actual failed-provider check, reference summaries and matched branches |

The original engine changed only by an extension hook before market purchases; its no-op implementation leaves prior fixtures unchanged. The API adds a cognition page and routes sharing the existing run semaphore. No original browser village assets were replaced.

## Executed results

- [Offline reference](../cognition_examples/offline-reference.zip) and [summary](../cognition_examples/offline-summary.json): 36 households, 21 days, 342 resolved social events (143 chats, 101 teaching events, 98 help transfers), 36 unmatched pairs, 1,764 peer credits transferred, 111 goal changes, 144 agent-days with a skill gain. No LLM calls.
- [Imported life save reference](../cognition_examples/life-reference.zip) and [summary](../cognition_examples/life-summary.json): 11 original residents imported, 21 days, 95 resolved social interactions, 24 goal changes, 63 agent-days with skill gains. No LLM calls.
- [Matched cognitive branches](../cognition_examples/paired-branches.json): baseline, wage shock and capped response, same seeds and pre-shock histories; 18 avoided household-days of food shortfall under the modeled response. This is a model output, not real policy evidence.
- [Actual local-provider connectivity check](../cognition_examples/local-provider-check.json): two attempted calls, zero model responses accepted, two safe fallbacks because no local model daemon was available.
- 25 Python tests executed across Core and cognition: 24 passed, one Mesa test skipped due to absent optional dependency. New dashboard JavaScript syntax and FastAPI endpoints checked; interactive layout was not manually browser-tested. Recorded modeled responses are test fixtures, not live LLM outputs.

## Next engineering milestones

1. **Live Ollama validation:** install/pin local weights, verify the schema under actual models, record prompt/completion tokens, failure rates, p50/p95 latency, action distribution, and exact transcript replay. Compare multiple seeds with matched call budgets to the offline policy.
2. **Persistence and synchronization:** add an explicit event schema between the original life world and the economy, units/scale mapping, tick alignment, bidirectional conflict handling, and snapshot migrations. Include old health, food inventory, land, births/deaths and family relations only after dual-engine invariants are defined.
3. **Richer cognition:** add retrieval embeddings with local optional models and deterministic fallback, structured long-term memory summaries, multi-day goal plans and verified multi-step actions. Evaluate replacement of recent-only eviction with importance-aware retention. Reward learning remains separate from language model weights.
4. **Social structure:** dynamic persistent peer selection/trust, network communities, organizations, firms managed by agents, and decentralized exchange. Measure baseline versus memory/learning/social ablations across preregistered seeds.
5. **Counterfactuals:** support branching a cognitive checkpoint with a verified common prefix and recorded accepted decisions; allow independent live branches only with explicit budgets and provenance, account for model stochasticity. Do not interpret model-generated social behavior as observed human behavior.
6. **Infrastructure:** process workers, bounded job queue, cancellation, auth/quotas if exposed, immutable artifacts and per-agent persistent state. Run offline core at scale with sparse cognition, not one LLM invocation per resident per tick.
7. **Empirical evidence:** choose a permitted aggregate dataset, define and preregister the same target and horizon, temporal holdout validation, baselines, sensitivity and calibration. The fictional Rehoboam concept remains inspiration, not a capability claim.

See [prior implementation roadmap](CORE_IMPLEMENTATION.md), [original blueprint and roadmap](../divergence-lab/docs/ROADMAP.md), and [research landscape](RESEARCH_LANDSCAPE.md).
