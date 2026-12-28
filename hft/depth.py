"""Strict historical L2 snapshot importer and common replay records.

Prices and quantities remain decimal on ingestion. Research features use float;
this is not an exchange matching engine. One file is one instrument/session.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from hashlib import sha256
from io import TextIOWrapper
from itertools import zip_longest
from zipfile import ZipFile
import csv
import math


@dataclass(frozen=True, slots=True)
class Quote:
    ns: int
    bid: float
    ask: float
    bid_size: float
    ask_size: float
    bid_depth: float
    ask_depth: float

    @property
    def mid(self):
        return (self.bid + self.ask) / 2

    @property
    def imbalance(self):
        return (self.bid_size-self.ask_size)/(self.bid_size+self.ask_size)

    @property
    def depth_imbalance(self):
        return (self.bid_depth-self.ask_depth)/(self.bid_depth+self.ask_depth)


def quote(ns, bids, asks):
    # bids + asks are already best-first. All prices/quantities normalized.
    if ns < 0 or not bids or not asks:
        raise ValueError("Empty book or invalid clock")
    for side, descending in ((bids, True), (asks, False)):
        if any(not math.isfinite(float(x)) or x <= 0 for level in side for x in level):
            raise ValueError("Invalid price or size")
        if any((a[0] <= b[0] if descending else a[0] >= b[0])
               for a,b in zip(side,side[1:])):
            raise ValueError("Unordered/duplicate level")
    if bids[0][0] >= asks[0][0]:
        raise ValueError("Locked/crossed book")
    return Quote(ns,float(bids[0][0]),float(asks[0][0]),float(bids[0][1]),
                 float(asks[0][1]),float(sum(q for _,q in bids)),
                 float(sum(q for _,q in asks)))


def digest(path):
    with open(path,"rb") as f:
        return sha256_file(f)


def sha256_file(f):
    h=sha256()
    for chunk in iter(lambda:f.read(1024*1024),b""):
        h.update(chunk)
    return h.hexdigest()


def lobster_events(path, depth=10, clock_stats=None):
    """Yield post-event quotes and fixed-point price/size arrays with message metadata."""
    if not 1 <= depth <= 50:
        raise ValueError("Invalid requested depth")
    stats=clock_stats if clock_stats is not None else {}
    stats.update(subnanosecond_rounded=0, regressed_events=0, max_regression_ns=0, regression_limit_ns=1_000_000)
    with ZipFile(path) as z:
        def pick(marker):
            files=[f for f in z.infolist() if marker in f.filename.lower()
                   and f.filename.lower().endswith(".csv") and "__MACOSX" not in f.filename]
            if len(files)!=1 or files[0].file_size>500_000_000:
                raise ValueError("Need one bounded message/orderbook pair")
            return files[0]
        messages,books=pick("_message_"),pick("_orderbook_")
        if messages.filename.lower().replace("_message_","_orderbook_")!=books.filename.lower():
            raise ValueError("Unmatched files")
        last=-1
        with TextIOWrapper(z.open(messages),encoding="utf-8-sig") as m, TextIOWrapper(z.open(books),encoding="utf-8-sig") as b:
            for i,(event,levels) in enumerate(zip_longest(csv.reader(m),csv.reader(b)),1):
                if not event or not levels or len(event)<6 or len(levels)%4 or len(levels)<4*depth:
                    raise ValueError(f"Unpaired or insufficient depth at {i}")
                if int(event[1]) not in range(1,7):
                    raise ValueError(f"Halt or unsupported event at {i}; split the session")
                time=Decimal(event[0])*1_000_000_000
                if not time.is_finite() or not 0<=time<86_400_000_000_000:
                    raise ValueError(f"Invalid time at {i}")
                # Decimal artifacts below ns precision are rounded *up* to
                # avoid making an event available earlier than recorded.
                ns=int(time.to_integral_value(rounding=ROUND_CEILING))
                stats["subnanosecond_rounded"]+=time!=ns
                if ns<last:
                    delta=last-ns
                    stats["regressed_events"]+=1
                    stats["max_regression_ns"]=max(stats["max_regression_ns"],delta)
                    if delta>stats["regression_limit_ns"]:
                        raise ValueError(f"Clock regression {delta} ns at event {i}; split or reject session")
                    # Never sort reconstructed snapshots: keep source order,
                    # delaying availability to the existing watermark.
                    ns=last
                last=ns
                bids,asks=[],[]
                for j in range(0,4*depth,4):
                    ap,aq,bp,bq=map(int,levels[j:j+4])
                    if aq<0 or bq<0:
                        raise ValueError("Negative size")
                    if aq: asks.append((ap/10000,aq))
                    if bq: bids.append((bp/10000,bq))
                q=quote(last,bids,asks)
                kind,order_id,size,price,direction=map(int,event[1:6])
                if kind==4 and (size<=0 or price<=0 or direction not in (-1,1)):
                    raise ValueError(f"Invalid visible execution at {i}")
                yield q,kind,order_id,size,price,direction,tuple(map(int,levels[:4*depth]))


def lobster_depth(path, depth=10, clock_stats=None):
    """Event-aligned post-event snapshots; timestamps in exchange-session ns."""
    for q,*_ in lobster_events(path,depth,clock_stats):
        yield q
