"""One-day, one-instrument research replay. Consume the C++ engine's stdout."""
from bisect import bisect_right
import csv
import json
import math
import sys

MS = 1_000_000
DELAYS = (0, 1, 10, 50, 100)
HORIZONS = (100, 1000)


def evaluate(source):
    times, mids, micros = [], [], []
    for i, row in enumerate(csv.DictReader(source), 1):
        t = int(row['ns'])
        mid, micro = float(row['mid_e4']), float(row['micro_e4'])
        if (int(row['seq']) != i or t < 0 or times and t < times[-1]
                or not all(math.isfinite(v) and v > 0 for v in (mid, micro))):
            raise ValueError(f'Invalid feature at record {i}')
        times.append(t)
        mids.append(mid)
        micros.append(micro)
    if not times:
        raise ValueError('No features')
    second = 1000*MS
    start = ((times[0]+max(DELAYS)*MS+second-1)//second)*second
    end = times[-1]-max(HORIZONS)*MS
    sums = {(h,d):[0.,0.] for h in HORIZONS for d in DELAYS}
    kept = skipped = 0
    for t in range(start,end+1,second):
        # Use last quote at or before each cutoff, including tied timestamps in file order.
        idx = {m:bisect_right(times,t+m*MS)-1 for m in [*HORIZONS,*(-d for d in DELAYS)]}
        if any(j<0 or t+m*MS-times[j]>5*second for m,j in idx.items()):
            skipped+=1
            continue
        kept+=1
        for (h,d),values in sums.items():
            target = mids[idx[h]]
            values[0]+=abs(mids[idx[-d]]-target)
            values[1]+=abs(micros[idx[-d]]-target)
    if not kept:
        raise ValueError('No matched grid points')
    return dict(events=len(times),grid_ms=1000,matched=kept,skipped=skipped,
                results=[dict(horizon_ms=h,delay_ms=d,mid_mae_cents=a/kept/100,
                              micro_mae_cents=b/kept/100) for (h,d),(a,b) in sums.items()])


if __name__=='__main__':
    print(json.dumps(evaluate(sys.stdin),allow_nan=False))
