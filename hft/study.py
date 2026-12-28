"""Bounded reproducible input acquisition and per-source aggregate results."""
import argparse
import asyncio
import json
from pathlib import Path
import urllib.request
from backtest import historical
from feeds import collect

SAMPLES={s:f"https://php.lobsterdata.com/info/sample/LOBSTER_SampleFile_{s}_2012-06-21_10.zip"
         for s in ("AAPL","AMZN","GOOG","MSFT","INTC")}


def fetch_sample(symbol,path):
    url=SAMPLES[symbol]
    req=urllib.request.Request(url,headers={"User-Agent":"Rehoboam research sample replay/1.0"})
    with urllib.request.urlopen(req,timeout=45) as r,path.open("xb") as f:
        total=0
        while chunk:=r.read(1024*1024):
            total+=len(chunk)
            if total>60_000_000:
                raise ValueError("Sample exceeds download budget")
            f.write(chunk)
    return url


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",choices=[*SAMPLES,"kraken","coinbase"])
    p.add_argument("--directory",required=True)
    p.add_argument("--seconds",type=int,default=45)
    p.add_argument("--out",required=True)
    args=p.parse_args()
    source=args.source
    directory=Path(args.directory)
    directory.mkdir(parents=True,exist_ok=True)
    # Source failures remain visible and cannot be confused with simulated data.
    try:
        if source in SAMPLES:
            path=directory/(source+".zip")
            url=fetch_sample(source,path)
            result=historical(path,source)
            result["source_url"]=url
        else:
            # Integrity pass remains independently visible if local replay is impossible.
            result=asyncio.run(collect(source,args.seconds,directory,analyze=False))
        result["status"]="ok"
    except Exception as exc:
        result=dict(status="unavailable",source=source,reason=type(exc).__name__+": "+str(exc)[:300])
    result["source"]=source
    Path(args.out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="results" and k!="receive_clock_replay"},allow_nan=False))


if __name__=="__main__":
    main()
