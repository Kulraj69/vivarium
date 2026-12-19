'use strict';
const $=id=>document.getElementById(id);
const E=Engine,stage=$('stage'),effects=$('effects').getContext('2d');
let district=0;
let terrainKey='';
function renderDistrict(){
 let key=district+'-'+w.built.join();
 if(terrainKey===key)return;terrainKey=key;
 let c=$('artwork').getContext('2d');c.setTransform(1.5,0,0,1.5,0,0);
 let seed=91+district,rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
 const stroke=(pts,col,width=1,fill='')=>{
 c.beginPath();for(let [x,y] of pts)c.lineTo(x,y);c.lineWidth=width;c.strokeStyle=col;if(fill){c.fillStyle=fill;c.fill()}c.stroke()
 };
 let {sin,cos,exp}=Math;
 const hills=district?[[210,126,202,185],[785,24,150,170],[1560,325,210,250],[273,1030,140,160],[897,1033,138,170]]:[[36,170,214,266],[765,70,183,175],[1320,16,246,237],[1550,785,195,195],[182,805,120,170],[1080,1096,191,210]];
 c.fillStyle='#101921';c.fillRect(0,0,1536,1024);
 for(let y=-10;y<1310;y+=5){
 let pts=[];
 for(let x=-5;x<=1545;x+=5){
 let a=x+19*sin(x/65+y/41)+14*cos(y/34-x/87),b=y+18*sin(x/73-y/59)+9*cos(x/40+y/69);
 let h=0;for(let [u,v,z,r] of hills)h+=z*exp(-((a-u)**2+(b-v)**2)/(r*r));
 pts.push([x,y-h*(1+.086*sin(x/49+y/75))*.79-6*sin(a/72+b/39)-3*cos(x/28+y/31)])
 }
 let fill=c.createLinearGradient(0,y-175,0,y+8);fill.addColorStop(0,'#455264');fill.addColorStop(.66,'#24313d');fill.addColorStop(1,'#111923');
 stroke([...pts,[1540,1400],[-5,1400]],'#0000',0.7,fill);stroke(pts,y%25===0?'#92a6b85e':'#92a6b833',.95)
 }
 for(let x=16;x<1536;x+=32)for(let y=16;y<1024;y+=32){c.fillStyle='#b0d2ef35';c.fillRect(x,y,1.7,1.7)}
 for(let i=0;i<23000;i++){c.fillStyle=rand()>.5?'#c8f2ff14':'#080b1880';c.fillRect(rand()*1536,rand()*1024,1.4,1.4)}
 let river=new Path2D(district?'M1320 -60C1160 190 1480 257 1130 327S1070 522 799 595S719 816 527 1090':'M540 -60C651 259 318 227 423 461S376 591 581 765S768 900 733 1110');
 c.lineCap='round';c.lineJoin='round';
 for(let [width,color] of [[131,'#35caff0b'],[111,'#5fe7ff19'],[95,'#68dfff92'],[92,'#102d41'],[78,'#184057'],[74,'#0d334c'],[48,'#0c2e48'],[2,'#53c2fe55']]){
 c.strokeStyle=color;c.lineWidth=width;c.stroke(river)}
 c.setLineDash([2,13]);c.lineWidth=4;c.strokeStyle='#57dafa';c.stroke(river);c.setLineDash([]);
 for(let [x,y] of district?[[658,697]]:[[442,389],[596,770]]){
 c.fillStyle='#192735';c.fillRect(x-68,y-19,136,38);
 for(let n=-68;n<69;n+=8)stroke([[x+n,y-18],[x+n,y+18]],'#54778a',2);
 for(let v of [-18,18])stroke([[x-68,y+v],[x+68,y+v]],'#8cc4d9',2)
 }
 for(let [u,v] of district?[[102,670],[1500,790],[735,290],[1082,953],[41,358],[490,412]]:[[175,360],[190,620],[1453,352],[1360,851],[728,318],[356,904],[1047,924]]){
 for(let i=0;i<29;i++){
 let x=u+rand()*240-120,y=v+rand()*112-56,h=19+rand()*58;
 stroke([[x,y],[x,y-h]],'#55707a',1.4);
 for(let a=0;a<3;a++){let b=y-a*h*.19-6;
 stroke([[x-h*.21,b],[x,b-h*.56],[x+h*.21,b],[x,b+4],[x-h*.21,b]],'#54727f',.9,'#112531');stroke([[x,b-h*.56],[x,b+4],[x+h*.21,b]],'#364957',.8,'#203643')}
 }}
 function house(x,y,r=1){
 c.save();c.translate(x,y);c.scale(r,r);c.shadowColor='#53ffdc';c.shadowBlur=6;
 const wire=(pts,f)=>stroke(pts,'#77e4df',1.7,f||'');
 wire([[-60,-36],[11,-56],[61,-27],[61,12],[-12,30],[-60,6],[-60,-36]],'#0a2129e6');
 wire([[-60,-36],[-35,-59],[-12,-14],[61,-27],[37,-76],[-35,-59],[-12,-14],[-60,-36]],'#17424cbb');
 wire([[-12,-14],[-12,30]]);wire([[-44,14],[-44,-11],[-29,-4],[-29,21]]);
 for(let i=0;i<4;i++){let u=i*16;wire([[u,3-u*.21],[u,-8-u*.21],[u+10,-10-u*.21],[u+10,1-u*.21],[u,3-u*.21]]);wire([[u-27,-61-u*.21],[u-4,-16-u*.21]])}
 c.restore()
 }
 if(district){house(674,477,1.4);house(1317,803);house(206,658,.65)}
 else{house(993,340,1.24);house(1190,730,.85)}
 for(let [i,key] of ['well','garden','irrigation','granary'].entries())if(!district&&w.built.includes(key))house(816+i*124,244,.57);
 for(let k of district?['pit','lavender','pond','citrus','lodge']:['orchard','farm','logs','camp','stone','south']){
 let [x,y,label]=E.places[k];x-=1536*district;
 c.strokeStyle='#8bd0d395';c.lineWidth=1.4;
 for(let s of [19,27]){c.beginPath();c.ellipse(x,y,s,s*.45,0,0,7);c.stroke()}
 c.fillStyle='#aecccc';c.font='600 16px Inter, sans-serif';c.textAlign='center';c.fillText(label.toUpperCase(),x,y+34);
 }
}
let zoom=1,pan=[0,0],drag=null,view={},layers={names:true,places:false,night:true},focus=null;
function layout(){
 let W=stage.clientWidth,H=stage.clientHeight;
 let width=Math.max(W,H*1.16)*zoom,height=Math.max(H,W*.55)*zoom;
 let lim=[(width-W)/2,(height-H)/2];pan=pan.map((x,i)=>E.clamp(x,-lim[i],lim[i]));
 view={W,H,x:(W-width)/2+pan[0],y:(H-height)/2+pan[1],u:width/1536,v:height/1024};
 $('terrain').style.cssText='width:'+width+'px;height:'+height+'px;transform:translate('+view.x+'px,'+view.y+'px)';
 for(let b of ['in','out'])document.querySelector('[data-do="'+b+'"]').disabled=b==='in'?zoom>=2.5:zoom<=1;
}
function magnify(v){let z=E.clamp(v,1,2.5);pan=pan.map(n=>n*z/zoom);zoom=z;layout()}
function resetView(){focus=null;zoom=1;pan=[0,0];layout()}
function expand(){
 let full=stage.classList.toggle('expanded');$('expand').innerHTML=icon(full?'Minimize':'Maximize');$('expand').title=full?'Exit expanded view':'Expand map';$('expand').setAttribute('aria-label',$('expand').title);resetView()
}
stage.onwheel=e=>{if(e.ctrlKey)return;e.preventDefault();magnify(zoom+(e.deltaY>0?-.16:.16))};
stage.onpointerdown=e=>{if(e.target.closest('button,.glass,.pop'))return;focus=null;drag=[e.clientX,e.clientY,...pan];stage.setPointerCapture(e.pointerId);stage.classList.add('drag')};
stage.onpointermove=e=>{if(!drag)return;pan=[drag[2]+e.clientX-drag[0],drag[3]+e.clientY-drag[1]];layout()};
stage.onpointerup=stage.onpointercancel=()=>{drag=null;stage.classList.remove('drag')};
new ResizeObserver(layout).observe(stage);
function actors(){
 $('characters').innerHTML=w.agents.map(a=>'<button class="actor" data-do="agent" data-id="'+a.id+'" aria-label="Inspect '+esc(a.name)+'" id="actor'+a.id+'"><span class="name" style="--tone:'+pigment(a.id)+'">'+esc(a.name)+'</span><img class="sprite" draggable="false" alt="" src="'+sprite(a.id)+'"></button>').join('')+
 (layers.places?['house','farm','camp','orchard','cabin','cliff','south','falls','logs','pond','pit','mill','lodge','citrus','lavender','bridge'].map(k=>'<div class="sitepoint" data-place="'+k+'">'+icon('MapPin',14)+E.places[k][2]+'</div>').join(''):'')
}
function drawActors(t){
 let pts=w.agents.map(a=>[a,...E.position(a,t)]);
 if(focus!==null){
  let p=pts.find(p=>p[0].id===focus);
  if(p){district=Number(p[1]>=1536);pan=[(768-p[1]+district*1536)*view.u,(512-p[2])*view.v];layout()}else focus=null
 }
 renderDistrict();
 const eastCount=pts.filter(p=>p[1]>=1536).length;
 const status='Village · '+(pts.length-eastCount)+'    /    Mill · '+eastCount;
 if($('district').dataset.status!==status||$('district').dataset.active!=district){
 $('district').dataset.status=status;$('district').dataset.active=district;
 $('district').innerHTML='<span class="'+(!district?'active':'')+'">Village · '+(pts.length-eastCount)+'</span><span class="'+(district?'active':'')+'">Mill · '+eastCount+'</span>';
 }
 let {W,H,x,y,u,v}=view;
 let size=E.clamp(Math.min(W/15,H/11),47,73)*Math.sqrt(zoom),placed=[];
 pts.sort((a,b)=>a[2]-b[2]);
 for(let [a,px,py,moving,left] of pts){
 let el=$('actor'+a.id);if(!el)continue;
 el.hidden=Number(px>=1536)!==district;if(el.hidden)continue;px-=district*1536;let xx=px*u+x,yy=py*v+y,off=0,vy=0;
 let gap=Math.min(76,size*1.1);
 for(let q=0;q<18&&placed.some(([i,j])=>Math.abs(xx+off-i)<gap&&Math.abs(yy+vy-j)<size*1.05);q++){
 off=(q%2?1:-1)*gap*(1+Math.floor((q%4)/2));vy=q<4?0:q<8?size*1.02:-size*1.02;
 }
 xx+=off;yy+=vy;placed.push([xx,yy]);
 let phase=Math.floor(t/(moving?3:14)+a.id);
 el.style.cssText='left:'+xx+'px;top:'+yy+'px;width:'+size*1.03+'px;height:'+size+'px;--tone:'+pigment(a.id)+';z-index:'+Math.round(py/15);
 let sp=el.lastChild,frame=moving?1+phase%2:0;
 if(sp.dataset.frame!=frame){sp.src=sprite(a.id,false,frame);sp.dataset.frame=frame}
 sp.style.transform='translateY('+(phase%2?(moving?-3:-1):0)+'px) scaleX('+(left?-1:1)+')';
 el.firstChild.hidden=!layers.names;
 }
 if(layers.places)for(let m of document.querySelectorAll('.sitepoint')){
 let p=E.places[m.dataset.place];m.hidden=Number(p[0]>=1536)!==district;m.style.left=x+(p[0]-1536*district)*u+'px';m.style.top=y+p[1]*v-10+'px'
 }
}
function ambient(t){
 const c=effects;c.clearRect(0,0,1536,1024);
 for(let a of w.agents){
 let [x,y,moving]=E.position(a,w.t+acc),col=pigment(a.id);
 if(!moving||Number(x>=1536)!==district)continue;
 c.save();c.translate(-district*1536,0);c.shadowBlur=9;c.shadowColor=col;
 let p=a.task.points,d=a.task.distance*E.clamp((w.t+acc-a.task.start)/((a.task.end-a.task.start)*E.clamp(a.task.distance/700,.33,.83)),0,1);
 let i=1;for(;i<p.length-1;i++){let l=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]);if(d<l)break;d-=l}
 c.beginPath();c.moveTo(x,y);for(;i<p.length;i++)c.lineTo(...p[i]);
 c.setLineDash([2,12]);c.lineDashOffset=-t*17;c.lineWidth=3.7;c.lineCap='round';c.strokeStyle=col;c.stroke();
 c.setLineDash([]);c.beginPath();c.ellipse(...p.at(-1),14,6,0,0,7);c.stroke();c.restore()
 }
 if(w.weather==='Rain'||E.season(w)===3){c.fillStyle='#c5ebff66';for(let i=0;i<220;i++)c.fillRect((i*197+t*15)%1536,(i*109+t*170)%1024,2,w.weather==='Rain'?11:3)}
}
function light(){
 let h=w.t%1440/60;$('light').style.background=layers.night&&(h<6||h>=20)?'#0908334a':w.weather==='Drought'?'#994d151c':'transparent'
}
function globe(region){
 let cv=$('earthmap'),ctx=cv.getContext('2d'),land=new Image(),r=E.regions[region],rot=r[3]*Math.PI/180,tilt=r[2]*Math.PI/180,mask;
 land.onload=()=>{
  let buf=document.createElement('canvas');buf.width=1440;buf.height=720;let c=buf.getContext('2d');c.drawImage(land,0,0);mask=c.getImageData(0,0,1440,720).data;paint()
 };land.src='land.png';
 function paint(){
 if(!mask)return;
 let {width:W,height:H}=cv;ctx.clearRect(0,0,W,H);let R=H*.442;
 ctx.fillStyle='#d4dcf578';for(let i=0;i<120;i++)ctx.fillRect((i*453.43)%W,(i*i*19.76)%H,i%3+1,2);
 ctx.beginPath();ctx.arc(W/2,H/2,R,0,Math.PI*2);ctx.fillStyle='#184c79';ctx.shadowColor='#3995e3';ctx.shadowBlur=29;ctx.fill();ctx.shadowBlur=0;
 for(let i=-R;i<R;i+=3)for(let j=-R;j<R;j+=3){
 let x=i/R,y=-j/R,z=Math.sqrt(1-x*x-y*y);if(isNaN(z))continue;
 let lat=Math.asin(y*Math.cos(tilt)+z*Math.sin(tilt))*180/Math.PI,lon=(Math.atan2(x,z*Math.cos(tilt)-y*Math.sin(tilt))+rot)*180/Math.PI;
 let index=(Math.floor((lon+540)*4)%1440+1440*Math.floor((90-lat)*4))*4;
 let shore=mask[index]>0,l=.69+.29*z-.16*x+.16*y;
 let [a,b,c]=Math.abs(lat)>72&&shore?[220,244,248]:shore?Math.abs(lat)>15&&Math.abs(lat)<32?[181,181,96]:[91,181,118]:[43,116,184];
 ctx.fillStyle='rgb('+a*l+','+b*l+','+c*l+')';ctx.fillRect(W/2+i,H/2+j,3.1,3.1)
 }
 let u=r[2]*Math.PI/180,v=r[3]*Math.PI/180-rot;
 if(Math.sin(u)*Math.sin(tilt)+Math.cos(u)*Math.cos(v)*Math.cos(tilt)>0){
 let x=W/2+R*Math.sin(v)*Math.cos(u),y=H/2-R*(Math.sin(u)*Math.cos(tilt)-Math.cos(u)*Math.cos(v)*Math.sin(tilt));
 for(let [size,fill] of [[19,'#ffdb7280'],[11,'#fff'],[7,'#f88556']]){ctx.beginPath();ctx.arc(x,y,size,0,7);ctx.fillStyle=fill;ctx.fill()}
 }
 }
 let start;cv.onpointerdown=e=>{start=[e.clientX,e.clientY,rot,tilt];cv.setPointerCapture(e.pointerId)};
 cv.onpointermove=e=>{if(!start)return;rot=start[2]-(e.clientX-start[0])*.011;tilt=E.clamp(start[3]+(e.clientY-start[1])*.01,-1.5,1.5);paint()};
 cv.onpointerup=cv.onpointercancel=()=>start=null
}
