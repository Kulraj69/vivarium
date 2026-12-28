"""Matched-grid latency stress test, not a fill or P&L guarantee.

All fills use displayed best price and explicit depth checks. Liquidation
shortfall is counted as unresolved, never silently assumed profitable.
"""
import argparse
from bisect import bisect_right
import json
import math
from depth import digest, lobster_depth

MS=1_000_000
DELAYS=(0,1,10,50,100)
HORIZONS=(100,1000)
POLICIES=("l1","l10")
FEES=(0.0,0.5)  # hypothetical per-side bps, not venue rates
THRESHOLD=0.6


def direction(q, policy):
    value=q.imbalance if policy=="l1" else q.depth_imbalance
    return (1 if value>=THRESHOLD else -1 if value<=-THRESHOLD else 0)


def round_trip(entry,exit,side,size,fee_bps,slip_bps=0):
    if side not in (-1,1):
        raise ValueError("Invalid direction")
    buy,sell=(entry.ask,exit.bid) if side==1 else (exit.ask,entry.bid)
    available_entry=entry.ask_size if side==1 else entry.bid_size
    available_exit=exit.bid_size if side==1 else exit.ask_size
    if available_entry<size:
        return "entry_rejected",None,None
    if available_exit<size:
        return "exit_unresolved",None,None
    # Charge fee and adverse slippage as bps of actual leg notional.
    ref=entry.mid
    gross=(sell-buy)/ref*10000
    net=gross-(fee_bps+slip_bps)*(sell+buy)/ref
    return "filled",gross,net


def evaluate(quotes, size=1., slip_bps=0., clock="exchange_session_ns"):
    if not math.isfinite(size) or size<=0 or not math.isfinite(slip_bps) or slip_bps<0:
        raise ValueError("Invalid execution assumptions")
    rows=list(quotes)
    ts=[q.ns for q in rows]
    if not ts or ts[0]<0 or any(a>b for a,b in zip(ts,ts[1:])):
        raise ValueError("No or unordered quotes")
    if clock not in ("exchange_session_ns","local_receive_monotonic_ns"):
        raise ValueError("Unknown clock")
    # Independent feed and outbound latency cases, plus both legs delayed.
    scenarios=[(d,d) for d in DELAYS]+[(100,0),(0,100)]
    keys=[(p,h,f,o,fee) for p in POLICIES for h in HORIZONS
          for f,o in scenarios for fee in FEES]
    stats={k:dict(signals=0,filled=0,entry_rejected=0,exit_unresolved=0,
                  gross=0.,net=0.,positive=0) for k in keys}
    grid=1000*MS
    cutoffs=set([-f for f,o in scenarios]+[o for f,o in scenarios]+
                [o+h for f,o in scenarios for h in HORIZONS])
    start=((ts[0]+max(DELAYS)*MS+grid-1)//grid)*grid
    end=ts[-1]-(max(DELAYS)+max(HORIZONS))*MS
    if end-start>86_400*grid:
        raise ValueError("One session only")
    matched=excluded=0
    for t in range(start,end+1,grid):
        ix={offset:bisect_right(ts,t+offset*MS)-1 for offset in cutoffs}
        # Same timestamps in source order: as-of last message at each cutoff.
        if any(j<0 or t+o*MS-ts[j]>5*grid for o,j in ix.items()):
            excluded+=1
            continue
        matched+=1
        for p,h,f,o,fee in keys:
            s=stats[p,h,f,o,fee]
            side=direction(rows[ix[-f]],p)
            if not side:
                continue
            s["signals"]+=1
            status,gross,net=round_trip(rows[ix[o]],rows[ix[o+h]],side,size,fee,slip_bps)
            s[status]+=1
            if status=="filled":
                s["gross"]+=gross
                s["net"]+=net
                s["positive"]+=net>0
    if not matched:
        raise ValueError("No matched decision grid")
    results=[]
    for (p,h,f,o,fee),s in stats.items():
        n=s["filled"]
        results.append(dict(policy=p,horizon_ms=h,feed_ms=f,order_ms=o,
                            fee_bps=fee,signals=s["signals"],filled=n,
                            entry_rejected=s["entry_rejected"],exit_unresolved=s["exit_unresolved"],
                            gross_bps_per_fill=s["gross"]/n if n else None,
                            net_bps_per_fill=s["net"]/n if n else None,
                            positive_fraction=s["positive"]/n if n else None,
                            # Conditional only: unresolved round trips are unpriced.
                            net_bps_per_grid=s["net"]/matched if not s["exit_unresolved"] else None))
    return dict(clock=clock,events=len(rows),start_ns=ts[0],end_ns=ts[-1],
                matched=matched,excluded=excluded,grid_ms=1000,max_age_ms=5000,
                threshold=THRESHOLD,size=size,slip_bps_per_side=slip_bps,
                results=results)


def historical(path,symbol):
    clocks={}
    metrics=evaluate(lobster_depth(path,clock_stats=clocks))
    return dict(kind="historical_lobster",symbol=symbol,session="2012-06-21",
                archive_sha256=digest(path),depth=10,clock_adjustments=clocks,**metrics)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("--symbol",required=True)
    args=parser.parse_args()
    print(json.dumps(historical(args.archive,args.symbol),allow_nan=False))
