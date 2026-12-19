'use strict';
const Engine=(()=>{
const regions=[
 ['Himalayan foothills','India',31.4,77.1,1,1,'Mountain forests and fertile river valleys.'],
 ['Amazon basin','Brazil',-3,-60,1.25,1.35,'Frequent rainfall and fast orchard growth.'],
 ['Rift Valley','Kenya',0.5,36,0.84,0.7,'Dry spells make fishing more important.'],
 ['Alpine valleys','Switzerland',46.5,8.1,0.93,1.1,'Cooler seasons slow crop growth.'],
 ['Pacific Northwest','USA',46,-122,1.09,1.25,'Rain supports forests and crops.'],
 ['Southern Highlands','Australia',-34.6,150.3,0.8,0.82,'Shorter harvests and a dry summer.']
];
const goals={
 forage:['Gather food','Foraging','Forager','food gathered',50],
 fish:['Catch fish','Fishing','Fisher','fish caught',32],
 farm:['Grow crops','Farming','Farmer','crops harvested',60],
 chop:['Collect timber','Woodcutting','Forester','logs gathered',40],
 build:['Improve shelters','Building','Builder','repairs made',10],
 study:['Discover techniques','Researching','Scholar','discoveries',8],
 teach:['Share knowledge','Teaching','Mentor','lessons taught',10],
 explore:['Explore the valley','Exploring','Scout','sites surveyed',12],
 water:['Fetch water','Fetching water','Water carrier','water collected',60],
 quarry:['Quarry stone','Quarrying','Mason','stone gathered',40],
 herbs:['Gather herbs','Gathering herbs','Herbalist','herbs gathered',24],
 weave:['Collect fiber','Collecting fiber','Gatherer','fiber gathered',30],
 craft:['Make tools','Crafting','Artisan','tools made',10],
 heal:['Prepare remedies','Preparing remedies','Healer','remedies made',8],
 rest:['Regain energy','Resting'],eat:['Have a meal','Eating']
};
const actions=Object.keys(goals).slice(0,14),names=['Mira','Kai','Luna','Finn','Aria','Ezra','Sage','Theo','Nori','Rin','Juno','Atlas','Remy','Isla','Leo','Oak','Pia','Tara','Arun','Eli','Noa','Rio','Asha','Vale','Ina','Max','Zara','Bo','Odette','Nova','Alba','Eden'];
const places={
 orchard:[221,555,'Apple grove'],berry:[281,384,'Berry patch'],cliff:[362,686,'West ridge'],west:[339,460],w1:[358,387],e1:[539,387],ford:[527,457,'Riverbank'],falls:[568,334,'Waterfall'],fork:[714,391],path:[812,427],house:[991,425,'Longhouse'],green:[950,507,'Meadow'],farm:[1251,516,'East field'],turn:[1097,532],bend:[1061,669],cabin:[1199,802,'South cottage'],camp:[816,606,'Campfire'],logs:[644,626,'Timber yard'],lake:[543,709,'Fishing spot'],e2:[712,770],w2:[477,780],south:[427,850,'South grove'],oak:[948,768,'Old trail'],stone:[319,602,'Rock garden'],north:[661,494,'Wildflower field'],yard:[924,611,'Clearing'],meadow:[848,670,'Grassland'],bank:[327,526,'West bank']
};
for(const [k,[x,y,label]] of Object.entries({
 pass:[44,502,'East pass'],crossing:[300,505,'Mill road'],rise:[325,407,'Quarry road'],pit:[270,301,'Stone quarry'],mill:[635,546,'Watermill'],fork2:[540,554,'Mill junction'],lavender:[414,701,'Lavender farm'],bridge:[772,711,'Stone bridge'],east:[984,536,'East trail'],pond:[1170,422,'Lily pond'],citrus:[942,840,'Citrus grove'],lodge:[1270,877,'Lumber lodge']
}))places[k]=[1536+x,y,label];
places.gate=[1460,590,'East pass'];
const graph={};for(let id in places)graph[id]=[];
for(let chain of ['farm gate pass crossing rise pit','crossing fork2 mill','fork2 lavender bridge citrus lodge','bridge east pond', 'south w2 e2 oak cabin','w2 cliff stone orchard berry west w1 e1 falls','stone bank west','orchard bank','e1 ford north fork e1','falls fork path house turn farm','path green turn bend oak','green yard bend','yard camp logs north green','camp meadow oak','logs lake e2 meadow logs','yard meadow','camp north','yard turn','e2 logs','west orchard']){
 let p=chain.split(' ');for(let i=1;i<p.length;i++){graph[p[i-1]].push(p[i]);graph[p[i]].push(p[i-1])}}
const spots={water:['lake','ford','falls'],quarry:['stone','cliff'],herbs:['north','meadow'],weave:['bank','south'],craft:['logs','cabin'],heal:['house','camp'],forage:['orchard','berry','south'],fish:['ford','lake','falls'],farm:['farm'],chop:['logs','south','orchard'],build:['house','cabin'],study:['green','north','cabin'],teach:['camp','yard'],explore:['cliff','stone','oak','falls','north','bank','meadow'],rest:['house','cabin','meadow'],eat:['camp','house']};
const dist=(p,q)=>Math.hypot(p[0]-q[0],p[1]-q[1]);
function route(start,end){
 let costs={[start]:0},paths={[start]:[start]},q=[start];
 while(q.length){let a=q.shift();for(let b of graph[a]){let cost=costs[a]+dist(places[a],places[b]);if(cost<(costs[b]??Infinity)){costs[b]=cost;paths[b]=paths[a].concat(b);q.push(b)}}}
 return paths[end]
}
for(let [k,extra] of Object.entries({quarry:['pit'],water:['pond'],fish:['pond'],farm:['lavender'],forage:['citrus'],craft:['mill'],heal:['lavender'],chop:['lodge'],weave:['lavender'],herbs:['lavender'],study:['mill'],explore:['east','bridge','pit','pond'],rest:['lodge'],eat:['mill'],teach:['mill']}))spots[k].push(...extra);
function rnd(w){w.seed=(Math.imul(w.seed,1664525)+1013904223)>>>0;return w.seed/4294967296}
const pick=(w,arr)=>arr[Math.floor(rnd(w)*arr.length)],clamp=(x,a=0,b=100)=>Math.min(b,Math.max(a,x));
const day=w=>Math.floor(w.t/1440)+1;
const season=w=>(Math.floor((day(w)-1)/8)+(regions[w.region][2]<-10?2:0))%4;
const clock=t=>[Math.floor(t/60)%24,Math.floor(t)%60].map(n=>String(n).padStart(2,'0')).join(':');
const average=(w,get)=>Math.round(w.agents.reduce((sum,a)=>sum+get(a),0)/Math.max(1,w.agents.length));
function log(w,a,text,type='Life',location='Valley'){
 let e={id:++w.serial,t:w.t,agent:a?.id??null,name:a?.name||'World',text,type,location};
 w.events.unshift(e);w.events.length=Math.min(w.events.length,400);
 if(a){a.mem.unshift(e);a.mem.length=Math.min(a.mem.length,36);a.experiences++}
}
function spawn(w,parent=null,name='',goal='',start='camp'){
 let id=w.next++,gen=(parent?.gen||0)+1;
 let a={id,name:name||names[id%names.length]+(id>=names.length?' '+(Math.floor(id/names.length)+1):''),gen,parent:parent?.name||'',born:w.t,
 goal:goal|| (parent&&rnd(w)<.65?parent.goal:pick(w,actions)),energy:65+Math.floor(rnd(w)*34),hunger:61+Math.floor(rnd(w)*37),health:100,
 skills:{},scores:{},progress:0,completed:0,mem:[],experiences:0,explore:parent?clamp(parent.explore+(rnd(w)-.5)*.16,.04,.42):.1+rnd(w)*.23,
 lifespan:Math.floor(24+rnd(w)*18),at:start,offset:[0,0],relations:{},task:null,visits:{},decisions:0};
 for(let k of actions)a.skills[k]=parent?Math.floor(parent.skills[k]*.32):0;
 a.skills[a.goal]+=2;w.agents.push(a);w.generation=Math.max(w.generation,gen);
 log(w,a,parent?'inherited skills from '+parent.name:'joined the settlement','Life',places[start][2]);
 return a
}
function assign(w,a,k){
 if(!actions.includes(k)||k===a.goal)return;
 let old=a.goal;a.goal=k;a.progress=0;
 log(w,a,'changed goal to '+goals[k][0].toLowerCase(),'Goals',places[a.at][2]);
 return old
}
function snapshot(w){
 return {day:day(w),population:w.agents.length,health:average(w,a=>a.health),food:w.food,knowledge:w.knowledge,skill:average(w,a=>Object.values(a.skills).reduce((m,n)=>m+n,0)),goals:w.completed,generation:w.generation,wood:w.wood,shelter:w.shelter,...Object.fromEntries(Object.keys(supplies).map(k=>[k,w[k]]))}
}

const supplies={water:32,stone:8,herbs:4,fiber:6,tools:2,medicine:1};
const recipes={tools:{wood:3,stone:2,fiber:1},medicine:{herbs:3,water:2},well:{stone:18,wood:10,tools:2},granary:{wood:22,fiber:12,stone:8},garden:{water:14,herbs:8,fiber:6},irrigation:{stone:14,wood:16,tools:3}};
const buildings=['well','granary','garden','irrigation'];
function upgrade(w){
 for(const [key,v] of Object.entries(supplies))w[key]??=v;
 w.built??=[];
 for(let a of w.agents)for(let k of actions)a.skills[k]??=0;
 for(let h of w.history)for(let k in supplies)h[k]??=0;
 return w
}
const can=(w,key)=>Object.hasOwn(recipes,key)&&!w.built.includes(key)&&Object.entries(recipes[key]).every(([k,n])=>w[k]>=n);
function make(w,key){
 if(!can(w,key))return false;
 for(let [k,n] of Object.entries(recipes[key]))w[k]-=n;
 if(buildings.includes(key))w.built.push(key);else w[key]+=2;
 return true
}
function newWorld({region=0,count=8,seed=7823,richness=1,title='Earth 01'}={}){
 let w={...supplies,built:[],version:1,region,richness,originalSeed:seed,seed,t:0,title,serial:0,next:0,generation:1,food:count*7,wood:22,knowledge:0,shelter:70,weather:'Clear',agents:[],events:[],history:[],completed:0,births:0,deaths:0,fruit:70,crop:90,boost:0,models:0};
 let order=['forage','build','farm','fish','study','explore','chop','teach'];
 for(let i=0;i<count;i++){
 let a=spawn(w,null,'',(i<8?order[i]:actions[i%actions.length]),['orchard','house','farm','lake','north','cliff','logs','camp','pond','pit','lavender','bridge','mill','lodge'][i%14]);
 begin(w,a,a.goal,'First task',45+i*16)
 }
 w.history.push(snapshot(w));return w
}
function context(w){return w.weather==='Drought'?'dry':season(w)===3?'cold':w.weather==='Rain'?'wet':'mild'}
function options(w,a){
 return [...actions,'rest','eat'].filter(k=>!(k==='craft'&&!can(w,'tools')||k==='heal'&&!can(w,'medicine')||k==='build'&&w.wood<3||k==='teach'&&w.agents.length<2||k==='eat'&&w.food<2))
}
function choose(w,a){
 if(a.hunger<44&&w.food>=2)return ['eat','Hunger is high'];
 if(a.energy<26)return ['rest','Energy is low'];
 let food=w.food<w.agents.length*4||a.hunger<38,opts=options(w,a).filter(k=>actions.includes(k));
 let c=context(w);
 let scores=opts.map(k=>{
 let s=a.scores[c+k],value=s?s.q:0.5,habit=a.task?.k===k?.4:0;
 let u=(k===a.goal?1.9:0)+value*1.65+rnd(w)*1.3-habit;
 if(food&&['forage','fish','farm'].includes(k))u+=3.2;
 if(k==='chop'&&w.wood<7)u+=1.9;
 let need={water:w.agents.length*3,quarry:24,weave:18,herbs:15,craft:6,heal:4}[k];
 if(need){
 let stock=w[({quarry:'stone',weave:'fiber',craft:'tools',heal:'medicine'})[k]||k];
 let enroute=w.agents.filter(x=>x!==a&&x.task?.k===k).length;
 u+=stock<need?(k==='water'&&stock<w.agents.length?4:1.65)-enroute*1.25:-1.6;
 }
 if(a.goal==='craft'&&!can(w,'tools')&&((k==='quarry'&&w.stone<2)||(k==='weave'&&w.fiber<1)||(k==='chop'&&w.wood<3)))u+=2;
 if(a.goal==='heal'&&!can(w,'medicine')&&((k==='herbs'&&w.herbs<3)||(k==='water'&&w.water<2)))u+=2;
 if(k==='build')u+=w.shelter<40?2.6:w.shelter>=96?-1.3:0;
 if(k==='farm'&&w.crop<4||k==='forage'&&w.fruit<4)u-=2.6;
 return [k,u,s]});
 if(rnd(w)<a.explore&&!food){let key=pick(w,opts);return [key,'Trying a different action to learn its value']}
 let [k,,s]=scores.sort((a,b)=>b[1]-a[1])[0];
 return [k,k==='water'&&w.water<w.agents.length*3?'Refilling the village water supply':food&&['forage','fish','farm'].includes(k)?'The settlement needs food':k==='build'&&w.shelter<40?'Shelter needs repairs':k==='chop'&&w.wood<7?'Timber is running low':(k===a.goal?'Pursuing my goal':'Best estimated outcome')+(s?' · '+s.n+' previous attempts in '+c+' conditions':' · testing in '+c+' conditions')]
}
function begin(w,a,k,why,duration=0,model=false){
 let targets=spots[k].slice(),rank=targets.map(p=>[p,(a.visits[p]||0)*.1+w.agents.filter(b=>b!==a&&b.task?.to===p).length*.8+rnd(w)]);
 let to=rank.sort((a,b)=>a[1]-b[1])[0][0],path=route(a.at,to);
 let offset=[Math.round(rnd(w)*66-33),Math.round(rnd(w)*30-15)];
 let points=path.map(p=>places[p].slice(0,2));if(points.length===1)points.push(points[0].slice());
 for(let j=0;j<2;j++){points[0][j]+=a.offset[j];points.at(-1)[j]+=offset[j]}
 let distance=points.slice(1).reduce((v,p,i)=>v+dist(p,points[i]),0);
 let length=duration||Math.round((k==='rest'?167:k==='eat'?50:92)+rnd(w)*63+distance*.10);
 a.task={k,to,points,offset,distance,start:w.t,end:w.t+Math.ceil(length/5)*5,why,model};
 if(model){w.models++;a.decisions++;log(w,a,'chose '+goals[k][1].toLowerCase()+' with AI · '+why,'Goals',places[a.at][2])}
}
function position(a,t){
 let b=a.task,p=b.points,ratio=clamp((t-b.start)/((b.end-b.start)*clamp(b.distance/700,.33,.83)),0,1),rem=ratio*b.distance;
 for(let i=1;i<p.length;i++){let d=dist(p[i-1],p[i]);if(d>=rem&&d>0)return [p[i-1][0]+(p[i][0]-p[i-1][0])*rem/d,p[i-1][1]+(p[i][1]-p[i-1][1])*rem/d,ratio<1,p[i][0]<p[i-1][0]];rem-=d}
 return [...p.at(-1),false,false]
}
function complete(w,a){
 let {k,to,offset}=a.task;a.at=to;a.offset=offset;a.visits[to]=(a.visits[to]||0)+1;
 let loc=places[to][2],level=a.skills[k]||0;
 let power=(places[to][0]>1536?1.35:1)+Math.min(1.3,Math.sqrt(level)/8)+Math.min(.4,w.knowledge/400);
 let n=0,reward=0,text='',kind='Resources';
 if(k==='rest'){a.energy=clamp(a.energy+39+w.shelter*.22);a.health=clamp(a.health+5);log(w,a,'rested and regained energy','Life',loc);return}
 if(k==='eat'){
 if(w.food>=2){w.food-=2;a.hunger=clamp(a.hunger+53);a.health=clamp(a.health+6);text='ate a meal'}else text='found the pantry empty';
 log(w,a,text,'Life',loc);return
 }
 a.energy=clamp(a.energy-8-Math.floor(rnd(w)*7));let roll=rnd(w);
 if(['chop','quarry','farm'].includes(k)&&w.tools>0){power*=1.3;if(roll<.12)w.tools--}
 switch(k){
 case 'water':case 'quarry':case 'weave':case 'herbs':{
 let key=({quarry:'stone',weave:'fiber'})[k]||k;
 n=Math.ceil((2+roll*3)*power*(k==='water'?(w.weather==='Drought'?1:2):1));
 w[key]+=n;reward=Math.min(1,n/6);text='gathered '+n+' '+key;break}
 case 'craft':case 'heal':{
 let key=k==='craft'?'tools':'medicine';
 n=make(w,key)?2:0;reward=n/2;text=n?(k==='craft'?'made two tools':'prepared two remedies'):'ran short of ingredients';break}

 case 'forage':case 'farm':case 'fish':{
 let stock=k==='farm'?'crop':k==='forage'?'fruit':'';
 let amount=Math.max(1,Math.round((1.4+roll*3)*power*(k==='fish'?.85:1)*(k==='fish'&&w.weather==='Drought'?.4:1)));
 n=stock?Math.min(amount,Math.floor(w[stock])):amount;if(stock)w[stock]-=n;w.food+=n;reward=n/5;
 text=n?(k==='farm'?'harvested '+n+' crops':k==='fish'?'caught '+n+' fish':'gathered '+n+' apples'):'found no ripe '+(k==='farm'?'crops':'fruit');break}
 case 'chop':n=Math.round((2+roll*3)*power);w.wood+=n;text='collected '+n+' logs';reward=n/6;break;
 case 'build':if(w.wood>=3){w.wood-=3;w.shelter=clamp(w.shelter+Math.round(6*power));text='reinforced the '+(to==='house'?'longhouse':'cottage');n=1;reward=1}else text='needed more timber';break;
 case 'study':n=roll<.53*power?1:0;w.knowledge+=n;reward=n;kind='Learning';text=n?'discovered a '+pick(w,['planting','fishing','carpentry','foraging'])+' technique':'studied the local habitat';break;
 case 'explore':n=1;reward=a.visits[to]===1?1:.45;kind='Learning';text=a.visits[to]===1?'mapped the '+loc.toLowerCase():'surveyed the '+loc.toLowerCase();if(roll<.3){w.knowledge++;text+=' and gained insight'}break;
 case 'teach':{
 let b=pick(w,w.agents.filter(b=>a!==b));if(!b){text='looked for a student';break}
 let skill=actions.filter(k=>k!=='teach').sort((x,y)=>(a.skills[y]-b.skills[y])-(a.skills[x]-b.skills[x]))[0];
 if(a.skills[skill]<=b.skills[skill])skill='teach';
 b.skills[skill]++;a.relations[b.id]=(a.relations[b.id]||0)+1;b.relations[a.id]=(b.relations[a.id]||0)+1;
 let subject=skill==='teach'?'mentoring':goals[skill][1].toLowerCase();
 log(w,b,'learned '+subject+' from '+a.name,'Learning',loc);
 n=1;w.knowledge++;reward=1;kind='Learning';text=skill==='teach'?'coached '+b.name+' on mentoring':'taught '+b.name+' '+subject;break}
 }
 let key=context(w)+k,s=a.scores[key]??={q:0,n:0};
 s.q+= (Math.min(1.5,reward)-s.q)/Math.min(10,++s.n);
 a.skills[k]+=n?1:0;log(w,a,text,kind,loc);
 if(k===a.goal){
 a.progress+=n;let limit=goals[k][4];if(a.progress>=limit){a.progress-=limit;w.completed++;a.completed++;
 log(w,a,'met a goal · '+goals[k][0],'Goals',loc);a.explore=clamp(a.explore*.97,.04,.42)}
 }
}
function plan(w,a){
 let p=a.advice;delete a.advice;
 if(p&&a.energy>=20&&a.hunger>=28&&options(w,a).includes(p.action))begin(w,a,p.action,p.reason,0,true);
 else begin(w,a,...choose(w,a))
}
function tick(w){
 w.t+=5;let d=day(w),r=regions[w.region];
 if(w.boost&&w.t>=w.boost){w.boost=0;w.weather='Clear'}
 if(w.t%1440===0){
 let roll=rnd(w);w.weather=w.boost>w.t?'Drought':roll<.2*r[5]?'Rain':roll<.2*r[5]+.12/r[5]?'Drought':'Clear';
 let rain=w.weather==='Rain'?12:0;
 w.water+=rain+(w.built.includes('well')?18:0);
 if(w.built.includes('garden'))w.herbs+=5;
 let cost=w.agents.length*(w.weather==='Drought'?3:2);
 if(w.water<cost){for(let a of w.agents)a.health=clamp(a.health-15);log(w,null,'Water shortage reduced village health','Resources','Water store')}
 w.water=Math.max(0,w.water-cost);
 for(let a of w.agents.slice().sort((a,b)=>a.health-b.health))if(a.health<90&&a.health>0&&w.medicine){w.medicine--;a.health=clamp(a.health+22);log(w,a,'used a herbal remedy','Life','Longhouse')}
 w.food=Math.floor(w.food*(w.built.includes('granary')?.95:.82));w.wood=Math.min(500,Math.floor(w.wood*.96));
 w.shelter=clamp(w.shelter-10-(w.weather==='Rain'?7:0));
 if(w.agents.length>=2&&w.agents.length<24&&d%3===0&&w.food>=w.agents.length*3&&w.shelter>=20){
 let adults=w.agents.filter(a=>w.t-a.born>=2880&&a.health>50);
 if(adults.length){let p=pick(w,adults.sort((a,b)=>b.completed-a.completed).slice(0,Math.ceil(adults.length/2)));
 let a=spawn(w,p,'','','house');w.births++;w.food-=5;plan(w,a)}
 }
 log(w,null,'Day '+d+' begins · '+w.weather,'Life',r[0]);w.history.push(snapshot(w));if(w.history.length>366)w.history.shift()
 }
 let growth=w.richness*r[4]*[1.1,1,.85,.46][season(w)]*(w.weather==='Drought'?.07:w.weather==='Rain'?1.35:1);
 w.crop=Math.min(100,w.crop+growth*.083+(w.built.includes('irrigation')&&w.water>0?.07:0));w.fruit=Math.min(85,w.fruit+growth*.063);
 for(let a of w.agents.slice()){
 a.hunger=clamp(a.hunger-.43);a.health=clamp(a.health+(a.hunger<3?-.65:a.hunger<20?-.09:a.hunger>52?.026:0)-(w.shelter<16?.08:0)-(a.energy<5?.09:0)-(w.weather==='Drought'?.035:0));
 if(a.health<=0||w.t-a.born>=a.lifespan*1440){w.deaths++;w.agents.splice(w.agents.indexOf(a),1);log(w,a,a.health<=0?'died from poor health':'reached the end of life','Life',places[a.at][2]);continue}
 if(w.t>=a.task.end){complete(w,a);plan(w,a)}
 }
}
function advance(w,steps){for(let i=0;i<steps&&w.agents.length;i++)tick(w);return w}
function intervene(w,change){
 if(change==='drought'){w.weather='Drought';w.boost=w.t+4320;w.crop*=.22;w.fruit*=.22}
 if(change==='shortage')w.food=Math.floor(w.food/10);
 if(change==='relief'){w.crop=100;w.fruit=85}
 if(change==='growth')w.richness=Math.min(w.richness*2,10);
 if(change==='normal')w.richness=1;
}
function compare(w,change){
 return [false,true].map(apply=>{
  const clone=JSON.parse(JSON.stringify(w));
  for(const a of clone.agents)delete a.advice;
  if(apply)intervene(clone,change);
  return snapshot(advance(clone,864))
 })
}
return {supplies,recipes,buildings,make,can,upgrade,newWorld,advance,intervene,compare,goals,regions,actions,places,position,day,clock,average,season,snapshot,assign,log,spawn,plan,options,context,clamp}
})();
if(typeof module!=='undefined')module.exports=Engine;
