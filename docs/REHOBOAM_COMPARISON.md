# Rehoboam | Four futures from one history

The central experiment is whether a response changes a simulated outcome. Rehoboam observes one Vivarium civilization up to a checkpoint, then holds that past fixed while varying what happens next.

## Reproduce the reference case

Run from the repository root with Python 3.12 and the core dependencies. Choose a fresh HTML filename for each report.

```sh
python -m pip install -r requirements-core.txt
python -m vivarium_core.rehoboam_cli compare rehoboam_examples/scenario.json \
  --draws 5 --report Rehoboam.html > comparison.json
python -m unittest discover -s core_tests -v
```

Open Rehoboam.html locally to inspect trajectories without a server. The report embeds one experiment. The JSON contains the checkpoint hash, configuration, per-draw ordering seeds, branch event hashes, metrics and summaries. To initialize from a compatible legacy save, add `--life-save data/world.json`. The CLI accepts 1–30 draws.

For fresh experiments, start the server from the [README](../README.md). Both `/` and `/rehoboam` load the [saved case](../rehoboam_examples/comparison.json). The previous three-way view remains at `/world`. The interactive endpoint accepts the same scenario wrapped as follows.

```sh
python -c 'import json; print(json.dumps(dict(config=json.load(open("rehoboam_examples/scenario.json")), draws=5)))' | \
  curl -fsS -H 'Content-Type: application/json' --data-binary @- \
  http://127.0.0.1:8790/api/rehoboam/compare > result.json
```

Keep the service bound to loopback on port 8790. Interactive limits are 8 draws, 80 founders, 180 population cap, 96 epochs, 8 districts, 72 firms and 36 communities. The server accepts one experiment at a time. Comparisons use the offline decision policy so model responses cannot confound the branches.

## Experiment design

1. Run 48 founders in six districts with seed 42 through epoch 8. Record a hash of the snapshot. Every branch inherits that history.
2. Fork four times for each draw. The first draw keeps the original ordering seed. Later draws change the ordering of peer and labor decisions. The four branches in a draw share this seed. Their later populations and interactions can diverge.
3. Apply a 75% drought setting during epochs 14–44 inclusive. Stop at epoch 72. Each response can spend up to 2,400 public credits with a 12-credit allowance per resident per active epoch.
4. Count one shortfall for each resident missing food, water or both in an epoch after the checkpoint. Also inspect population, exposure, shortfall rate, health, trade and employment. A smaller surviving population can reduce raw counts.

| Branch | Rule |
| --- | --- |
| No event | Remove the shock and all emergency spending. |
| No aid | Apply the shock without public support. This is the comparison for each response. |
| Cash aid | Before shopping, top up cash toward 16 credits within the allowance and treasury balance. |
| Deliveries | After normal shopping and foraging, buy missing water first, then food. Use the cheapest eligible supplier with more than three units, transfer one real unit and pay one extra credit for freight. |

## Results for this scenario

| Response | Shortfalls avoided by draw, relative to no aid | Median avoided | Median spent |
| --- | --- | ---: | ---: |
| Cash aid | −3, 16, 16, −51, −29 | −3 | 808 |
| Deliveries | 37, 47, 45, 42, 59 | 45 | 744 |

Subtract each response's count from no aid **within the same draw**, then take the median of the differences. For cash this gives −3 even though the separate medians are 103 for no aid and 101 for cash. The chart bands show the minimum and maximum observed at each epoch. Neither the bands nor the win counts estimate real-world probabilities.

## Where this can fail

Emergency transport assumes same-epoch access to eligible inventory across districts and a flat freight charge. Resident processing order matters if money or supplies run out. The model fixes the initial civilization, shock timing and severity across these draws. It cannot establish which policy would work in an actual society.

The next experiment should vary freight costs, delays and route capacity, then repeat across independently generated founders and shock schedules. Report harms as well as aggregate benefits, especially mortality and differences between districts. Keep these additional sources of variation separate from the current ordering experiment.

[Branch engine](../vivarium_core/projections.py) · [Civilization rules](../vivarium_core/rehoboam.py) · [Tests](../core_tests/test_projections.py) · [Original architecture](REHOBOAM_IMPLEMENTATION.md)
