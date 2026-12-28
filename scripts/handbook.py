"""Generate the portable research handbook from Markdown, charts and measured data."""
from pathlib import Path
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from vivarium_core.interface import apply_interface

doc = subprocess.check_output(['pandoc','docs/HFT.md','-f','gfm','-t','html5','--wrap=none'],cwd=root,text=True)
for path in (root/'docs/figures').glob('*.svg'):
    start=doc.index('<img src="figures/'+path.name+'"')
    end=doc.index('>',start)
    doc=doc[:start]+path.read_text()+doc[end+1:]
data=json.loads((root/'hft/example.json').read_text())
widget='''<section class="study" aria-label="Explore the recorded AAPL results">
<div class="between"><small>EXPLORE THE REPLAY</small><select id="horizon" aria-label="Horizon"><option value="100">100 ms ahead</option><option value="1000">1 second ahead</option></select></div>
<label for="delay">Simulated feed delay</label>
<div id="ticks"><span>0 ms</span><span>1 ms</span><span>10 ms</span><span>50 ms</span><span>100 ms</span></div>
<input type="range" min="0" max="4" step="1" value="0" id="delay">
<div id="reading" aria-live="polite"></div>
<p>Both estimates use the same 22,454 decision times. The slider selects measured cases without interpolation.</p></section>'''
doc=doc.replace('<table>', '<div class="scroll"><table>').replace('</table>','</table></div>')
doc=doc.replace('href="MARKET_REPLAY.md"', 'href="https://github.com/Kulraj69/vivarium/blob/main/docs/MARKET_REPLAY.md"')
loc=doc.index('<div class="scroll">',doc.index('How delay changes forecast error'))
doc=doc[:loc]+widget+doc[loc:]
html='''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#102b29"><title>Market research handbook · Rehoboam</title>
<style>
:root{--ink:#30261a;--wine:#872e21;--rule:#c9b698;--pine:#23594f}
*{box-sizing:border-box}body{background:#f8f1df;color:var(--ink);margin:0;border-top:5px solid var(--wine);font:17px/1.65 Arial,sans-serif}
a{color:var(--wine);text-underline-offset:4px}header,main{margin:auto;width:min(1240px,92%)}
header,.between,#ticks{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{border-bottom:4px double var(--ink);padding:16px 0;font:19px Georgia,serif}header b{letter-spacing:.16em}
main{display:grid;grid-template-columns:210px minmax(0,1fr);gap:5%;padding-top:34px;padding-bottom:120px}
nav{position:sticky;top:20px;align-self:start}nav a{display:block;padding:12px 0;border-bottom:1px solid var(--rule);text-decoration:none;font:18px/1.35 Georgia,serif}
h1,h2,h3{font-family:Georgia,serif;line-height:1.12;font-weight:400;text-wrap:balance}h1{font-size:clamp(39px,5vw,71px);letter-spacing:-.05em;margin:0 0 22px}h2{font-size:clamp(32px,3.3vw,49px);border-top:4px double var(--rule);margin-top:52px;padding-top:26px;letter-spacing:-.04em}h3{font-size:29px;color:var(--pine);margin-top:40px}
svg{width:100%;height:auto;border:1px solid var(--rule);display:block}p{max-width:80ch}article{min-width:0}nav a:hover{color:var(--pine);text-decoration:underline}
.scroll,pre{overflow-x:auto}table{border-collapse:collapse;font-size:15px;width:100%;min-width:620px}
td,th{text-align:left;vertical-align:top;padding:11px 10px;border-bottom:1px solid var(--rule)}th{color:var(--wine)}
pre{background:#233c34;color:#f8f1df;padding:20px;font-size:14px}code{font-family:ui-monospace,monospace}
.study{border:1px solid var(--rule);padding:22px;background:#fff9ec;margin:28px 0}
small{color:var(--wine);font:bold 12px/1.6 Arial;letter-spacing:.12em}select{color:var(--ink);background:transparent;font:17px Georgia;padding:8px;border:1px solid var(--rule)}
label{display:block;margin:12px 0 6px;font:22px Georgia}#ticks,.study p{font-size:14px}input{width:100%;accent-color:var(--wine);margin:12px 0}#reading{font:24px/1.4 Georgia;color:var(--pine)}
@media(max-width:820px){main{display:block}nav{position:static;margin-bottom:32px}nav a{display:inline-block;margin:0 14px 0 0;font-size:15px}body{font-size:16px}.study{padding:14px}header{font-size:16px}#reading{font-size:21px}article p:has(svg){overflow:auto}svg{min-width:640px}}
@media print{nav,header,.study{display:none}main{display:block;width:100%}body{background:white;font-size:12px}svg,table,pre{break-inside:avoid}pre{white-space:pre-wrap}a{color:inherit}}
</style>__DESK_HEAD__</head><body data-view="handbook">__DESK_HEADER__
<main><details class="contents" open><summary>Contents</summary><nav aria-label="Contents"></nav></details><article>'''+doc+'''</article></main>
<script>
const smallScreen=matchMedia('(max-width:820px)');
function setContents(){ document.querySelector('.contents').open=!smallScreen.matches }
setContents();smallScreen.addEventListener('change',setContents);
for(const h of document.querySelectorAll('article h2')){
 const a=document.createElement('a');a.href='#'+h.id;a.textContent=h.textContent;
 document.querySelector('main nav').append(a)
}
const results='''+json.dumps(data['results'])+''';
const delay=document.querySelector('#delay'),horizon=document.querySelector('#horizon');
function draw(){
 const row=results.filter(r=>r.horizon_ms===Number(horizon.value))[Number(delay.value)];
 delay.setAttribute('aria-valuetext',row.delay_ms+' milliseconds');
 document.querySelector('#reading').textContent='At '+row.delay_ms+' ms delay, midpoint error was '+row.mid_mae_cents.toFixed(4)+'¢ and microprice error was '+row.micro_mae_cents.toFixed(4)+'¢ per share.'
}
delay.oninput=draw;horizon.onchange=draw;draw()
</script></body></html>'''
(root/'demo/handbook.html').write_text(apply_interface(html, "handbook"), encoding="utf-8")
