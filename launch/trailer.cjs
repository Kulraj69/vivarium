/* Run from the repository root. Draw the original motion graphics, 24 fps, RGBA. */
const {createCanvas,GlobalFonts}=require('@napi-rs/canvas');
const {writeFileSync}=require('fs'),{once}=require('events');
const trials=require('../rehoboam_examples/watch.json').scans.at(-1).checks;
const test=trials[2].arms;
const W=1080,H=1350,canvas=createCanvas(W,H),c=canvas.getContext('2d');
const green='#c3f19e',hot='#ffa187',ice='#f2f4ed',dim='#aabeba',bg='#090f12';
const mono='DejaVu Sans Mono',sans='Space Grotesk';
const sat=x=>Math.min(1,Math.max(0,x)),ease=x=>1-(1-sat(x))**4;
function text(s,x,y,size,col=ice,style='bold',align='left',max=940){
 c.font=(style==='bold'?'bold ':'')+size+'px "'+(style==='mono'?mono:sans)+'"';c.textAlign=align;c.fillStyle=col;
 c.fillText(s,x,y,max)
}
function rect(x,y,w,h,color,r=0,stroke=false){
 c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=color;c.strokeStyle=color;c.lineWidth=2;stroke?c.stroke():c.fill()
}
function line(x,y,x2,y2,col,w=2){c.beginPath();c.moveTo(x,y);c.lineTo(x2,y2);c.strokeStyle=col;c.lineWidth=w;c.stroke()}
function mid(s,y,size,col=ice,style='bold'){text(s,540,y,size,col,style,'center')}
function label(s,y){text(s,70,y,28,green,'mono')}
function orbit(ctx,size,t){
 const pi=Math.PI;
 ctx.clearRect(0,0,size,size);ctx.save();ctx.scale(size/420,size/420);ctx.translate(210,210);
 const circle=(r,color,weight=1)=>{ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=weight;ctx.arc(0,0,r,0,pi*2);ctx.stroke()};
 circle(197,'#3a5554');circle(97,'#3b5551');circle(88,'#2b413e');
 ctx.save();
 for(let j=0;j<120;j++){ctx.rotate(pi/60);ctx.strokeStyle=j%10?'#526c65':'#ceffd3';ctx.beginPath();ctx.moveTo(0,-192);ctx.lineTo(0,j%10?-188:-181);ctx.stroke()}
 ctx.restore();
 for(let k=0;k<36;k++){
  ctx.beginPath();ctx.lineWidth=k%8===0?1.1:.7;
  ctx.strokeStyle=k>29?'rgba(203,245,192,.76)':'rgba(140,208,192,.56)';
  for(let j=0;j<=300;j++){
   const a=j*pi/150,w=Math.sin(3*a+t*.31+k*.11)*7+Math.sin(a*11-k*.22+t*.57)*4;
   const r=111+k*1.48+w+(9+6*Math.sin(t*.4))*Math.pow(Math.cos(a*2+t*.14),10)*Math.sin(a*27+t*.8+k*.06);
   const x=r*Math.cos(a),y=r*Math.sin(a);if(!j)ctx.moveTo(x,y);else ctx.lineTo(x,y);
  }ctx.closePath();ctx.stroke();
 }
 ctx.rotate(.15*t-.7);ctx.beginPath();ctx.strokeStyle='#ff9872';ctx.lineWidth=3;ctx.arc(0,0,197,-.42,0);ctx.stroke();
 ctx.fillStyle='#ffbc9e';ctx.beginPath();ctx.arc(197,0,5,0,2*pi);ctx.fill();ctx.restore();
}
const dial=createCanvas(840,840),d=dial.getContext('2d');
function sphere(t,x,y,size){orbit(d,840,t);c.drawImage(dial,x-size/2,y-size/2,size,size)}
const base=createCanvas(W,H),b=base.getContext('2d');
b.fillStyle=bg;b.fillRect(0,0,W,H);
const g=b.createRadialGradient(542,620,0,542,620,730);g.addColorStop(0,'#183334');g.addColorStop(1,'#090e11');b.fillStyle=g;b.fillRect(0,0,W,H);
b.fillStyle='#83bcac3b';for(let x=20;x<W;x+=32)for(let y=10;y<H;y+=32)b.fillRect(x,y,2,2);
function frame(i){
 const t=i/24,scene=Math.floor(t/4),u=t%4;
 c.drawImage(base,0,0);
 c.save();
 text('R E H O B O A M',70,83,31,ice);
 text('SYNTHETIC TRIAL  /  03',1010,82,24,dim,'mono','right');line(70,119,1010,119,'#425451');
 for(let j=0;j<6;j++){rect(70+j*159,1267,144,5,'#2a403c');rect(70+j*159,1267,144*sat(t/4-j),5,j===scene?hot:green)}
 const e=ease(u/.48);c.globalAlpha=scene===0?1:.3+.7*e;c.translate(0,scene===0?0:30*(1-e));
 if(scene===0){
  sphere(t,540,542,710+42*ease(u/3));
  mid('FOOD RESERVES',490,29,dim,'mono');
  mid('−'+'6.71'+'%',612,99,hot);
  mid('Can you beat',1030,100);mid('Rehoboam?',1150,120,green)
 }else if(scene===1){
  label('EPOCH 16     /     THREE STEPS OF DECLINE',219);
  text('Food stocks fall.',66,355,99);text('Nobody’s hungry.',66,469,99,green);
  const pts=[[100,655],[390,745],[680,850],[965,970]];
  for(let j=0;j<4;j++){
   const [x,y]=pts[j];line(x,605,x,1040,'#314845');
   if(j<3){const q=ease((u-.4-j*.45)/.63),[xx,yy]=pts[j+1];line(x,y,x+(xx-x)*q,y+(yy-y)*q,hot,8)}
   if(u>.1+j*.45){rect(x-9,y-9,18,18,hot,9);text(['1,877','1,841','1,799','1,751'][j],x,y-35,33,ice,'mono','center');text('E'+(13+j),x,1096,28,dim,'mono','center')}
  }
  text('Do you intervene?',70,1202,58,ice);
 }else if(scene===2){
  label('2,400 CREDITS     /     28 EPOCHS',215);text('Pick one response.',65,344,93);
  ['Cash aid','Deliveries','Retain essentials','No aid'].forEach((a,j)=>{
   const show=ease((u-.1*j)/.56),hit=j===1&&u>=2.35,y=455+j*177;
   c.save();c.globalAlpha*=show;c.translate((1-show)*65,0);
   rect(70,y,940,144,hit?green:'#152125',22);rect(70,y,940,144,hit?green:'#435652',22,true);
   text('0'+(j+1),110,y+84,32,hit?bg:green,'mono');text(a,209,y+94,57,hit?bg:ice);
   if(hit)text('PICKED',970,y+86,25,bg,'mono','right');c.restore()
  });
 }else if(scene===3){
  label('THE RESULT     /     FEWER SHORTFALLS WINS',218);
  text('You picked',68,355,94);text('deliveries.',66,474,111,green);
  [['YOU',test.supply.shortfalls,'Deliveries',green],['REHOBOAM',test.reserve.shortfalls,'Retain essentials',hot]].forEach(([who,n,what,col],j)=>{
    const y=575+j*247;
    rect(70,y,940,205,'#0d181c',24);rect(70,y,940,205,'#39504c',24,true);
    text(who,113,y+70,28,col,'mono');text(what,110,y+152,50);
    text(String(Math.round(n*ease((u-.64)/1.4))),960,y+151,126,col,'bold','right')
  });
  c.globalAlpha*=ease((u-1.5)/.45);mid('You win this round.',1182,70,green)
 }else if(scene===4){
  label('DELIVERIES     /     ALL TEN TRIALS',218);
  text('Same choice.',66,348,104);text('Different futures.',66,466,102,green);
  trials.forEach((trial,j)=>{
   const win=trial.arms.supply.shortfalls<trial.arms.reserve.shortfalls,x=70+j%5*191,y=568+Math.floor(j/5)*196;
   const z=ease((u-.15-j*.13)/.48);
   c.save();c.globalAlpha*=z;c.translate(0,(1-z)*28);rect(x,y,174,174,win?green:'#19262a',18);rect(x,y,174,174,win?green:'#455555',18,true);
   text(String(j+1).padStart(2,'0'),x+24,y+50,28,win?bg:dim,'mono');text(win?'WIN':'LOSS',x+24,y+131,40,win?bg:hot);c.restore()
  });
  c.globalAlpha*=ease((u-1.35)/.45);text('2 wins out of 10.',67,1082,88);text('What would you pick?',70,1177,54,dim,'normal');
 }else{
  sphere(t,540,460,600);mid('YOUR',446,36,dim,'mono');mid('TURN',519,62,green);
  mid('Beat Rehoboam.',858,100);
  rect(70,929,940,116,green,22);mid('kulraj69.github.io/vivarium',1003,48,bg,'mono');
  mid('Play free. Star it on GitHub.',1156,51,ice,'normal')
 }
 c.restore();
}
(async()=>{
 if(process.argv.includes('--proof')){for(let j=0;j<6;j++){frame(j*96+75);writeFileSync('/tmp/shot'+j+'.png',canvas.toBuffer('image/png'))}return}
 for(let i=0;i<576;i++){frame(i);if(!process.stdout.write(canvas.data()))await once(process.stdout,'drain')}
})()
