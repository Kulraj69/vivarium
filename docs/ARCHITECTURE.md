# Rehoboam engineering notes

## Runtime boundary

`python -m rehoboam` starts the forecasting application. The public routes are crisis watch, manual comparison and their JSON APIs. Legacy experiment screens remain outside this app. Existing CLI experiments and archives keep their historical imports. The monitor uses the offline Python engine and never needs Ollama or an external service.

```mermaid
flowchart LR
  A[Observed stocks and inflows] --> B[Detect decline]
  B --> C[Estimate supply loss]
  C --> D[No-aid forecasts]
  D --> E{Crisis in at least half?}
  E -->|No| A
  E -->|Yes| F[Score four responses]
  F --> G[Fresh paired trials]
  G --> H[Recommend or abstain]
  H --> I[Separate no-aid audit]
```

## Main modules

| File | Responsibility |
| --- | --- |
| rehoboam/app.py | Public API and single experiment slot |
| rehoboam/__main__.py | Local command entry point |
| vivarium_core/watch.py | Observation, loss fitting, crisis detection, trial design, ranking and audit |
| vivarium_core/rehoboam.py | Resource flows, settlement, payments, export restrictions and accounting |
| vivarium_core/rehoboam_api.py | Input validation, origin checks, experiment dispatch |
| vivarium_core/watch.html | Decision challenge, charts, comparison table and searchable guide |
| vivarium_core/projection_ui.py | Embed a saved run and the Markdown guide in the UI |
| scripts/check_cases.py | Recompute the reference case and three controls |

## Isolation and timing

A watch run advances a no-aid episode once per tick. It saves pre-step storage headroom and compares it with post-step raw resource creation. The trigger reads only these observations and the stock history. The engine knows the test schedule to generate observations. The detector has no schedule argument.

The assessment restores a copy of the current state, verifies balances and event integrity and replaces the schedule with a forward-only stress assumption. The checkpoint hash in the report names this reconstructed starting state. A search draw uses one seed for a replenishment perturbation and ordering, then pairs all policies on it. The validation stream includes a different phase label in seed derivation. Births, prices, demand and resource availability may subsequently diverge. The household seed and structural equations stay fixed.

An investigation that fails the risk threshold runs only no-aid branches. At most three investigations occur, spaced at least eight steps apart. The first alert ends scanning. With five search draws and ten checks, a first-scan alert uses 60 continuations. The service executes a bounded episode per request. It does not poll outside feeds or run a permanent worker.

Selection happens before replay. The only access to later realized outcomes is in the audit stage. The audit uses the no-aid scenario up to its configured end, which may differ from the forecast horizon. An alert near the end may have insufficient follow-up. The [field guide](KNOWLEDGE.md) specifies the ranking, crisis threshold, confidence bands and tie behavior.

## HTTP API

Start the local app. The watch endpoint accepts a configuration object and optional integer draw counts. This example uses the saved scenario.

```sh
python -c 'import json; print(json.dumps(dict(config=json.load(open("rehoboam_examples/scenario.json")), draws=5, checks=10, horizon=28)))' > request.json
curl -fsS -H 'Content-Type: application/json' --data-binary @request.json http://127.0.0.1:8790/api/rehoboam/watch > report.json
```

| Route | Behavior |
| --- | --- |
| GET / or /rehoboam | Saved case, live form, challenge and local field guide |
| GET /futures | Manual pre-event comparison with a no-event reference |
| GET /docs | OpenAPI explorer |
| POST /api/rehoboam/watch | Automatic trigger, selection, validation and audit |
| POST /api/rehoboam/compare | Manual comparison with config and draws. It has no automatic intervention ranking. |

The API bounds watch jobs to 3–6 search draws, 1–12 checks, a horizon of 2–32 epochs, 80 initial participants, 180 maximum, 96 observed epochs, eight districts, 72 firms and 36 communities. The CLI accepts 3–30 draws, 1–60 checks and a 2–60 epoch horizon within the engine's epoch 365 ceiling. Configure the allowance with support_daily and the total with support_budget. The synthetic episode uses the original event settings. In monitored forecasts the estimated loss replaces them.

Set keep_exports to true on the watch API or add --keep-exports to the watch CLI to rule out suspending food and water exports. The optional boolean is absent from ordinary reports so historical fixtures remain identical. The constrained run removes the reserve branch before selection. All remaining policies still use the same perturbation and ordering seeds. For a first-scan alert at the defaults, this reduces 60 continuations to 45.

The response schema is rehoboam.watch.v1. Read status first. An alert has selection, validation, decision and checks on the final scan. Clear means no confirmed alert during the observation window. Limit means the scan cap was reached before the end. A clear or limited result may contain no scans. A decision action of shock names the no-aid branch. A low confidence action is an abstention. Inspect the candidate field to see which response was tested. The audit must never be used as input to ranking.

The service is local-only on port 8790. One run per process is allowed. HTTP 403 rejects a mismatched origin, 422 indicates bad parameters and 429 indicates a busy worker. The client retains its previous result after an error. This service has no user authentication or distributed job queue.

## Reproduction

```sh
python -m unittest discover -s core_tests -v
python -m scripts.check_cases
python -m rehoboam demo fresh-case.html
```

The case check reruns four scenarios and compares JSON objects, including event hashes. It can take several minutes. The demo command packages the committed fixtures and refuses to overwrite a file. After changing the template or guide, generate a fresh copy, inspect it and move it to demo/Rehoboam.html. The test suite checks that the committed copy matches the renderer.

Optional browser checks require Playwright for Node and Chromium. Start the service, then run node scripts/check_ui.cjs from the repository root. It checks the offline challenge, charts, search, mobile widths, a negative control and error recovery.

## Challenge checks

Run `python -m scripts.check_challenges` to recompute the two constrained cases, and `node scripts/check_session.cjs` for all 100 available choices over 30 draws. The first case uses seed 42, the second seed 19 and the third seed 9. Treat these IDs as permanent. The URL fragment #challenge/19/4 selects trial 4 of seed 19. Use new IDs when adding new episodes. Session scores are in memory. The challenge is inspectable client-side and carries no prizes or verified ranking.
