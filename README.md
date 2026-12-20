# Vivarium

A synthetic world engine for counterfactual experiments. Simulate a small civilisation, branch one shared history, apply an intervention, and measure how far the outcomes diverge.

Three layers live here: a NumPy economy kernel with verified snapshots and exact replay (`vivarium_core/`), a browser observatory and CLI on top of it, and a standalone JavaScript divergence lab (`divergence-lab/`). Agents can run on rule-based policies or on a local model through Ollama. Every world here is synthetic: no real people, no personal data, and no claim to predict a real society.

---

# Rehoboam — future observatory

**A personal passion project exploring alternate futures of synthetic civilizations.** Inspired by the fictional Rehoboam computer in Westworld, this research sandbox maintains a transparent artificial world, branches a shared historical state, simulates interventions and measures how outcomes diverge. Vivarium is the world engine underneath Rehoboam, not a separate primary product. This does not predict or control real people.

## Start Rehoboam

```sh
python -m pip install -r requirements-core.txt
python -m uvicorn vivarium_core.api:app --host 127.0.0.1 --port 8790
```

Open [Rehoboam](http://127.0.0.1:8790/). Start with one question. When a drought hits the same civilization, does cash or a delivery of scarce goods prevent more missed meals and water shortages?

The observatory opens with a saved comparison. Scrub through 72 epochs, inspect a single draw, or compare the range across all five. Change the event, severity, budget or seed and run a new experiment locally. The [world inspector](http://127.0.0.1:8790/world) still lets you explore individual residents, families, companies, communities and the original three branches.

**First result.** Under the example assumptions, deliveries prevented a median of 45 resident-epochs of shortage across five matched comparisons with no aid. Cash resulted in a median of three extra resident-epochs of shortage. These five runs vary only peer and labor order. [Read the methods, assumptions and reproduction steps](docs/REHOBOAM_COMPARISON.md).

## Main project resources

- [Rehoboam implementation, architecture, experiments, and centered roadmap](docs/REHOBOAM_IMPLEMENTATION.md)
- [Main simulation / counterfactual engine](vivarium_core/rehoboam.py)
- [Rehoboam observatory](vivarium_core/projection.html) · [Paired simulations](vivarium_core/projections.py) · [World inspector](vivarium_core/rehoboam_dashboard.html)
- [Forecasts, five-seed ensemble, summary and reference archive](rehoboam_examples/)
- [Rehoboam CLI](vivarium_core/rehoboam_cli.py) · [Tests](core_tests/test_rehoboam.py)
- [Passion-project X/blog draft (not published)](docs/REHOBOAM_BUILD_IN_PUBLIC.md)

## Unified world

One authoritative state and epoch clock now combine finite ecology, residents' health, shelter and resources, persistent cognition and optional local Ollama proposals, reproduction, parent/child lineage, inheritance, mortality and estates, autonomous company founding, labor, goods production and trading, community membership and treasuries. The legacy original life save can be migrated one-way into this new world. The old village and Python benchmark do not update each other continuously; the unified kernel owns the new experiments instead.

The original single 48-founder, 72-epoch offline reference run reached generation 5. Its modeled response had three more cumulative resident-epoch shortfalls than the matched disruption world. A small five-seed ensemble showed both favorable and adverse modeled response results. These experiments are synthetic, not forecasts of actual human societies. Real local Ollama inference and full browser visual QA remain pending. The previous CPU benchmark of 100,000 households is for the much simpler economic kernel, not this dynamic population.

## Earlier Vivarium experiments (research substrate)

The following historical instructions and docs describe the original visual village and separate prototype engines. They are retained for reproducibility. The economic lab is now at http://127.0.0.1:8790/economy and the cognitive lab at /cognition; the legacy village still runs on port 8787.

A small artificial-life experiment for one settlement. All code and assets are included. The built-in simulation works offline.

## Run locally

1. Unzip the archive and open a terminal in the folder containing server.py.
2. Run `python3 server.py` with Python 3.9 or newer. It uses only the standard library.
3. Open [Vivarium on this computer](http://127.0.0.1:8787). Stop the server with Ctrl+C.

### Ollama

Start Ollama on the same computer. Use an installed model from `ollama list`. For example, if you want to use llama3.2 and have space to download it, run `ollama pull llama3.2`. Open Built-in AI in Vivarium, select Ollama, enter the exact model name and click Test and connect. The local bridge uses the [Ollama chat API](https://docs.ollama.com/api/chat) at 127.0.0.1 on port 11434 with structured output. No changes to Ollama's allowed origins are needed.

### OpenAI-compatible provider

Set VIVARIUM_API_URL to your full chat completions endpoint before starting the server. Use HTTPS for a remote provider. If the provider requires a token, set VIVARIUM_API_KEY in the server's environment. For example, in Bash or zsh on macOS or Linux, after stopping any running server, run the following commands.

```sh
export VIVARIUM_API_URL='https://api.openai.com/v1/chat/completions'
printf 'API key (hidden) '
read -rs VIVARIUM_API_KEY
export VIVARIUM_API_KEY
echo
python3 server.py
```

Select OpenAI-compatible API and enter a chat model available from that provider. The model must support system and user messages, max_tokens and JSON responses. Keep keys outside the source files. Only use a provider you trust with agent names and simulation state. Requests may incur charges.

Each request sends an agent's goal, recent memories, resources, needs, skills and available actions. A valid response suggests one action for that agent's next decision. Hunger and exhaustion can override it. The simulation continues between requests. The app rotates through agents, waiting at least eight seconds between requests. A test call counts against the selected session budget. Errors or an exhausted budget return control to the built-in policy. A reload requires reconnecting. The provider does not train or fine-tune a model here.

## Explore

- The default world begins at 09:20 on day one, after 112 five-minute simulation ticks with seed 42. Start a new world for a midnight start. World data autosaves in this browser. Keep one running tab per save. The simulation pauses in a background tab or an open dialog.
- Use the Earth menu to rotate the globe and choose a new region. Six presets affect season offset, growth and rainfall. The Earth silhouette is geographic. Two connected districts illustrate every region. It simulates one settlement at a time with up to 24 residents.
- Click a resident to see its goal, activity, energy, fullness, recent memories, skill points, action scores and learning partners. Adjust a goal or locate the resident. Agent names and landmarks can be toggled in Layers.
- Open Insights and select Experiment. Each three-day forecast advances two copies of the same state with built-in decisions. One receives the selected change. Both copies begin with the same random seed, but actions can diverge and consume random draws in a different order. This is a sandbox, not a prediction of actual ecology.
- Use Settings to export or restore JSON. To transfer a hosted world to the local edition, export on the hosted site and import locally. Insights exports daily observations and current values as CSV. The last 366 daily records, 400 events and 36 memories per living resident are retained.

## Learning and evolution

The built-in policy combines survival rules with contextual action values. Each agent updates estimated rewards for actions under mild, wet, dry and cold conditions. It favors its current goal, tries alternatives, avoids depleted supplies and responds to low stocks. Successful actions improve skills. More experience and shared knowledge increase yields. The mentor action transfers a skill to a peer. All residents share resources and can exchange lessons across the settlement.

Every third day, sufficient shelter, food and adult health permit a birth. A parent is sampled from the higher-performing half of eligible residents. The descendant receives a fraction of the parent's skills, a perturbed exploration rate and often the same goal. Life spans are deliberately compressed to 24–41 simulated days.

## Source and tests

- dist/engine.js contains state updates, learning, life cycles, movement paths and experiments.
- dist/app.js contains the controls, persistence, charts and model scheduling.
- dist/map.js and dist/pixels.js render the environment, globe and residents.
- server.py provides the optional loopback model bridge and the static files.
- Run `node test.cjs` with Node 18+ for deterministic runs, save continuity, agent decisions, six 120-day simulations and a drought comparison. Run `python3 -B -m unittest -v` to test both adapters with mock responses. Live models are optional.
- See dist/licenses.txt for third-party notices.

## Resources update

Open Resources to manage supplies and build permanent improvements. Agents automatically seek low stocks and can craft tools and remedies. Manual crafting spends the same materials. Residents consume two water each morning, or three during drought. An unmet water requirement costs each resident 15 health. The well and rain refill the supply before consumption. Irrigation depends on available water. Older saves receive starter supplies and zeroes for unavailable historical resource measurements. The CSV includes these new resources.

## Expanded world

Click the Village / Mill switch to change districts. Both areas run at the same time. The counters show current residents on each side. The East pass links the districts. Click Locate on a resident to follow them across the pass. The additional travel time is offset by a 0.35 bonus to the yield multiplier at eastern sites. New worlds support 2–20 starting agents and a population of 24.

Run `node simulate.cjs` to recreate the included demonstration data with 14 agents and seed 42. The data folder includes a complete event stream in events.jsonl, history.csv and a world.json save to import through Settings. These are simulated data. For your own live session, use Export save and Export CSV.

## Living Systems

The default renderer now draws topographic terrain, wireframe structures, geometric bots and animated paths from the current task. The Village and Mill maps share a persistent world. The previous pixel backgrounds are preserved in GitHub for reference and excluded from the new runtime ZIP. This visual update leaves simulation behavior and old saves intact.

## Divergence Lab

Explore [Divergence Lab](divergence-lab/README.md), an independent synthetic city experiment with paired counterfactual runs, a local browser console, and a synthetic early-warning classifier. Open `divergence-lab/index.html` or run `cd divergence-lab && node --test`. The two engines are separate. No real-world predictive accuracy is claimed.

## Research and collaboration

- [Engineering blueprint (PDF)](divergence-lab/docs/Vivarium_Blueprint.pdf) — full design and visual blueprint.
- [Research landscape](docs/RESEARCH_LANDSCAPE.md) — 15 code references, teams, architecture decisions and experiment priorities.
- [Project brief](docs/PROJECT_BRIEF.md) — current implementation, research thesis, proposed evaluation and limitations.
- [30-day outreach plan](docs/OUTREACH_PLAN.md) — prioritized collaborators, professional contact sources and tailored draft messages.
- [Outreach tracker](docs/OUTREACH_TRACKER.csv) — 18 potential contacts, proposed asks and preparation; no outreach sent.
- [Divergence Lab model](divergence-lab/docs/MODEL.md) and [12-week roadmap](divergence-lab/docs/ROADMAP.md).

Vivarium is a synthetic experimental system. Real-world aggregate prediction and large-scale performance have not yet been validated. This repository remains private; external outreach material and access require owner approval.

## Vivarium Core 0.2 — advanced economy and experiment engine

The original visual town and Divergence Lab remain available unchanged. The new Python core adds vectorized firms and households, a conserved integer-credit ledger, resource markets, job competition, memory and training, transport shocks, deterministic snapshot replay, verified immutable experiment archives, an interactive local FastAPI observatory, an optional Mesa Model/DataCollector integration and a synthetic scikit-learn evaluation. A preliminary 30-day CPU benchmark reached 100,000 synthetic households without LLM calls; this is not a real-world digital twin or a measured 100,000-LLM-agent workload.

- [Core implementation, architecture, installation and updated execution roadmap](docs/CORE_IMPLEMENTATION.md)
- [Core source](vivarium_core/) · [Tests](core_tests/) · [Reference results and reproducible archive](core_examples/)
- [20-seed sweep](core_examples/sweep.json) · [CPU benchmark](core_examples/benchmark.json) · [Synthetic evaluation (including distribution-shift failure)](core_examples/evaluation.json)

```sh
python -m pip install -r requirements-core.txt
python -m unittest discover -s core_tests -v
python -m vivarium_core.cli run core_examples/wage.json --out runs/wage-42
python -m uvicorn vivarium_core.api:app --host 127.0.0.1 --port 8790
```

Open http://127.0.0.1:8790. Mesa is an optional external integration with a CI test; it could not be executed locally because its package was unavailable. The current engine is synthetic and empirical forecasting remains unvalidated.

## Cognitive society — Ollama, memory, learning and social interactions

Vivarium now runs cognitive households inside the counterfactual economic world. Agents have persistent bounded episodic memories, goals, contextual reward learning and social relationships. Their decisions can be guided by a budgeted local Ollama model, with typed actions, strict validation and fallback. The kernel retains authority over jobs, food, money and skill gains. Mutual peer conversations, teaching and capped credit transfers generate actual simulated outcomes and trust. The one-way life-save import connects original synthetic residents' goals, skill and memory categories to the economic world; the original visual village is not yet synchronized bidirectionally.

- [Cognition implementation, architecture, Ollama setup and next milestones](docs/COGNITION_IMPLEMENTATION.md)
- [Cognition source](vivarium_core/cognition.py) · [Provider](vivarium_core/cognition_provider.py) · [Tests](core_tests/test_cognition.py)
- [Offline reference run and summaries](cognition_examples/) · [Cognitive counterfactual branches](cognition_examples/paired-branches.json)

```sh
python -m pip install -r requirements-core.txt
python -m uvicorn vivarium_core.api:app --host 127.0.0.1 --port 8790
```

Visit http://127.0.0.1:8790/cognition for the agent network and inspector. Offline mode runs without models. For local Ollama mode, install local weights (for example `ollama pull qwen2.5:3b`), start Ollama, then select the local model option or use:

```sh
python -m vivarium_core.cognition_cli run cognition_examples/town.json --cognition cognition_examples/ollama.json --out runs/cognition-ollama
python -m vivarium_core.cognition_cli verify runs/cognition-ollama
```

The local daemon was absent during implementation; structured transport and replay were tested with fixtures, and real loopback attempts correctly fell back. No live model output is claimed. Reference results are synthetic offline runs.
