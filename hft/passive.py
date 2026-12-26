"""Historical passive-order queue sensitivity experiment. No trading endpoints.

A virtual limit order is behind displayed shares at arrival (or zero in an
explicit optimistic sensitivity case). Only visible executions at that exact
price and resting side consume the queue. Cancellations do not earn fill credit.
"""
import argparse
from array import array
from bisect import bisect_right
import json
from depth import digest, lobster_events

MS=1_000_000
GRID=1000*MS
DELAYS=(0,10,100)
HOLDS=(250,750)
QUEUES=("displayed","zero")
THRESHOLD=.6
ORDER_SIZE=100
MAKER_BPS=.2
TAKER_BPS=.5


class Session:
    """Compact fixed-width arrays; 40 price/size cells per event at depth ten."""
    def __init__(self, events, depth=10):
        self.depth=depth
        self.width=4*depth
        self.time=array("q")
        self.kind=array("B")
        self.size=array("q")
        self.price=array("q")
        self.side=array("b")
        self.cells=array("q")
        for q,kind,_,size,price,side,levels in events:
            if self.time and q.ns<self.time[-1]:
                raise ValueError("Unordered session")
            if len(levels)!=self.width:
                raise ValueError("Wrong depth")
            self.time.append(q.ns)
            self.kind.append(kind)
            self.size.append(size)
            self.price.append(price)
            self.side.append(side)
            self.cells.extend(levels)
        if not self.time:
            raise ValueError("Empty session")

    def at(self,t):
        return bisect_right(self.time,t)-1

    def best(self,i):
        j=i*self.width
        return tuple(self.cells[j:j+4]) # ask,askqty,bid,bidqty

    def level(self,i,side,price):
        j=i*self.width+(2 if side==1 else 0)
        for k in range(j,j+self.width,4):
            if self.cells[k]==price and self.cells[k+1]>0:
                return self.cells[k+1]
        return 0

    def visible_range(self,i,side,price):
        j=i*self.width+(2 if side==1 else 0)
        # If price is beyond worst visible level, future executions could be omitted.
        worst=None
        for k in range(j,j+self.width,4):
            if self.cells[k+1]>0: worst=self.cells[k]
        return worst is not None and (price>=worst if side==1 else price<=worst)

    def liquidation(self,i,side,qty):
        """Sell long inventory against bids or buy short inventory against asks."""
        j=i*self.width+(2 if side==1 else 0)
        remaining=qty
        value=0
        for k in range(j,j+self.width,4):
            available=self.cells[k+1]
            n=min(remaining,available)
            if n:
                value+=n*self.cells[k]
                remaining-=n
            if not remaining: break
        return qty-remaining,value


def attempt(s, arrival, cancel, unwind, side, price, requested, mode):
    """One virtual post-only order. Times index *post-event* states."""
    ap,_,bp,_=s.best(arrival)
    if (side==1 and price>=ap) or (side==-1 and price<=bp):
        return dict(status="marketable",filled=0,closed=0)
    depth=s.level(arrival,side,price)
    if not depth:
        return dict(status="missing_level",filled=0,closed=0)
    ahead=depth if mode=="displayed" else 0
    filled=0
    censored=False
    for i in range(arrival+1,cancel+1):
        if s.kind[i]==4 and s.price[i]==price and s.side[i]==side:
            size=s.size[i]
            consumed=min(ahead,size)
            ahead-=consumed
            filled+=min(requested-filled,size-consumed)
            if filled==requested: break
        # With an unfilled virtual order, crossing or dropping beyond depth
        # creates unobserved counterfactual state. Stop receiving fill credit.
        ask,_,bid,_=s.best(i)
        if (side==1 and ask<=price) or (side==-1 and bid>=price) or not s.visible_range(i,side,price):
            censored=True
            break
    closed,value=s.liquidation(unwind,side,filled)
    # e4 integer units cancel in numerator / notional. Fees on leg notional.
    gross=side*(value-price*closed)
    cost=(price*closed*MAKER_BPS+value*TAKER_BPS)/10000
    return dict(status="accepted",filled=filled,closed=closed,censored=censored,
                gross=gross,net=gross-cost,notional=price*closed)


def evaluate(s,requested=ORDER_SIZE):
    if type(requested)!=int or requested<=0: raise ValueError("Positive whole shares required")
    keys=[(d,h,m) for d in DELAYS for h in HOLDS for m in QUEUES]
    acc={k:dict(signals=0,accepted=0,marketable=0,missing_level=0,full_orders=0,partial_orders=0,
                filled_orders=0,filled_shares=0,closed_shares=0,censored_orders=0,
                gross=0,net=0,notional=0) for k in keys}
    kept=skipped=0
    offsets=set([-d for d in DELAYS]+list(DELAYS)+[d+h for d in DELAYS for h in HOLDS]+
                [2*d+h for d in DELAYS for h in HOLDS])
    start=((s.time[0]+max(DELAYS)*MS+GRID-1)//GRID)*GRID
    end=s.time[-1]-(2*max(DELAYS)+max(HOLDS))*MS
    for t in range(start,end+1,GRID):
        ix={o:s.at(t+o*MS) for o in offsets}
        if any(j<0 or t+o*MS-s.time[j]>5*GRID for o,j in ix.items()):
            skipped+=1
            continue
        kept+=1
        for d in DELAYS:
            ap,aq,bp,bq=s.best(ix[-d])
            imbalance=(bq-aq)/(bq+aq)
            side=1 if imbalance>=THRESHOLD else -1 if imbalance<=-THRESHOLD else 0
            if not side: continue
            price=bp if side==1 else ap
            for h in HOLDS:
                for m in QUEUES:
                    a=acc[d,h,m]
                    a["signals"]+=1
                    r=attempt(s,ix[d],ix[d+h],ix[2*d+h],side,price,requested,m)
                    a[r["status"]]+=1
                    if r["status"]!="accepted": continue
                    filled=r["filled"]
                    a["filled_orders"]+=filled>0
                    a["full_orders"]+=filled==requested
                    a["partial_orders"]+=0<filled<requested
                    a["filled_shares"]+=filled
                    a["closed_shares"]+=r["closed"]
                    a["censored_orders"]+=r["censored"]
                    for k in ("gross","net","notional"): a[k]+=r[k]
    if not kept: raise ValueError("No matched grid")
    results=[]
    for (d,h,m),a in acc.items():
        gross,net,notional=(a.pop(k) for k in ("gross","net","notional"))
        a.update(delay_ms=d,hold_ms=h,queue_model=m,
                 share_fill_fraction=a["filled_shares"]/(requested*a["accepted"]) if a["accepted"] else None,
                 unresolved_shares=a["filled_shares"]-a["closed_shares"],
                 gross_bps=10000*gross/notional if notional else None,
                 net_bps=10000*net/notional if notional else None)
        results.append(a)
    return dict(events=len(s.time),matched=kept,excluded=skipped,order_size=requested,
                maker_fee_bps=MAKER_BPS,taker_fee_bps=TAKER_BPS,threshold=THRESHOLD,
                results=results)


def historical(path,symbol):
    clock={}
    session=Session(lobster_events(path,clock_stats=clock))
    data=evaluate(session)
    return dict(kind="historical_passive",symbol=symbol,session="2012-06-21",
                archive_sha256=digest(path),clock_adjustments=clock,**data)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive")
    p.add_argument("--symbol",required=True)
    a=p.parse_args()
    print(json.dumps(historical(a.archive,a.symbol),allow_nan=False))
