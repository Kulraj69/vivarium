"""Publish aggregate-only passive research and append-only capture manifests."""
import argparse,csv,json
from pathlib import Path
from report import svg_header,text
from passive import DELAYS,HOLDS,QUEUES
from study import SAMPLES

VENUES=("kraken","coinbase")

def dump(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")

def select(d,delay,hold,mode):
    return next(r for r in d["results"] if (r["delay_ms"],r["hold_ms"],r["queue_model"])==(delay,hold,mode))

def fmt(v,digits=2):
    return "—" if v is None else f"{v:.{digits}f}"

def fill_chart(path,rows):
    h=140+len(rows)*len(HOLDS)*46
    body=svg_header(1040,h,"Passive fill sensitivity",
                    "Filled shares / submitted accepted shares · 100 shares per hypothetical order · queue assumptions")
    body.extend([text(30,107,"Symbol · hold",size=15),text(245,107,"0 ms",size=15),
                 text(500,107,"10 ms",size=15),text(755,107,"100 ms",size=15)])
    for idx,(d,hold) in enumerate((d,h) for d in rows for h in HOLDS):
        y=120+idx*46
        body.append(text(30,y+21,f'{d["symbol"]} · {hold}ms',size=14))
        for j,delay in enumerate(DELAYS):
            x=245+j*255
            for k,(mode,color) in enumerate((("displayed","#2e7366"),("zero","#a77837"))):
                r=select(d,delay,hold,mode)
                v=r["share_fill_fraction"]
                yy=y+k*19
                body.append(f'<rect x="{x}" y="{yy}" width="154" height="13" rx="2" fill="#e9dfcd"/>')
                if v is not None:
                    body.append(f'<rect x="{x}" y="{yy}" width="{154*v:.2f}" height="13" rx="2" fill="{color}"/>')
                body.append(text(x+161,yy+12,"—" if v is None else f"{100*v:.2f}%",size=12))
    body.append(text(30,h-8,"Teal: displayed queue ahead · ochre: zero ahead (optimistic sensitivity, not guaranteed fills)",size=12))
    path.write_text("\n".join(body+["</svg>"]))

def historical(inputs,output,run,commit):
    data=[]
    for symbol in SAMPLES:
        p=inputs/f"passive-{symbol}.json"
        d=json.loads(p.read_text()) if p.exists() else dict(symbol=symbol,status="unavailable",reason="Missing result")
        if d["symbol"]!=symbol: raise ValueError("Mismatched historical manifest")
        data.append(d)
    good=[d for d in data if d["status"]=="ok"]
    output.mkdir(parents=True,exist_ok=True)
    dump(output/"results.json",dict(run=run,commit=commit,sources=data))
    with (output/"results.csv").open("w",newline="") as f:
        fields=["symbol","session","archive_sha256","events","matched","excluded"]+(list(good[0]["results"][0]) if good else [])
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        for d in good:
            for r in d["results"]: writer.writerow({**{k:d[k] for k in fields[:6]},**r})
    fill_chart(output/"fills.svg",good)
    m=["# Rehoboam · passive execution experiments","",
       f"[Reproduction run]({run}) · [Source commit](https://github.com/Kulraj69/vivarium/commit/{commit}) · [Method](https://github.com/Kulraj69/vivarium/blob/main/docs/EXECUTION_LAB.md)","",
       f"**{len(good)}/5 historical sources passed.** These are hypothetical quote/trade-replay outcomes, not real executions.","",
       "| Symbol | Status | Book events | Matched decisions |","|---|---|---:|---:|"]
    for d in data:
        if d["status"]=="ok": m.append(f'| {d["symbol"]} | passed | {d["events"]:,} | {d["matched"]:,} |')
        else: m.append(f'| {d["symbol"]} | {d.get("reason","unavailable").replace("|","/")} | — | — |')
    m+=["","![Passive share fill sensitivity](fills.svg)","",
        "### 750 ms resting period, 10 ms delay per path", "",
        "| Symbol | Queue assumption | Accepted | Partially filled orders | Filled shares | Fill % | Closed-share net bps | Unresolved shares | Censored orders |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for d in good:
        for mode in QUEUES:
            r=select(d,10,750,mode)
            f=r["share_fill_fraction"]
            m.append(f'| {d["symbol"]} | {mode} | {r["accepted"]:,} | {r["partial_orders"]:,} | {r["filled_shares"]:,} | {fmt(None if f is None else 100*f)} | {fmt(r["net_bps"])} | {r["unresolved_shares"]:,} | {r["censored_orders"]:,} |')
    m+=["","[All scenarios CSV](results.csv) · [JSON and input hashes](results.json)","",
        "**Scope.** One day (2012-06-21), same sample date across assets. A virtual post-only order joins the displayed queue at the lagged best quote; the zero-ahead alternative is optimistic. Executions of visible orders at the same resting side and exact price advance its queue. Hidden executions and cancellations never grant fill credit. If the price moves outside observable depth or the opposite side crosses the limit, further fill credit is censored. Liquidation sweeps up to ten displayed levels; unresolved shares have no invented exit price. Net bps is weighted by closed share entry notional, conditional on closure. Fees are hypothetical 0.2 bps maker and 0.5 bps taker. Stale cutoffs are excluded retrospectively; orders and fills are not guaranteed. No impact, hidden queue priority, borrowing or real order routing."]
    (output/"README.md").write_text("\n".join(m)+"\n")

def capture(inputs,output,run,commit,identity):
    output.mkdir(parents=True,exist_ok=True)
    history=output/"entries"
    history.mkdir(exist_ok=True)
    data=[]
    for venue in VENUES:
        p=inputs/f"capture-{venue}.json"
        d=json.loads(p.read_text()) if p.exists() else dict(venue=venue,attempts=[dict(status="unavailable",venue=venue)])
        if d["venue"]!=venue: raise ValueError("Mismatched capture manifest")
        data.extend(d["attempts"])
    entry=dict(run=run,commit=commit,identity=identity,attempts=data)
    path=history/(identity+".json")
    if path.exists():
        if json.loads(path.read_text())!=entry: raise ValueError("Refusing to overwrite capture entry")
    else: dump(path,entry)
    dump(output/"latest.json",entry)
    entries=sorted((json.loads(p.read_text()) for p in history.glob("*.json")),
                   key=lambda d:tuple(map(int,d["identity"].split("-"))))
    summary={v:dict(attempts=0,sealed=0,updates=0,bytes=0) for v in VENUES}
    for e in entries:
        for a in e["attempts"]:
            s=summary[a["venue"]]
            s["attempts"]+=1
            if a["status"]=="sealed":
                s["sealed"]+=1
                s["updates"]+=a["capture"]["book_updates"]
                s["bytes"]+=a["bytes"]
    dump(output/"summary.json",dict(runs=len(entries),venues=summary))
    m=["# Rehoboam · exchange capture evidence","",
       f"[Latest run]({run}) · [Latest manifest](latest.json) · [Append-only run entries](entries/) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/EXECUTION_LAB.md)","",
       "Two bounded public-data rotations per venue on each run. Raw wire journals stay on the recorder; GitHub retains aggregate checks, counts, timestamps and hashes. Scheduled Actions samples are not a continuous feed archive.","",
       "| Venue | Attempts | Sealed & replay-verified | Book updates | Locally captured bytes |","|---|---:|---:|---:|---:|"]
    for venue,s in summary.items():
        m.append(f'| {venue} | {s["attempts"]:,} | {s["sealed"]:,} | {s["updates"]:,} | {s["bytes"]:,} |')
    m+=["","## Latest rotations","","| Venue | Status | Updates | Seconds | SHA-256 prefix |","|---|---|---:|---:|---|"]
    for a in data:
        c=a.get("capture",{})
        m.append(f'| {a["venue"]} | {a["status"]} | {c.get("book_updates","—")} | {fmt(c.get("duration_seconds"),1)} | {c.get("raw_sha256","—")[:12]} |')
    m+=["","A sealed segment passes the live book integrity rules and an independent offline replay from the disk journal. Failed or interrupted sessions never become sealed. Capture duration is bounded, raw files on the ephemeral CI runner are discarded, and hashes document the capture without making it publicly replayable."]
    (output/"README.md").write_text("\n".join(m)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("inputs",type=Path)
    p.add_argument("publication",type=Path)
    p.add_argument("--run",required=True)
    p.add_argument("--commit",required=True)
    p.add_argument("--identity",required=True)
    a=p.parse_args()
    if any(a.inputs.glob("passive-*.json")):
        historical(a.inputs,a.publication/"execution-results",a.run,a.commit)
    capture(a.inputs,a.publication/"capture-ledger",a.run,a.commit,a.identity)
