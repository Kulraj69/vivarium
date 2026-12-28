"""Read-only public level-2 feed collectors; no keys or trading endpoints.

One connection = one session. Abort on integrity failure; restart with fresh
snapshot, never concatenate two sessions. Raw data stays in the local directory.
"""
import argparse
import asyncio
from datetime import datetime, timezone
from decimal import Decimal
import json
import heapq
import math
from pathlib import Path
import time
import zlib
from depth import quote, digest
from backtest import evaluate

ENDPOINTS={"kraken":"wss://ws.kraken.com/v2",
           "coinbase":"wss://advanced-trade-ws.coinbase.com"}
SYMBOLS={"kraken":"BTC/USD","coinbase":"BTC-USD"}


def decimal(value):
    if isinstance(value,float) or isinstance(value,bool):
        raise ValueError("Use exact decimal wire values")
    d=Decimal(value)
    if not d.is_finite():
        raise ValueError("Non-finite decimal")
    return d


def utc_ns(value):
    if not value:
        return None
    dt=datetime.fromisoformat(value.replace("Z","+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Missing timezone")
    # ISO strings may contain nanoseconds, datetime truncates to microseconds.
    whole=dt.replace(microsecond=0)
    delta=whole-datetime(1970,1,1,tzinfo=timezone.utc)
    digits=value.split(".")[1].split("Z")[0].split("+")[0].split("-")[0] if "." in value else ""
    return (delta.days*86400+delta.seconds)*1_000_000_000+int((digits+"000000000")[:9])


class Book:
    def __init__(self,venue):
        self.venue=venue
        self.bids={}
        self.asks={}
        self.ready=False
        self.seq=None

    def change(self,side,p,q):
        p,q=decimal(p),decimal(q)
        if p<=0 or q<0:
            raise ValueError("Bad price or size")
        if q==0:
            side.pop(p,None)
        else:
            # Preserve most recent price representation incl. trailing zeros.
            side[p]=(p,q)

    def levels(self,side,descending=False):
        return (heapq.nlargest if descending else heapq.nsmallest)(10,side.values())

    def crc(self):
        def digits(d):
            return format(d,"f").replace(".","").lstrip("0")
        data="".join(digits(p)+digits(q) for p,q in self.levels(self.asks)+self.levels(self.bids,True))
        return zlib.crc32(data.encode())

    def apply(self,msg,receive_ns):
        if msg.get("type")=="error" or msg.get("success") is False or msg.get("channel")=="error":
            raise ValueError("Exchange rejected subscription or returned error")
        if self.venue=="kraken":
            if msg.get("channel")!="book":
                return None
            if len(msg["data"])!=1:
                raise ValueError("Expected single book")
            data=msg["data"][0]
            if data["symbol"]!=SYMBOLS[self.venue]:
                raise ValueError("Unexpected symbol")
            kind=msg["type"]
            if kind=="snapshot":
                if self.ready: raise ValueError("Unexpected resnapshot")
            elif kind!="update" or not self.ready:
                raise ValueError("Update before snapshot")
            for key,side in (("bids",self.bids),("asks",self.asks)):
                for row in data.get(key,[]):
                    self.change(side,row["price"],row["qty"])
                keep={p for p,q in self.levels(side,key=="bids")}
                for p in list(side):
                    if p not in keep: del side[p]
            if self.crc()!=data["checksum"]:
                raise ValueError("Kraken CRC mismatch; discard session")
            source_time=utc_ns(data.get("timestamp"))
        else:
            # Sequence numbers may include subscription/control envelopes.
            # Check them before filtering the book channel on this connection.
            seq=msg.get("sequence_num")
            if seq is not None:
                if type(seq)!=int or seq<0 or self.seq is not None and seq!=self.seq+1:
                    raise ValueError(f"Coinbase sequence gap ({self.seq} -> {seq}); discard session")
                self.seq=seq
            if msg.get("channel")!="l2_data":
                return None
            if seq is None:
                raise ValueError("Coinbase book envelope lacks sequence")
            if len(msg["events"])!=1:
                raise ValueError("Expected one product event")
            data=msg["events"][0]
            if data["product_id"]!=SYMBOLS[self.venue]:
                raise ValueError("Unexpected product")
            kind=data["type"]
            if kind=="snapshot":
                if self.ready: raise ValueError("Unexpected resnapshot")
            elif kind!="update" or not self.ready:
                raise ValueError("Update before snapshot")
            for row in data["updates"]:
                side={"bid":self.bids,"offer":self.asks}[row["side"]]
                self.change(side,row["price_level"],row["new_quantity"])
            # Coinbase keeps full book; truncating in the adapter loses untouched levels.
            source_time=utc_ns(msg.get("timestamp"))
        result=quote(receive_ns,self.levels(self.bids,True),self.levels(self.asks))
        self.ready=True
        return result,source_time,kind


def decode(raw):
    return json.loads(raw,parse_float=Decimal)


async def collect(venue,seconds,directory,analyze=True,byte_limit=250_000_000):
    from websockets.asyncio.client import connect
    if not 1<=byte_limit<=250_000_000: raise ValueError("Invalid byte limit")
    if not 5<=seconds<=3600:
        raise ValueError("Choose 5–3600 seconds")
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    raw_path=directory/(venue+".jsonl")
    if raw_path.exists(): raise ValueError("Output already exists; choose a new capture directory")
    book=Book(venue)
    records=[]
    observations=[]
    negative=0
    frames=updates=0
    start_utc=time.time_ns()
    start=time.monotonic_ns()
    deadline=start+seconds*1_000_000_000
    # Exclusive creation, retain raw invalid session locally for diagnosis only.
    with raw_path.open("xb") as out:
        async with connect(ENDPOINTS[venue],open_timeout=12,close_timeout=2,
                           max_size=32*1024*1024,ping_interval=15) as ws:
            subscribe=({"method":"subscribe","params":{"channel":"book","symbol":[SYMBOLS[venue]],"depth":10,"snapshot":True}}
                       if venue=="kraken" else {"type":"subscribe","channel":"level2","product_ids":[SYMBOLS[venue]]})
            await ws.send(json.dumps(subscribe))
            while time.monotonic_ns()<deadline:
                remaining=(deadline-time.monotonic_ns())/1_000_000_000
                if remaining<=0: break
                try:
                    payload=await asyncio.wait_for(ws.recv(),timeout=remaining)
                except asyncio.TimeoutError:
                    break
                mono,wall=time.monotonic_ns(),time.time_ns()
                if isinstance(payload,bytes): payload=payload.decode()
                line=(json.dumps({"receive_ns":mono-start,"wall_utc_ns":wall,"wire":payload})+"\n").encode()
                if out.tell()+len(line)>byte_limit: raise ValueError("Capture byte budget exceeded")
                out.write(line)
                frames+=1
                event=book.apply(decode(payload),mono-start)
                if event:
                    q,source,kind=event
                    records.append(q)
                    if kind=="update":
                        updates+=1
                        if source is not None:
                            ms=(wall-source)/1e6
                            observations.append(ms)
                            negative+=ms<0
    if not book.ready or updates<10 or not records or records[-1].ns-records[0].ns<2e9:
        raise ValueError("Insufficient valid streaming observations")
    obs=sorted(observations)
    quantile=lambda p:obs[math.ceil(p*len(obs))-1] if obs else None
    report=dict(kind="live_capture",venue=venue,symbol=SYMBOLS[venue],endpoint=ENDPOINTS[venue],
                capture_start_utc=datetime.fromtimestamp(start_utc/1e9,timezone.utc).isoformat(),
                duration_seconds=(time.monotonic_ns()-start)/1e9,frames=frames,
                book_updates=updates,depth=10,raw_sha256=digest(raw_path),
                integrity="all CRC32 checks passed" if venue=="kraken" else "contiguous sequenced connection envelopes",
                timestamp_source="book event" if venue=="kraken" else "message envelope",
                wall_minus_source_ms=dict(samples=len(obs),negative=negative,p50=quantile(.5),p95=quantile(.95),p99=quantile(.99)))
    if analyze:
        # This is received quote time, not exchange time. No synthetic latency claim.
        report["receive_clock_replay"]=evaluate(records,size=.001,clock="local_receive_monotonic_ns")
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("venue",choices=ENDPOINTS)
    p.add_argument("--seconds",type=int,default=45)
    p.add_argument("--directory",required=True)
    p.add_argument("--capture-only",action="store_true")
    args=p.parse_args()
    print(json.dumps(asyncio.run(collect(args.venue,args.seconds,args.directory,not args.capture_only)),allow_nan=False))
