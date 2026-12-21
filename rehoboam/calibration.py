"""Sequential reliability experiment on a fixed synthetic replay stream."""
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / 'rehoboam_examples/calibration.json'


def replay(cases, warmup=20):
    """Each fixed-horizon label arrives after prediction, before the next case."""
    if not 0 <= warmup < len(cases):
        raise ValueError('need at least one evaluation case')
    counts, rows = [[0, 0] for _ in range(4)], []
    events = 0
    for i, case in enumerate(cases):
        if len(case['forecasts']) != 3:
            raise ValueError('expected three stress draws')
        bucket = sum(t is not None for t in case['forecasts'])
        n, hits = counts[bucket]
        raw = bucket / 3
        corrected = (6 * raw + hits) / (6 + n)
        base = (events + 1) / (i + 2)
        actual = int(case['onset'] is not None)
        rows.append(dict(seed=case['seed'], raw=raw, corrected=corrected,
                         base=base, actual=actual))
        counts[bucket] = [n + 1, hits + actual]
        events += actual

    test = rows[warmup:]
    losses = {k: sum((r[k] - r['actual'])**2 for r in test) / len(test)
              for k in ('raw', 'corrected', 'base')}
    return dict(warmup=warmup, evaluated=len(test), losses=losses,
                counts=counts, rows=rows)


def summary():
    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    report = replay(data['cases'], data['warmup'])
    del report['rows']
    return report


if __name__ == '__main__':
    print(json.dumps(summary(), indent=2))
