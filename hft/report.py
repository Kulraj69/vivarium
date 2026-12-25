"""Create aggregate-only Markdown, CSV and SVG from actual run results."""
import argparse
import csv
import json
from html import escape
from pathlib import Path

DELAYS=(0,1,10,50,100)
POLICIES=("l1","l10")
SOURCES=("AAPL","AMZN","GOOG","MSFT","INTC","kraken","coinbase")


def svg_header(w,h,title,subtitle):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title>',
            '<rect width="100%" height="100%" fill="#f9f4e8"/>',
            f'<text x="30" y="44" font-family="Georgia,serif" font-size="30" fill="#342c22">{escape(title)}</text>',
            f'<text x="30" y="71" font-family="system-ui,sans-serif" font-size="14" fill="#6e6252">{escape(subtitle)}</text>']


def text(x,y,value,anchor="start",size=15,color="#342c22"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="system-ui,sans-serif" font-size="{size}" fill="{color}">{escape(str(value))}</text>'


def select(d,p,h,delay,fee=.5,order=None):
    return next(r for r in d["results"] if r["policy"]==p and r["horizon_ms"]==h and
                r["feed_ms"]==delay and r["order_ms"]==(delay if order is None else order) and r["fee_bps"]==fee)


def num(value):
    return "—" if value is None else f"{value:.3f}"


def heatmap(path,history,horizon):
    lines=[(d,p,[select(d,p,horizon,delay)["net_bps_per_fill"] for delay in DELAYS])
           for d in history for p in POLICIES]
    h=162+len(lines)*43
    body=svg_header(980,h,f"{horizon} ms hold · net execution markout",
                    "Mean bps per completed round trip; 0.5 bps hypothetical fee per side. Same delay on each path.")
    cap=max((abs(v) for _,_,vs in lines for v in vs if v is not None),default=1) or 1
    for j,delay in enumerate(DELAYS):
        body.append(text(260+j*142,106,f"{delay} ms","middle",15))
    for i,(d,p,vs) in enumerate(lines):
        y=120+i*43
        body.append(text(30,y+26,d["symbol"]+" · "+p.upper(),size=15))
        for j,v in enumerate(vs):
            x=194+j*142
            # Diverging color by sign, intensity by absolute bps, fixed within figure.
            if v is None: color="#ddd6c8"
            else:
                base=(145,47,35) if v<0 else (29,110,87)
                a=.16+.72*abs(v)/cap
                color="#"+''.join(f"{round((1-a)*249+a*c):02x}" for c in base)
            body.append(f'<rect x="{x}" y="{y}" width="132" height="36" rx="3" fill="{color}"/>')
            body.append(text(x+66,y+23,num(v),"middle",15,"#fff" if v is not None and abs(v)/cap>.55 else "#342c22"))
    if not lines: body.append(text(30,140,"No successful historical inputs."))
    body.append(text(30,h-18,f"Red: negative · green: positive · color scale ±{cap:.3f} bps · —: no completed round trips",size=13))
    path.write_text("\n".join(body+["</svg>"]))


def capture_chart(path,live):
    h=150+len(live)*100
    body=svg_header(980,h,"Live feeds · collector wall-clock minus source time",
                    "Clock offset and venue timestamp semantics are included; not one-way network latency.")
    vals=[v for d in live for v in (d["wall_minus_source_ms"][k] for k in ("p50","p95","p99")) if v is not None]
    lo=min([0,*vals]);hi=max([1,*vals]); scale=lambda v:240+660*(v-lo)/(hi-lo)
    body.append(f'<line x1="{scale(0)}" x2="{scale(0)}" y1="88" y2="{h-36}" stroke="#968876"/>')
    for i,d in enumerate(live):
        y=100+i*100
        body.append(text(30,y+15,d["venue"],size=19))
        for j,k in enumerate(("p50","p95","p99")):
            v=d["wall_minus_source_ms"][k]
            yy=y+j*25
            body.append(text(160,yy+14,k,size=13))
            if v is not None:
                a,b=sorted((scale(0),scale(v)))
                body.append(f'<rect x="{a}" y="{yy}" width="{max(1,b-a)}" height="17" fill="{["#387969","#a17b35","#8d3f31"][j]}"/>')
                body.append(text(min(948,max(255,scale(v)+8)),yy+14,f"{v:.1f} ms",size=12))
    if not live: body.append(text(30,125,"No live capture passed validation."))
    body.append(text(30,h-15,"Source timestamps differ between venues; compare cautiously.",size=13))
    path.write_text("\n".join(body+["</svg>"]))


def report(inputs,out,run_url,commit):
    out.mkdir(parents=True,exist_ok=True)
    docs=[]
    for name in SOURCES:
        file=inputs/(name+".json")
        d=json.loads(file.read_text()) if file.exists() else dict(source=name,status="unavailable",reason="Missing result")
        if d["source"]!=name: raise ValueError("Incorrect input manifest")
        docs.append(d)
    history=[d for d in docs if d["status"]=="ok" and d["kind"]=="historical_lobster"]
    live=[d for d in docs if d["status"]=="ok" and d["kind"]=="live_capture"]
    all_data=dict(schema=1,run_url=run_url,code_commit=commit,sources=docs)
    (out/"results.json").write_text(json.dumps(all_data,indent=2,allow_nan=False)+"\n")
    if history:
        fields=["symbol","session","archive_sha256","matched","excluded"]+list(history[0]["results"][0])
        with (out/"results.csv").open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=fields)
            w.writeheader()
            for d in history:
                for r in d["results"]:
                    w.writerow({**{k:d[k] for k in fields[:5]},**r})
    else:
        (out/"results.csv").write_text("symbol,status\n")
    heatmap(out/"markout-100ms.svg",history,100)
    heatmap(out/"markout-1000ms.svg",history,1000)
    capture_chart(out/"capture-lag.svg",live)
    m=["# Rehoboam · Market microstructure results","",
       f"[Reproduction run]({run_url}) · [Source commit](https://github.com/Kulraj69/vivarium/commit/{commit}) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/MARKET_REPLAY.md)","",
       f"**{len(history)}/5 historical order books and {len(live)}/2 live feeds passed.** Raw market data is not redistributed.","",
       "## Source execution status","","| Source | Status | Events / updates | Coverage |","|---|---|---:|---|"]
    for d in docs:
        status=d["status"]
        if status!="ok":
            detail=str(d.get("reason","unknown")).replace("|","/").replace("\n"," ")
            m.append(f'| {d["source"]} | unavailable | — | {detail} |')
        elif d["kind"]=="historical_lobster":
            m.append(f'| {d["symbol"]} | passed | {d["events"]:,} | {d["session"]}; {d["matched"]:,} matched grid points; {d["excluded"]:,} excluded |')
        else:
            m.append(f'| {d["venue"]} | passed | {d["book_updates"]:,} | {d["capture_start_utc"]}; {d["duration_seconds"]:.1f}s; {d["integrity"]} |')
    m+=["","### Historical clock audit","","| Symbol | Rounded sub-ns values | Delayed regressions | Max regression (ns) |","|---|---:|---:|---:|"]
    for d in history:
        c=d.get("clock_adjustments",{})
        m.append(f'| {d["symbol"]} | {c.get("subnanosecond_rounded","—")} | {c.get("regressed_events","—")} | {c.get("max_regression_ns","—")} |')
    m+=["","Sub-ns timestamps are rounded upward; regressions of 1 ms or less are delayed to the prior watermark without reordering snapshots. Larger regressions are rejected.","","## Historical latency sweep",
        "", "NASDAQ LOBSTER depth-10 snapshots. All policies and delays use identical eligible decision points within each instrument. L1 uses quantity imbalance at the best quote; L10 sums the ten displayed levels. Both use fixed ±0.6 thresholds, 1-share hypothetical round trips, 100/1,000 ms holds and the five matched feed/order delays shown. Zero is the no-trade baseline.",
        "", "Amounts are **basis points per completed round trip**, not an account return. Hypothetical 0.5 bps per side; no additional slippage in this run. Size insufficiency is reported; unresolved exits are not priced. All quotes at each cutoff are as-of snapshots, not guaranteed fills.",
        "", "![100ms net markout heatmap](markout-100ms.svg)",
        "", "![1 second net markout heatmap](markout-1000ms.svg)",
        "", "### Execution quality at 100 ms hold / 10 ms per path",
        "", "| Instrument | Policy | Signals | Completed | Entry rejected | Exit unresolved | Gross bps/fill | Net bps/fill |",
        "|---|---|---:|---:|---:|---:|---:|---:|"]
    for d in history:
        for p in POLICIES:
            r=select(d,p,100,10)
            m.append(f'| {d["symbol"]} | {p.upper()} | {r["signals"]:,} | {r["filled"]:,} | {r["entry_rejected"]:,} | {r["exit_unresolved"]:,} | {num(r["gross_bps_per_fill"])} | {num(r["net_bps_per_fill"])} |')
    m+=["","## Live feed validation","",
        "![Live timestamp offset](capture-lag.svg)","",
        "| Venue | Timestamp samples | Negative offsets | p50 ms | p95 ms | p99 ms |","|---|---:|---:|---:|---:|---:|"]
    for d in live:
        r=d["wall_minus_source_ms"]
        m.append(f'| {d["venue"]} | {r["samples"]:,} | {r["negative"]:,} | {num(r["p50"])} | {num(r["p95"])} | {num(r["p99"])} |')
    m+=["","## Reproducibility and limitations","",
        "- [Machine-readable results](results.json) (includes archive/capture SHA-256, clock semantics, all hypotheses, and counts).",
        "- [All historical scenarios CSV](results.csv), including zero-fee and separate feed-only/outbound-only stress cases.",
        "- Same historical date across symbols; not an independent multi-day holdout. No fitted parameters and no claim of an edge.",
        "- Conditional markouts omit unresolved exits; per-grid outcome is null if any are unresolved. Staleness screening uses future completion availability, so this is a matched retrospective diagnostic, not a deployable strategy.",
        "- No queue simulation, resting orders, hidden liquidity, fees actually applicable to a user, short-locate assumptions, impact, colocation or real fills.",
        "- Capture measurements include clock offset, software overhead and source timestamp differences; short cloud samples do not characterize exchange latency. Missing feeds are not replaced with synthetic results."]
    (out/"README.md").write_text("\n".join(m)+"\n")
    print(f"{len(history)} historical inputs, {len(live)} live feeds validated")
    if not history:
        print("No successful historical data; report explicitly marks unavailability.")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("inputs",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--run-url",required=True)
    p.add_argument("--commit",required=True)
    a=p.parse_args()
    report(a.inputs,a.output,a.run_url,a.commit)
