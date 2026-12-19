'use strict';
const $=id=>document.getElementById(id);
const E=Engine,stage=$('stage'),effects=$('effects').getContext('2d');
let district=0;
function renderDistrict(){
 const img=$('artwork'),file=district?'mill.png':'valley.png';
 if(img.getAttribute('src')!==file){img.src=file;img.alt=district?'Watermill, quarry and lily pond':'Village and river'}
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
 let size=E.clamp(Math.min(W/14,H/9.5),52,80)*Math.sqrt(zoom),placed=[];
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
 el.style.cssText='left:'+xx+'px;top:'+yy+'px;width:'+size*.8+'px;height:'+size+'px;z-index:'+Math.round(py/15);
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
 if(district===1){
 for(let i=0;i<65;i++){let phase=(t*.42+i*.287)%1;c.fillStyle='rgba(255,255,255,'+Math.sin(phase*Math.PI)*.8+')';c.fillRect(1095+i*83%298,258+i*31%73+phase*11,8,3)}
 for(let i=0;i<35;i++){c.fillStyle='#ffffff77';c.fillRect(1223+i*37%95,78+(t*131+i*21)%146,3,18)}
 return
 }
 for(let i=0;i<41;i++){
 let progress=(t*.65+i*.173)%1;
 c.fillStyle='rgba(238,254,255,'+(.45*Math.sin(progress*Math.PI))+')';c.fillRect(528+i*37%91,43+progress*118,2+(i%5),7+(i%13))
 }
 for(let i=0;i<68;i++){
 let [px,py]=[[565,183],[474,257],[377,324],[415,452],[510,575],[484,685],[663,862],[725,966]][i%8];
 let k=(t*.31+i*.3753)%1;
 c.fillStyle='rgba(255,255,255,'+(.9*Math.max(0,Math.sin(k*Math.PI*2)))+')';let dx=px+(i*67%65-33),dy=py+(i*13%55-27)+k*17;c.fillRect(dx,dy,7,2);c.fillRect(dx+3,dy-3,2,8)
 }
 for(let i=0;i<23;i++){
 let a=(i*.163+t*.27)%1;c.fillStyle='rgba(255,241,224,'+(1-a)*.31+')';
 c.fillRect(1061+Math.sin(a*7+i)*8+19*a,177-a*130,8+a*14,8+a*10);
 c.fillRect(1247+Math.sin(a*9+i)*6+14*a,610-a*83,6+a*9,6+a*8);
 let b=(t*.7+i*.235)%1;c.fillStyle='rgba(255,195,54,'+(1-b)+')';c.fillRect(790+Math.sin(i*4+b*3)*12,553-b*66,4,5)
 }
 let glow=c.createRadialGradient(791,550,2,791,550,62+Math.sin(t*7)*8);glow.addColorStop(0,'#ffed7b9c');glow.addColorStop(1,'#ff9b1600');c.fillStyle=glow;c.fillRect(707,470,165,165);
 if(w.weather==='Rain'||E.season(w)===3){
  let snow=E.season(w)===3;c.fillStyle='#e5faff91';
  for(let i=0;i<240;i++)c.fillRect((i*197+Math.sin(i*12)*29+t*18)%1536,(i*109+t*(snow?40:514))%1024,3,snow?4:14)
 }
 for(let i=0;i<45;i++){
 let k=i+Math.sin(t/2+i);c.fillStyle=i%2?'#fffcd2aa':'#ffce8ccc';c.fillRect((i*371+Math.sin(k)*36+t*9)%1536,(i*73+Math.cos(k*7)*7+t*4)%1024,5,4)
 }
}
function light(){
 let h=w.t%1440/60;
 let color=h<5||h>=21?'#15164f80':h<7||h>=18?'#e363332b':'transparent';
 $('light').style.background=layers.night?color:'transparent';
 $('artwork').style.filter=w.weather==='Drought'?'sepia(.46) saturate(.88)':w.weather==='Rain'?'brightness(.82) saturate(.87)':['none','saturate(1.05)','hue-rotate(-23deg)','saturate(.5) brightness(1.13)'][E.season(w)]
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
