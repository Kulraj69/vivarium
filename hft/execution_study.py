"""Acquire one historical sample and execute the passive hypothesis."""
import argparse
import json
from pathlib import Path
from passive import historical
from study import fetch_sample,SAMPLES

def main():
    p=argparse.ArgumentParser()
    p.add_argument("symbol",choices=SAMPLES)
    p.add_argument("--directory",required=True)
    p.add_argument("--out",required=True)
    a=p.parse_args()
    root=Path(a.directory)
    root.mkdir(parents=True,exist_ok=True)
    try:
        path=root/(a.symbol+".zip")
        url=fetch_sample(a.symbol,path)
        data=historical(path,a.symbol)
        data.update(status="ok",source_url=url)
    except Exception as exc:
        data=dict(symbol=a.symbol,status="unavailable",reason=type(exc).__name__+": "+str(exc)[:300])
    Path(a.out).write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in data.items() if k!="results"},allow_nan=False))

if __name__=="__main__": main()
