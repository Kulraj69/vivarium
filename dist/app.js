'use strict';
function icon(name,size=19,fill=false){
 return '<svg aria-hidden="true" viewBox="0 0 24 24" width="'+size+'" height="'+size+'" fill="'+(fill?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">'+icons[name]+'</svg>'
}
const esc=v=>String(v).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const btn=(cmd,content,css='subtle',data='')=>'<button type="button" class="'+css+'" data-do="'+cmd+'" '+data+'>'+content+'</button>';
const options=(list,val)=>list.map(([k,v])=>'<option value="'+esc(k)+'" '+(k==val?'selected':'')+'>'+esc(v)+'</option>').join('');
const fields=(caption,name,list,val)=>'<label class="field">'+caption+'<select id="'+name+'">'+options(list,val)+'</select></label>';
const goalList=E.actions.map(k=>[k,E.goals[k][0]]),regList=E.regions.map((r,i)=>[i,r[0]+', '+r[1]]),types=['All events','Resources','Learning','Goals','Life'];
let w,playing=true,speed=1,tab='World',modal='',filter='All events',selectedId=null,subtab='Overview',lastFeed='',lastPop='',lastTime=performance.now(),acc=0,fx=0,muted=true,sound,toastTimer;
const dlg=$('dialog'),storage='vivarium-earth-v1',localServer=['localhost','127.0.0.1'].includes(location.hostname)&&location.port==='8787';
let ai={type:'builtin',model:'llama3.2',endpoint:'http://localhost:11434/api/chat',status:'',limit:20,used:0},busy=false,controller,previousCall=-Infinity;
try{
 let save=JSON.parse(localStorage.getItem(storage));
 if(save?.w?.version===1){w=E.upgrade(save.w);layers={...layers,...save.layers};playing=save.playing;speed=save.speed;for(let a of w.agents)delete a.advice}
}catch{}
if(!w)w=E.advance(E.newWorld({seed:42,count:14}),112);
const timeLabel=()=> 'Day '+E.day(w)+' · '+E.clock(w.t);
const agent=id=>w.agents.find(a=>a.id===Number(id));
function toast(msg){$('toast').textContent=msg;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,3100)}
let failedSave=false;
function persist(){
 try{localStorage.setItem(storage,JSON.stringify({w,layers,playing,speed}))}
 catch{if(!failedSave)toast('Browser storage unavailable. Export a save in settings.');failedSave=true}
}
function soundIcon(){
 $('audio').innerHTML=icon(muted?'VolumeX':'Volume2',20);$('audio').title=muted?'Enable sound':'Mute sound';$('audio').setAttribute('aria-label',$('audio').title)
}
function ping(tone=440){
 if(muted||!sound)return;
 let start=sound.currentTime;
 for(let [n,f] of [tone,tone*1.5].entries()){
 let o=sound.createOscillator(),g=sound.createGain();o.type='sine';o.frequency.value=f;g.gain.setValueAtTime(.0001,start+n*.08);g.gain.exponentialRampToValueAtTime(.044,start+n*.08+.02);g.gain.exponentialRampToValueAtTime(.0001,start+n*.08+.44);o.connect(g).connect(sound.destination);o.start(start+n*.08);o.stop(start+n*.08+.5)}
}
function header(){
 $('brand').innerHTML=pixel('logo',38)+'Vivarium';
 document.querySelectorAll('i[data-icon]').forEach(n=>n.outerHTML=icon(n.dataset.icon,19));
 $('nav').innerHTML=['World','Agents','Resources','Insights'].map((n,i)=>btn(n.toLowerCase(),icon(['Globe','UsersRound','PackagePlus','ChartNoAxesCombined'][i],19)+n,n===tab?'selected':'',n===tab?'aria-current="page"':'')).join('');
 soundIcon();brainIcon()
}
function brainIcon(){
 let status=ai.type==='builtin'?'Built-in AI':ai.status?'AI fallback':ai.type==='ollama'?'Ollama':'Model API';
 $('model').classList.toggle('error',!!ai.status);$('model').innerHTML=icon('BrainCircuit',19)+'<span>'+status+'</span>'+icon('ChevronDown',15);$('model').title=ai.status||'Configure agent intelligence';$('model').setAttribute('aria-label',status+' settings')
}
function controls(){
 let s=playing&&w.agents.length;
 $('worldbtn').innerHTML=pixel('earth',23)+esc(w.title)+icon('ChevronDown',16)+'<span class="divider"></span><span class="live '+(s?'':'paused')+'"><span class="dot"></span>'+(s?'Live':w.agents.length?'Paused':'Ended')+'</span>';
 $('playback').innerHTML=btn('play',icon(s?'Pause':'Play',18,true),'','id="play" title="'+(s?'Pause':'Resume')+' (Space)" aria-label="'+(s?'Pause':'Resume')+'"')+'<span class="divider"></span>'+[1,2,5,10].map(v=>btn('speed',v+'×',speed===v?'selected':'','data-id="'+v+'" aria-pressed="'+(speed===v)+'"')).join('')+'<span class="divider"></span>'+btn('step',icon('SkipForward',17),'','title="Advance one hour and pause" aria-label="Advance one hour"');
}
function calendar(){
 let s=E.season(w),night=w.t%1440>=1200||w.t%1440<360;
 $('calendar').innerHTML='Day '+E.day(w)+'<span class="divider"></span><span class="calpart">'+(w.weather==='Rain'?icon('CloudRain',18):night?icon('Moon',17):pixel('sun',19))+E.clock(w.t)+'</span><span class="divider sepseason"></span><span class="calpart"><span class="season">'+icon(['Sprout','Sun','Leaf','Snowflake'][s],16)+'</span>'+['Spring','Summer','Autumn','Winter'][s]+'</span>';
 $('calendar').title=w.weather+' · '+E.regions[w.region][0];light()
}
const format=v=>v>=10000?(v/1000).toFixed(1)+'k':v.toLocaleString('en-US');
function stats(){
 $('metrics').innerHTML=[['people','Population',w.agents.length],['apple','Food',w.food],['wood','Wood',w.wood],['book','Knowledge',w.knowledge]].map(([img,caption,v])=>'<div class="stat">'+pixel(img,34)+'<div><span>'+caption+'</span><b>'+format(v)+'</b></div></div>').join('')
}
function eventHtml(e,long=false){
 let exists=e.agent!==null&&agent(e.agent),tag=exists?'button':'div';
 return '<'+tag+' class="feeditem" '+(exists?'data-do="agent" data-id="'+e.agent+'"':'')+'>'+(e.agent===null?pixel('earth',36):face(e.agent,38))+'<div><b style="color:'+(e.agent===null?'var(--green)':pigment(e.agent))+'">'+esc(e.name)+'</b> '+esc(e.text)+'<small>'+icon('MapPin',12)+esc(e.location)+(long?' · Day '+(Math.floor(e.t/1440)+1):'')+'</small></div><time>'+E.clock(e.t)+'</time></'+tag+'>'
}
function feed(force=false){
 if(tab!=='World')return;
 let key=w.serial+'/'+filter+'/'+$('feed').clientHeight;
 if(key===lastFeed&&!force)return;lastFeed=key;
 let f=$('feed'),list=w.events.filter(e=>filter==='All events'||e.type===filter);
 $('filter').classList.toggle('on',filter!=='All events');
 let n=Math.max(1,Math.floor(f.clientHeight/71));
 f.innerHTML=list.slice(0,n).map(e=>eventHtml(e)).join('')||'<p class="empty">Waiting for '+filter.toLowerCase()+' events.</p>';
 while(f.children.length>1&&f.scrollHeight>f.clientHeight+1)f.lastChild.remove()
}
function update(force=false){
 let key=w.agents.map(a=>a.id).join(',');
 if(key!==lastPop||force){lastPop=key;actors();controls()}
 if(tab==='World'){calendar();stats();feed(force)}
 else if(force||w.t%60===0||tab==='Agents'&&w.t%15===0)pages();
 if(!w.agents.length&&playing){playing=false;controls();toast('The settlement is empty. Add an agent or start a new world.')}
}
const bar=(v,c='var(--action)')=>'<div class="bar"><span style="width:'+E.clamp(v)+'%;background:'+c+'"></span></div>';
function goalBar(a){
 let g=E.goals[a.goal];
 return '<div class="row"><h3>'+esc(g[0])+'</h3><small>'+a.progress+' / '+g[4]+'</small></div>'+bar(a.progress/g[4]*100)
}
function page(name){
 tab=name;header();$('world').hidden=name!=='World';$('page').hidden=name==='World';closePops();window.scrollTo(0,0);if(tab==='World')layout();update(true)
}
function graph(label,key,color){
 let points=[...w.history.slice(-30),E.snapshot(w)],values=points.map(p=>p[key]),max=Math.max(...values,1),last=points.at(-1)[key],delta=last-values[0];
 let d=values.map((v,i)=>(i===0?'M':'L')+i*480/(values.length-1)+','+(116-v*103/max)).join('');
 return '<div class="panel chunk"><div class="row"><h2>'+label+'</h2><span class="big" style="color:'+color+'">'+format(last)+'</span></div><svg role="img" aria-label="'+label+' from '+values[0]+' to '+last+'" class="chart" viewBox="0 0 480 124"><defs><linearGradient id="'+key+'" x1="0" x2="0" y1="0" y2="1"><stop stop-color="'+color+'" stop-opacity=".24"/><stop offset="1" stop-color="'+color+'" stop-opacity="0"/></linearGradient></defs><path d="M0,14h480 M0,48h480 M0,82h480 M0,116h480" stroke="#343642" stroke-dasharray="4 5"/><path d="'+d+' L480 116 L0 116 Z" fill="url(#'+key+')"/><path d="'+d+'" fill="none" stroke="'+color+'" stroke-width="2.7" stroke-linejoin="round"/>'+values.map((v,i)=>'<circle cx="'+i*480/(values.length-1)+'" cy="'+(116-v*103/max)+'" fill="'+color+'" r="3"><title>Day '+points[i].day+' · '+v+'</title></circle>').join('')+'</svg><div class="row"><small>Day '+points[0].day+'</small><small>'+(delta>0?'+':'')+delta+' over period</small><small>Now</small></div></div>'
}
function pages(){
 let p=$('page');
 if(tab==='Resources'){inventory(p);return}
 if(tab==='Agents'){
 p.innerHTML='<div class="pagehead row"><div><h1>Agents</h1><p>'+w.agents.length+' inhabitants · Generation '+w.generation+' · '+timeLabel()+'</p></div><div class="inline">'+btn('play',icon(playing?'Pause':'Play',16)+(playing?'Pause':'Resume'))+btn('add',icon('Plus',17)+'Add agent','primary')+'</div></div><div class="cards">'+w.agents.map(a=>btn('agent','<div class="row"><div class="inline">'+face(a.id,48)+'<div><h2 style="color:'+pigment(a.id)+'">'+esc(a.name)+'</h2><small>'+E.goals[a.goal][2]+' · Gen '+a.gen+'</small></div></div>'+icon('ChevronRight',17)+'</div><div class="spaced">'+goalBar(a)+'</div><p>'+icon('Activity',16)+' &nbsp;'+E.goals[a.task.k][1]+' · '+a.experiences+' memories formed</p>','panel card','data-id="'+a.id+'"')).join('')+'</div>';return}
 p.innerHTML='<div class="pagehead row"><div><h1>Insights</h1><p>'+esc(w.title)+' · '+timeLabel()+' · Daily snapshots and current values</p></div><div class="inline">'+btn('experiment',icon('SlidersHorizontal',17)+'Experiment')+btn('csv',icon('Download',17)+'Export CSV','primary')+'</div></div><div class="charts">'+graph('Population','population','#89dcb4')+graph('Average skill points','skill','#bca7fd')+graph('Food supply','food','#f8b58b')+graph('Knowledge','knowledge','#81c5ff')+graph('Water reserves','water','#75d5ff')+graph('Tools','tools','#e0cc83')+'<div class="panel chunk"><h2>Generations</h2>'+[['Highest generation',w.generation],['Births',w.births],['Deaths',w.deaths],['Goals achieved',w.completed],['Model decisions',w.models]].map(([k,v])=>'<div class="row listrow"><span>'+k+'</span><b>'+v+'</b></div>').join('')+'</div><div class="panel chunk"><h2>Habitat</h2>'+[['Weather',w.weather],['Shelter quality',w.shelter+'%'],['Orchard stock',Math.floor(w.fruit)+' / 85'],['Field stock',Math.floor(w.crop)+' / 100'],['Average health',E.average(w,a=>a.health)+'%']].map(([k,v])=>'<div class="row listrow"><span>'+k+'</span><b>'+v+'</b></div>').join('')+'</div></div><p class="foot">Charts show up to 30 daily snapshots. Skill points measure successful practice and lessons. Knowledge counts discoveries and shared lessons.</p>'
}
function closePops(){$('layerbox').hidden=true;$('filters').hidden=true}
function show(kind,title,body){
 closePops();modal=kind;
 $('content').innerHTML='<div class="row modalhead"><h2 id="modalTitle">'+title+'</h2>'+btn('close',icon('X'),'icon','aria-label="Close"')+'</div><div class="body">'+body+'</div>';
 dlg.setAttribute('aria-labelledby','modalTitle');if(!dlg.open)dlg.showModal();dlg.scrollTop=0
}
function close(){modal='';dlg.close();lastTime=performance.now();update(true);persist()}
dlg.oncancel=e=>{e.preventDefault();close()};
dlg.onclick=e=>{if(e.target===dlg)close()};
function history(){
 show('history','Activity history','<div class="split">'+fields('Event type','ht',types.map(k=>[k,k]),filter)+fields('Agent','ha',[['all','Everyone'],...Array.from(new Map(w.events.filter(e=>e.agent!==null).map(e=>[e.agent,e.name])))],'all')+'</div><div class="shortlist" id="loglist"></div><p>Showing the most recent 400 world events. Time pauses while this window is open.</p>');
 function refresh(){let cat=$('ht').value,id=$('ha').value;$('loglist').innerHTML=w.events.filter(e=>(cat==='All events'||e.type===cat)&&(id==='all'||e.agent===Number(id))).map(e=>eventHtml(e,true)).join('')||'<p class="empty">No matching events.</p>'}
 $('ht').onchange=$('ha').onchange=refresh;refresh()
}
function inspect(id,choice='Overview'){
 let a=agent(id);if(!a)return;selectedId=a.id;subtab=choice;
 let g=E.goals[a.goal],k=a.task.k;
 let top='<div class="identity row"><div class="inline">'+face(a.id,56)+'<div><h2 style="color:'+pigment(id)+'">'+esc(a.name)+'</h2><small>'+g[2]+' · Gen '+a.gen+' · '+Math.floor((w.t-a.born)/1440)+' days old</small></div></div>'+btn('locate',icon('Crosshair',16)+'Locate')+'</div><div class="tabs">'+['Overview','Memory','Learning'].map(v=>btn('detail',v,v===choice?'selected':'','data-id="'+v+'"')).join('')+'</div>';
 let detail='';
 if(choice==='Overview'){
 detail='<div class="section"><div class="row"><h3>'+E.goals[k][1]+' · '+E.places[a.task.to][2]+'</h3></div><p>'+esc(a.task.why)+'</p><p class="purple">'+(a.task.model?'Model decision':'Built-in decision')+' · '+E.clock(a.task.end)+' finish</p></div><div>'+goalBar(a)+'<div class="row spaced"><small>'+g[3]+' · '+a.completed+' goals met</small>'+btn('goal',icon('Pencil',14)+'Change goal','purple')+'</div></div><div>'+[['Health',a.health,'#75dda5'],['Energy',a.energy,'#fcd383'],['Fullness',a.hunger,'#97bafa']].map(([k,v,c])=>'<div class="listrow"><div class="row">'+k+'<small>'+Math.round(v)+'%</small></div>'+bar(v,c)+'</div>').join('')+'</div>'
 }else if(choice==='Memory'){
 detail='<p>'+a.experiences+' memories formed. The latest 36 are kept, with longer-term results stored under Learning.</p><div class="shortlist">'+a.mem.map(e=>'<div class="listrow">'+esc(a.name)+' '+esc(e.text)+'<small>Day '+(Math.floor(e.t/1440)+1)+' · '+E.clock(e.t)+' · '+esc(e.location)+'</small></div>').join('')+'</div>'
 }else{
 detail='<div class="section"><h3>'+esc(a.parent?'Descendant of '+a.parent:'Founding generation')+'</h3><p>Explores unfamiliar actions '+Math.round(a.explore*100)+'% of the time when needs are met. '+a.decisions+' model decisions so far.</p></div><div><h3>Skills and experience</h3><p>Scores estimate rewards in '+E.context(w)+' conditions. Higher scores make an action more likely.</p>'+E.actions.slice().sort((x,y)=>a.skills[y]-a.skills[x]).map(k=>{
 let s=a.scores[E.context(w)+k];return '<div class="listrow row"><div>'+E.goals[k][1]+'<small>'+(s?s.n+(s.n===1?' try · ':' tries · ')+s.q.toFixed(2)+' estimated reward':'No trials in these conditions')+'</small></div><b>'+a.skills[k]+(a.skills[k]===1?' pt':' pts')+'</b></div>'}).join('')+'</div><h3>Learning partners</h3><div>'+Object.entries(a.relations).map(([id,n])=>'<div class="row listrow">'+esc(agent(id)?.name||'Former agent '+id)+'<small>'+n+(n===1?' shared lesson':' shared lessons')+'</small></div>').join('')+(Object.keys(a.relations).length?'':'<p>No lessons shared yet.</p>')+'</div>'
 }
 show('agent','Agent profile',top+detail)
}
function goalChange(){
 let a=agent(selectedId);show('goal','Change goal',fields('Goal for '+esc(a.name),'goal',goalList,a.goal)+'<p>A new goal resets progress toward the current target. Skills and memories carry over. The agent finishes its current task first.</p>'+btn('applygoal','Set goal','primary'))
}
function addAgent(){
 if(w.agents.length>=24)return show('limit','Population limit','<p>This valley supports 24 agents. A place will open when an agent dies.</p>');
 show('add','Add agent','<label class="field">Name<input id="newname" maxlength="14" placeholder="Enter a name" autocomplete="off"></label>'+fields('Goal','newgoal',goalList,'study')+'<p class="notice" id="err" hidden></p>'+btn('createagent','Add to world','primary'))
}
function earth(){
 let r=E.regions[w.region];
 show('earth',esc(w.title),'<canvas width="820" height="426" id="earthmap" aria-label="Rotatable Earth with the active habitat marked"></canvas><div><h2>'+r[0]+', '+r[1]+'</h2><p>'+r[6]+' Drag the globe to rotate it.</p></div><p>One valley is active at a time. Its latitude and climate affect the seasons and harvests. The village map is illustrative.</p><div class="flex">'+btn('experiment',icon('SlidersHorizontal',17)+'Experiment')+btn('new',icon('Globe',17)+'New world','primary')+'</div>');globe(w.region)
}
function newWorld(){
 show('new','New world','<label class="field">World name<input maxlength="16" id="title" value="Earth 02"></label>'+fields('Habitat','region',regList,w.region)+'<p id="regioninfo">'+E.regions[w.region][6]+'</p><div class="split"><label class="field">Agents (2–20)<input type="number" min="2" max="20" value="14" id="count"></label><label class="field">Seed<input type="number" value="42" min="1" max="99999999" id="seed"></label></div>'+fields('Resource growth','rich',[[.45,'Scarce'],[1,'Normal'],[1.6,'Abundant']],1)+'<p class="notice" id="warning">Starting a new world replaces the current simulation on this device. Export a save to keep it.</p><div class="flex">'+btn('save','Export save')+btn('start','Replace world','primary')+'</div>');
 $('region').onchange=()=>$('regioninfo').textContent=E.regions[+$('region').value][6]
}
function experiment(){
 show('experiment','Run an experiment','<p>'+timeLabel()+' · '+w.weather+' · '+w.food+' food remaining. Choose one change, then track its impact in Insights.</p>'+fields('Intervention','change',[['drought','Drought · three days'],['shortage','Remove 90% of stored food'],['relief','Restore crops and fruit'],['growth','Double resource growth'],['normal','Restore normal growth']],'drought')+'<div id="comparison" class="section"></div><p>Both forecasts use a copy of this world with built-in AI. Applying the change affects your live world immediately. The forecast leaves it untouched.</p>'+btn('applychange','Apply change','primary'));
 function compare(){
 let [base,trial]=E.compare(w,$('change').value);
 $('comparison').innerHTML='<h3>Three-day forecast</h3><div class="comparison spaced"><small>Metric</small><small>Unchanged</small><small>With change</small>'+[['Food','food'],['Health','health'],['Population','population'],['Knowledge','knowledge'],['Water','water'],['Tools','tools'],['Goals met','goals']].map(([name,k])=>'<span>'+name+'</span><span>'+base[k]+(k==='health'?'%':'')+'</span><b class="purple">'+trial[k]+(k==='health'?'%':'')+'</b>').join('')+'</div>'
 }
 $('change').onchange=compare;compare()
}
function settings(){
 show('settings','Simulation settings','<div><h3>'+esc(w.title)+' · '+timeLabel()+'</h3><p>Runs while this tab is active. Progress saves in this browser. Opening a panel pauses time.</p></div><div class="flex">'+btn('earth',icon('Globe',16)+'Habitat')+btn('model',icon('BrainCircuit',16)+'Agent AI')+'</div>'+btn('experiment',icon('SlidersHorizontal',16)+'Run an experiment')+'<div><h3>Save and restore</h3><p>Export a snapshot to move the settlement between browsers or to a local model.</p></div><div class="flex">'+btn('save',icon('Download',16)+'Export save')+btn('load',icon('Upload',16)+'Import save')+'</div><input type="file" id="file" accept=".json" hidden><div class="section"><h3>Life cycle</h3><p>Eight days make a season. Every third day, a healthy settlement can welcome a descendant. It inherits part of a successful parent’s skill set and a slightly altered exploration rate. Life spans range from 24 to 41 days. The valley holds up to 24 inhabitants.</p></div>'+btn('new',icon('Plus',16)+'New world','primary')+'<p><a href="licenses.txt" target="_blank" rel="noopener">Credits and licenses</a></p>');
 $('file').onchange=restore
}
function model(){
 show('model','Agent intelligence',fields('Decision engine','provider',[['builtin','Built-in AI'],['ollama','Ollama'],['api','OpenAI-compatible API']],ai.type)+'<div id="modeldetails" style="display:contents"></div>');
 function fill(){
 let type=$('provider').value;
 let info=type==='builtin'?'<p>Each agent weighs hunger, energy, its goal and the results of past actions. Occasionally it tries something new. This runs in your browser without a language model.</p>':'<p>The model receives each agent’s goal, needs, local conditions and recent memories. It suggests the next action, subject to survival needs. If a request fails, built-in decisions take over.</p>';
 if(type!=='builtin'){
 if(!localServer){
 info+='<div class="section"><h3>Run locally with '+(type==='ollama'?'Ollama':'an API')+'</h3><p>Download the local edition, unzip it and open a terminal in its folder. '+(type==='ollama'?'Start Ollama with an installed model.':'Set VIVARIUM_API_URL and VIVARIUM_API_KEY as described in README.md.')+'</p><br><code>python3 server.py</code><p>Open http://127.0.0.1:8787, import your save in Settings, then select the model here. Credentials stay on your machine.</p></div><div class="flex">'+btn('save','Export save')+'<a download class="primary inline" href="Vivarium.zip">'+icon('Download',16)+'Local edition</a></div>';
 }else{
 info+='<label class="field">Model name<input id="modelname" maxlength="96" value="'+esc(ai.type===type?ai.model:type==='ollama'?'llama3.2':'')+'" placeholder="Model identifier"></label>'+fields('Request budget per session','budget',[[5,'5 requests'],[20,'20 requests'],[100,'100 requests'],[500,'500 requests']],ai.limit)+'<p>One request per agent, in rotation, at most every 8 seconds. API charges may apply. A test request is sent when connecting. Reloading returns to built-in AI.</p>'+(ai.type===type?'<p>'+ai.used+' of '+ai.limit+' requests used.</p>':'')+'<p class="notice" id="aierr">'+esc(ai.status)+'</p>';
 }}
 $('modeldetails').innerHTML=info+(type==='builtin'||localServer?btn('connect',type==='builtin'?'Use built-in AI':'Test and connect','primary','id="connect"'):'')
 }
 $('provider').onchange=fill;fill()
}
function stopAI(){
 controller?.abort();controller=null;busy=false;for(let a of w.agents)delete a.advice;
 ai={...ai,type:'builtin',status:'',used:0};brainIcon()
}
async function callModel(a,config,signal){
 let state={supplies:Object.fromEntries(Object.keys(E.supplies).map(k=>[k,w[k]])),buildings:w.built,name:a.name,goal:E.goals[a.goal][0],progress:a.progress,target:E.goals[a.goal][4],energy:a.energy,fullness:Math.round(a.hunger),food:w.food,wood:w.wood,shelter:w.shelter,crops:Math.floor(w.crop),fruit:Math.floor(w.fruit),weather:w.weather,skills:a.skills,recent:a.mem.slice(0,6).map(e=>e.text),actions:E.options(w,a)};
 let res=await fetch('/decision',{method:'POST',signal,headers:{'Content-Type':'application/json'},body:JSON.stringify({type:config.type,model:config.model,state})});
 if(!res.ok)throw Error('No valid response. Check your local server, credentials and model name.');
 let obj=await res.json();if(!state.actions.includes(obj.action)||typeof obj.reason!=='string'||!obj.reason.trim())throw Error('The model did not return a valid action.');
 return {action:obj.action,reason:obj.reason.trim().slice(0,150)}
}
async function connect(){
 let type=$('provider').value;stopAI();
 if(type==='builtin'){close();toast('Built-in AI enabled');return}
 if(!localServer||!w.agents.length){$('aierr').textContent='Add an agent to test the connection.';return}
 let name=$('modelname').value.trim();if(!name){$('aierr').textContent='Enter an installed model name.';return}
 let cfg={type,model:name,status:'',limit:+$('budget').value,used:1},button=$('connect'),a=w.agents[0];
 button.disabled=true;button.textContent='Testing connection…';controller=new AbortController();
 let control=controller;
 try{
 let advice=await callModel(a,cfg,control.signal);
 if(!button.isConnected||!dlg.open||controller!==control||$('provider').value!==type)return;
 ai=cfg;a.advice=advice;previousCall=performance.now();brainIcon();close();toast('Connected to '+name)
 }catch(e){if(button.isConnected&&$('aierr')){$('aierr').textContent=e.message;button.disabled=false;button.textContent='Try again'}}
}
async function consider(now){
 if(ai.type==='builtin'||busy||ai.status||!w.agents.length||now-previousCall<8000)return;
 if(ai.used>=ai.limit){ai.status='Request limit reached. Reconnect to start another session.';brainIcon();return}
 let a=w.agents[ai.used%w.agents.length];if(a.advice)return;
 busy=true;previousCall=now;controller=new AbortController();let config=ai;config.used++;
 try{let p=await callModel(a,config,controller.signal);if(ai===config&&agent(a.id)===a)a.advice=p}
 catch(e){if(ai===config){ai.status=e.message;brainIcon();toast('Model unavailable. Using built-in AI.')}}
 finally{if(ai===config)busy=false}
}
function fileOut(data,name,type){
 let link=document.createElement('a');link.href=URL.createObjectURL(new Blob([data],{type}));link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
function save(){fileOut(JSON.stringify(w),'Vivarium-day-'+E.day(w)+'.json','application/json')}
function csv(){
 let data=w.history.concat(E.snapshot(w));fileOut([Object.keys(data[0]).join(','),...data.map(p=>Object.values(p).join(','))].join('\n'),'Vivarium-progress.csv','text/csv')
}
let pending;
async function restore(){
 try{
 let f=$('file').files[0];if(!f||f.size>3e6)throw Error();
 let s=JSON.parse(await f.text());
 if(s.version!==1||typeof s.title!=='string'||!Number.isInteger(s.region)||!E.regions[s.region]||!Array.isArray(s.agents)||s.agents.length>24||!Array.isArray(s.events)||!Array.isArray(s.history)||!s.history.length)throw Error();
 let base=E.newWorld({count:2});
 function valid(sample,v){
 for(let [k,x] of Object.entries(sample)){
 if(typeof x==='number'&&!Number.isFinite(v[k])||typeof x==='string'&&typeof v[k]!=='string'||Array.isArray(x)&&!Array.isArray(v[k]))throw Error()
 }}
 E.upgrade(s);if(!Array.isArray(s.built)||s.built.some(k=>!E.buildings.includes(k)))throw Error();valid(base,s);if(!['Clear','Drought','Rain'].includes(s.weather)||s.history.length>366||s.events.length>400||s.t<0||s.t%5!==0)throw Error();
 for(let h of s.history){valid(base.history[0],h);if(Object.keys(h).join(',')!==Object.keys(base.history[0]).join(','))throw Error()}
 for(let a of s.agents){
 valid(base.agents[0],a);valid(base.agents[0].skills,a.skills);valid(base.agents[0].task,a.task);
 if(!Number.isInteger(a.id)||a.id<0||!E.actions.includes(a.goal)||!Object.hasOwn(E.goals,a.task.k)||!Object.hasOwn(E.places,a.task.to)||!Object.hasOwn(E.places,a.at)||!a.task.points.every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite))||!a.scores||!a.visits||!a.relations)throw Error();
 for(let n of Object.values(a.relations))if(!Number.isFinite(n))throw Error();
 for(let v of Object.values(a.scores))if(!Number.isFinite(v.n)||!Number.isFinite(v.q))throw Error();
 delete a.advice
 }
 for(let e of s.events.concat(s.agents.flatMap(a=>a.mem)))if(!Number.isFinite(e.t)||e.agent!==null&&!Number.isInteger(e.agent))throw Error();
 E.advance(structuredClone(s),288);pending=s;
 show('restore','Restore world','<p>Replace this settlement with '+esc(s.title)+' from day '+E.day(s)+'? It contains '+s.agents.length+' living agents.</p><div class="flex">'+btn('save','Export current')+btn('restore','Replace world','primary')+'</div>')
 }catch{show('bad','Import failed','<p>Select a valid Vivarium JSON save. Your world is unchanged.</p>')}
}
function replace(next){
 stopAI();district=0;w=next;filter='All events';speed=1;playing=w.agents.length>0;acc=0;resetView();close();page('World');persist()
}
function startWorld(){
 let count=+$('count').value,seed=+$('seed').value,title=$('title').value.trim();
 if(!title||!Number.isInteger(count)||count<2||count>20||!Number.isInteger(seed)||seed<1||seed>99999999){$('warning').textContent='Enter a name, 2–20 agents and a seed from 1 to 99999999.';return}
 replace(E.newWorld({count,seed,title,region:+$('region').value,richness:+$('rich').value}))
}
function applyChange(){
 let change=$('change').value,description=$('change').selectedOptions[0].text;
 E.intervene(w,change);
 E.log(w,null,description,'Resources','Experiment');close();toast(description)
}
function toggle(){if(!w.agents.length){addAgent();return}playing=!playing;controls();if(tab!=='World')pages();persist()}
const commands={
 district:()=>{district=1-district;resetView();renderDistrict()},resources:()=>page('Resources'),make:key=>{if(E.make(w,key)){let label=labels[key][0];E.log(w,null,(w.built.includes(key)?'Built the ':'Crafted two ')+label.toLowerCase(),'Resources','Workshop');persist();ping();toast(label+' ready')}pages()},world:()=>page('World'),agents:()=>page('Agents'),insights:()=>page('Insights'),agent:id=>inspect(+id),detail:id=>inspect(selectedId,id),history,settings,model,earth,experiment,applychange:applyChange,new:newWorld,start:startWorld,
 close,play:toggle,save,load:()=>$('file').click(),restore:()=>replace(pending),csv,goal:goalChange,connect,
 applygoal:()=>{E.assign(w,agent(selectedId),$('goal').value);delete agent(selectedId).advice;inspect(selectedId);persist()},
 add:addAgent,createagent:()=>{
 let name=$('newname').value.trim();
 if(!name||w.agents.some(a=>a.name.toLowerCase()===name.toLowerCase())){$('err').hidden=false;$('err').textContent='Enter a unique name.';return}
 let a=E.spawn(w,null,name,$('newgoal').value);E.plan(w,a);close();inspect(a.id)
 },
 locate:()=>{close();page('World');focus=selectedId;magnify(1.7);toast('Following '+agent(selectedId).name+' · drag to stop')},
 audio:()=>{muted=!muted;if(!muted){sound??=new AudioContext();sound.resume();ping()}soundIcon()},
 in:()=>magnify(zoom+.25),out:()=>magnify(zoom-.25),center:resetView,expand,
 speed:id=>{speed=+id;if(w.agents.length)playing=true;controls();persist()},
 step:()=>{playing=false;acc=0;E.advance(w,12);update(true);persist()},
 layers:()=>{let l=$('layerbox');l.hidden=!l.hidden;l.innerHTML=[['names','Agent names'],['places','Landmarks'],['night','Day and night']].map(([k,v])=>'<label>'+v+'<input type="checkbox" data-layer="'+k+'" '+(layers[k]?'checked':'')+'></label>').join('')},
 filter:()=>{let l=$('filters');l.hidden=!l.hidden;l.innerHTML=types.map(k=>btn('setfilter',k+(k===filter?icon('Check',16):''),'','data-id="'+k+'"')).join('')},
 setfilter:id=>{filter=id;closePops();feed(true)}
};
document.addEventListener('click',e=>{
 let b=e.target.closest('[data-do]');
 if(!e.target.closest('.pop')&&!['filter','layers'].includes(b?.dataset.do))closePops();
 if(b&&commands[b.dataset.do])commands[b.dataset.do](b.dataset.id)
});
$('layerbox').onchange=e=>{layers[e.target.dataset.layer]=e.target.checked;actors();light();persist()};
document.onkeydown=e=>{
 if(dlg.open)return;
 if(e.key==='Escape'){closePops();if(stage.classList.contains('expanded'))expand();else resetView()}
 if(e.code==='Space'&&e.target.tagName!=='BUTTON'){e.preventDefault();toggle()}
};
function frame(now){
 let elapsed=Math.min(200,now-lastTime);lastTime=now;
 if(!dlg.open&&!document.hidden){
 if(playing&&w.agents.length){
 acc+=elapsed*.011*speed;fx+=elapsed*.001;
 if(acc>=5){let n=Math.floor(acc/5);acc-=n*5;let serial=w.serial;E.advance(w,n);if(serial!==w.serial&&speed<=2)ping(315+w.serial%4*55);update()}
 consider(now)
 }
 if(tab==='World'){drawActors(w.t+acc);if(now-lastArt>65){ambient(fx);lastArt=now}}
 }
 requestAnimationFrame(frame)
}
let lastArt=0;
new ResizeObserver(()=>feed(true)).observe($('feed'));
document.addEventListener('visibilitychange',persist);window.addEventListener('pagehide',persist);setInterval(persist,3000);
header();layout();update(true);drawActors(w.t);requestAnimationFrame(frame);

const labels={
 water:['Water','CloudRain','#7dcaff','River crews refill the supply. Rain adds 12 units at dawn.'],
 stone:['Stone','Pickaxe','#bbc1d8','Masons quarry stone at the west ridge and rock garden.'],
 fiber:['Fiber','Wheat','#f3c77c','Gatherers collect plants along the bank and south grove.'],
 herbs:['Herbs','Sprout','#81de9e','Herbalists gather plants in the meadow and flower field.'],
 tools:['Tools','Hammer','#ffb487','Boosts farming, quarrying and logging by 30%. Each use has a 12% chance of wearing out a tool.'],
 medicine:['Remedies','Heart','#ff93ae','At dawn, each dose restores up to 22 health to a resident below 90% health.'],
 well:['Well','CloudRain','#7dcaff','Adds 18 water every morning, even during droughts.'],
 granary:['Granary','House','#f3c77c','Cuts daily food spoilage from 18% to 5%.'],
 garden:['Herb garden','Leaf','#81de9e','Grows five herbs every morning.'],
 irrigation:['Irrigation','Wheat','#bba5ff','Adds up to 20 extra crops per day while water remains.']
};
function inventory(p){
 let cost=w.agents.length*(w.weather==='Drought'?3:2);
 let html='<div class="row pagehead"><div><h1>Resources</h1><p>'+timeLabel()+' · '+w.weather+' · '+w.wood+' wood · '+w.food+' food</p></div>'+btn('play',icon(playing?'Pause':'Play',16)+(playing?'Pause':'Resume'))+'</div>';
 html+='<div class="cards">'+Object.entries(labels).map(([k,[name,img,c,desc]])=>{
 let built=w.built.includes(k),recipe=E.recipes[k];
 return '<div class="panel chunk supply"><div class="row"><h2 class="inline" style="color:'+c+'">'+icon(img,21)+name+'</h2>'+(built?'<span style="color:var(--green)">Active</span>':w[k]!=null?'<b class="big">'+format(w[k])+'</b>':'')+'</div><p>'+desc+'</p>'+
 (k==='water'?'<small class="'+(cost>w.water?'notice':'')+'">Daily demand · '+cost+' water</small>':'')+
 (recipe&&!built?'<div class="inline needs">'+Object.entries(recipe).map(([key,n])=>'<small class="'+(w[key]<n?'notice':'')+'">'+n+' '+key+'</small>').join('')+'</div>'+btn('make',E.buildings.includes(k)?'Build':'Craft two','subtle','data-id="'+k+'" '+(E.can(w,k)?'':'disabled')):'')+'</div>'
 }).join('')+'</div><p class="foot">Orange ingredients are in short supply. Change an agent’s goal to prioritize gathering or crafting. Buildings last for the rest of this world.</p>';
 p.innerHTML=html
}
