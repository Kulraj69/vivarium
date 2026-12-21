"""Generate independent forecast-and-replay pairs, without reading future observations."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import json
from vivarium_core.rehoboam import Civilization, RehoboamConfig, rand
from vivarium_core.watch import observe, signal, onset, trial

EXAMPLES = Path(__file__).resolve().parents[1]/'rehoboam_examples'


def episode(seed):
    rng = rand(seed, 'calibration-v1')
    start = rng.randint(6, 11)
    cfg = RehoboamConfig(seed=seed, population=rng.randint(9,16), districts=2,
        population_cap=56, checkpoint=3, ticks=52, shock_start=start,
        shock_end=start+rng.choice([6,12,18,24,29,34]), shock_pct=rng.randint(72,98),
        support_daily=0)
    world, obs = Civilization(cfg), []
    while world.tick < 24:
        obs.append(observe(world))
        event = signal(obs)
        if event:
            break
    if not event:
        return None
    now, duration = world.tick, 28
    root = Civilization.restore(world.snapshot())
    root.cfg = replace(root.cfg, ticks=now+duration, checkpoint=now,
                       shock_start=now+1, shock_end=now+duration+1,
                       shock_pct=event['loss_pct'])
    projections = [trial(root, i, 'search', 0, ('shock',))['arms']['shock']['onset']
                   for i in range(3)]
    # Freeze the forecasts before continuing the actual no-aid path.
    future = world.run(now+duration)[now:]
    return dict(seed=seed, epoch=now, loss=event['loss_pct'],
                food=[o['stocks']['food'] for o in obs[-4:]],
                water=[o['stocks']['water'] for o in obs[-4:]],
                population=world.history[now-1]['population'], forecasts=projections,
                recovery=cfg.shock_end, onset=onset(future),
                peak=max(r['shortfall'] for r in future))


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        cases = []
        for row in pool.map(episode, range(3100,3196)):
            if row:
                cases.append(row)
                if len(cases)%10 == 0:
                    print('cases', len(cases),flush=True)
    if len(cases) < 45:
        raise SystemExit('not enough observed episodes')
    data = dict(schema='calibration-v1',warmup=20, cases=cases)
    (EXAMPLES/'calibration.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print(len(cases),'cases',sum(c['onset'] is not None for c in cases),'crises')
