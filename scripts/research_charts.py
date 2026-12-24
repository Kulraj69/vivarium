"""Rebuild the handbook's SVG charts from frozen, aggregate evidence. No downloads."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/figures'
INK, RED, PINE, GOLD, RULE, PAPER = '#31261d','#8e3229','#23594f','#95652b','#cab899','#fbf6e8'


def begin(number,title,sub,height):
    global parts
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}" role="img">',
           f'<title>{escape(title)}</title><desc>{escape(sub)}</desc>',
           f'<rect width="1120" height="{height}" fill="{PAPER}"/>']
    label(40,36,'REHOBOAM    /    PLATE '+number,14,RED)
    label(40,84,title,39,INK,serif=True)
    label(40,117,sub,18)
    line(40,138,1080,138,INK)


def label(x,y,t,size=17,c=INK,anchor='start',serif=False):
    font='Georgia, serif' if serif else 'Arial, sans-serif'
    parts.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{c}" text-anchor="{anchor}">{escape(str(t))}</text>')


def line(a,b,c,d,tone=RULE,width=1):
    parts.append(f'<path d="M{a:.2f} {b:.2f}L{c:.2f} {d:.2f}" stroke="{tone}" stroke-width="{width}"/>')


def rect(x,y,w,h,fill,stroke='none'):
    parts.append(f'<rect x="{x}" y="{y}" width="{w:.2f}" height="{h}" fill="{fill}" stroke="{stroke}"/>')


def write(name):
    (OUT/(name+'.svg')).write_text('\n'.join(parts+['</svg>','']))


def series(vals,col,x,y,mark=True):
    pts=' '.join(f'{x(i):.2f},{y(v):.2f}' for i,v in enumerate(vals))
    parts.append(f'<polyline points="{pts}" stroke="{col}" stroke-width="2.7" fill="none"/>')
    if mark:
        for i,v in enumerate(vals):
            parts.append(f'<circle cx="{x(i):.2f}" cy="{y(v):.2f}" r="4.5" fill="{col}"/>')


def oil():
    d=json.loads((ROOT/'rehoboam_examples/energy-ledger.json').read_text())['arms']
    s,f=[d[k]['replay'] for k in ('storage','flows')]
    assert [(r['target'],r['control'],r['y']) for r in s]==[(r['target'],r['control'],r['y']) for r in f]
    begin('I','Brent shocks across 104 weeks','Reconstructed forecasts, 27 Dec 2024 – 18 Dec 2026. The short marks above the chart are realized events.',660)
    x=lambda i:99+i*956/(len(s)-1)
    y=lambda v:406-v*214
    for p in (0,.25,.5,.75,1):
        label(82,y(p)+5,f'{p:.0%}',15,INK,'end')
        line(96,y(p),1056,y(p))
    for i,r in enumerate(s):
        if r['y']:
            line(x(i),159,x(i),178,GOLD,4)
    for i in [0,26,52,78,103]:
        label(x(i),433,s[i]['target'],15,INK,'middle')
    for k,rows,c in [('control',s,INK),('candidate',s,PINE),('candidate',f,RED)]:
        series([r[k] for r in rows],c,x,y,False)
    for i,(title,c,v) in enumerate([('Original',INK,s),('Storage',PINE,s),('Oil flows',RED,f)]):
        l=60+348*i
        losses=[(r['control' if i==0 else 'candidate']-r['y'])**2 for r in v]
        line(l,474,l+42,474,c,4)
        label(l+55,480,title,21,c)
        label(l,532,f'{sum(losses)/len(losses):.6f}',38,c,serif=True)
        label(l,561,'Mean Brier loss',16)
    line(40,588,1080,588)
    label(40,624,'24 threshold events. Lower loss is better. Revised data and overlapping weeks limit what this test can establish.',17)
    write('brent')


def boxes():
    begin('II','Separate clocks for market research','The event loop reads local records. A separate process refreshes slow context. Keep their clocks separate.',552)
    for row,items in enumerate([
        [('Quote snapshots','LOBSTER or fixture'),('Validate','Sequence and time'),('C++ features','Spread and microprice'),('Delay replay','100 ms and 1 s')],
        [('Public data','EIA and FRED'),('Issue ledger','Original and trials'),('Context snapshot','Expiry and event ID'),('Review','Reject stale context')]
    ]):
        y=194+row*153
        c=PINE if not row else RED
        label(42,y-13,'EVENT TIME' if not row else 'PUBLICATION TIME',14,c)
        for i,(a,b) in enumerate(items):
            x=42+267*i
            rect(x,y,231,96,'#fffaf0',c)
            label(x+14,y+38,a,24,c,serif=True)
            label(x+14,y+70,b,16)
            if i<3:
                line(x+231,y+48,x+264,y+48,c,1.7)
                line(x+255,y+42,x+264,y+48,c,1.7)
                line(x+255,y+54,x+264,y+48,c,1.7)
    label(42,500,'Boundary rule',22,RED,serif=True)
    label(205,500,'No network requests, weekly data lookups or trade submission in the C++ loop.',17)
    write('clocks')


def wire():
    begin('III','Reading the research screens','Wireframes for the live comparison and the proposed microstructure workbench. Boxes describe behavior.',710)
    for i,(title,sub) in enumerate([('A   /   Oil research','LIVE'),('B   /   Quote replay','PROPOSED UI')]):
        x=40+540*i
        rect(x,164,500,500,'#fffaf0',RULE)
        label(x+20,202,title,26,INK,serif=True)
        label(x+477,201,sub,14,PINE if i==0 else RED,'end')
        line(x+20,222,x+480,222)
        items=[('01   Target week','Open the original issue and check its dates.'),
               ('02   Matched estimates','Compare the original, storage and flows.'),
               ('03   Replay chart','Select a model and year. Export the rows.'),
               ('04   Source register','Filter inputs and inspect observation dates.')] if i==0 else [
               ('01   Session and instrument','Select an offline file and check its format.'),
               ('02   Data quality','Review gaps, crossed quotes and halts.'),
               ('03   Delay study','Compare errors on the same grid points.'),
               ('04   Reproduction log','Export build, timing and data provenance.')]
        for j,(a,b) in enumerate(items):
            y=239+j*101
            rect(x+20,y,460,83,'#f4ecd9')
            label(x+34,y+31,a,21,RED,serif=True)
            label(x+34,y+60,b,16)
    label(40,692,'The quote replay runs from the command line today. The web interface in B is a design proposal.',16)
    write('wireframes')


def delay():
    d=json.loads((ROOT/'hft/example.json').read_text())
    begin('IV','How delay changes forecast error','AAPL sample, 21 June 2012. Mean absolute error in US cents per share at matched one-second decision times.',603)
    for i,h in enumerate([100,1000]):
        rows=[v for v in d['results'] if v['horizon_ms']==h]
        left=105+530*i
        x=lambda j:left+j*105
        label(left-42,181,'100 ms ahead' if i==0 else '1 second ahead',26,INK,serif=True)
        vals=[r[k] for r in rows for k in ['micro_mae_cents','mid_mae_cents']]
        lo=min(vals); hi=max(vals); pad=max(.0001,(hi-lo)*.15)
        y=lambda v:427-207*(v-lo+pad)/(hi-lo+2*pad)
        for a in range(5):
            v=lo+(hi-lo)*a/4
            label(left-10,y(v)+5,f'{v:.3f}',14,INK,'end')
            line(left,y(v),left+420,y(v))
        for j,r in enumerate(rows):
            label(x(j),462,str(r['delay_ms'])+' ms',15,INK,'middle')
        for k,c in [('mid_mae_cents',RED),('micro_mae_cents',PINE)]:
            series([r[k] for r in rows],c,x,y)
    for i,(t,c) in enumerate([('Midpoint',RED),('Microprice',PINE)]):
        line(45+210*i,512,88+210*i,512,c,4)
        label(100+210*i,518,t,19,c)
    label(1075,517,'Simulated feed delay · categorical spacing',16,INK,'end')
    line(40,540,1080,540)
    label(40,574,f"{d['matched']:,} matched times. Panels use different vertical scales. One historical session cannot establish trading profitability.",16)
    write('delay')


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    oil()
    boxes()
    wire()
    delay()
