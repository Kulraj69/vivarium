'use strict';
const colors=['#fda990','#86c5ff','#dfa3ff','#ffd477','#8ae6bd','#ff95bc','#9bdde9','#beb0ff','#fc946b','#e7eb8d','#bfa4ff','#9fd398','#f7aecb','#ffbe83'];
const pigment=i=>colors[i%colors.length];
const heads=[
['#c84924','#ff9951','#7f261c','#ffd59d','#dd895e','#3e9f87'],
['#30304a','#575877','#1c1c33','#f5ae70','#b96747','#297bcd'],
['#9852bd','#d997f5','#633778','#ffdbb2','#df906d','#8451cb'],
['#e48c26','#ffdd60','#97432b','#fedba6','#dc8d64','#cc5734'],
['#513036','#93513d','#332330','#b96b48','#884536','#21ab8a'],
['#ae4243','#f16e77','#692440','#ffbb94','#c36b59','#bc4275'],
['#267276','#64d3bd','#11405b','#ffc998','#d47c56','#267dac'],
['#877667','#efe1c9','#544159','#cc865a','#924735','#7b62cc']
];
const cache=new Map();
function art(key,rows,p){
 if(cache.has(key))return cache.get(key);
 let c=document.createElement('canvas');c.width=Math.max(...rows.map(r=>r.length));c.height=rows.length;
 let x=c.getContext('2d');rows.forEach((r,y)=>[...r].forEach((s,i)=>{if(p[s]){x.fillStyle=p[s];x.fillRect(i,y,1,1)}}));
 let url=c.toDataURL();cache.set(key,url);return url
}
function sprite(i,head=false,walk=0){
 let [h,l,d,s,t,b]=heads[i%8],p={x:'#20192e',h,l,d,s,t,b,c:pigment(i),a:'#ffefcd',w:'#fffced',r:'#ef7a63',e:'#3c2b32',j:'#463957',m:'#745047',g:'#ffcf57',k:'#372634'};
 let top=[
 '.....xxxxxx.....',
 '...xxhlllhhxx...',
 '..xhlhhhhhhhhx..',
 '.xhlhhhlhhhhdx..',
 '.xhhhdhhhdhhdx..',
 '.xhdssdhdsdddx..',
 '.xdstssdsstsdx..',
 '.xdssesss es dx..'.replaceAll(' ','s'),
 '.xtsse ssse stx..'.replaceAll(' ','s'),
 '..xsrrssssrrsx..',
 '...xtsssssstx...',
 '....xxttttxx....'
 ];
 top[7]='.xdssexssxessdx.'.replaceAll('ex','es').replace('xe','se');
 top[8]='.xtsseess eesstx.'.replace(' ','s');
 top[7]='.xdsseessseesdx.';
 let styles=[
 ['..xxx.xxxx......','.xllhxhllhxxx...','.xhlhlhhhhhhdx..','.xdhhhhlhhhhhx..','.xdhhhdhhhdhdx..','.xhhhdshhdshdx..','.xhdssssdsssdx..'],
 ['.......xx.......','...xxxxhhxxx.x..','..xhhlhlhhhhxhx.','.xhlhhhhhhhhdx..','..xhhdhhdhhhdhx.','.xhhdshdshdhdx..','.xdssdssssshdx..'],
 ['...xx..xxx..xx..','..xhhxxllhxxhhx.','.xllhlhhhhhhllx.','.xhhlhhhlhhhhdx.','.xdhhlhhhlhhdx..','.xhhdhhhhhhhhdx.','.xhdsdddddddsdx.'],
 ['......xxxx......','...xxxhhllxx....','..xhhlllhhhhxx..','.xllhhhhhhhlhx..','.xhhdhhhdhhhhdx.','.xhdshhdshhhdx..','.xdsshdsssdhdx..'],
 ['....xx..xxx.....','..xxhhxxhhhxx...','.xhlhhhlhhlhhx..','xhhhlhhhhlhhhx..','xhhhdhhdhhhhdhx.','.xhhddhddhhhdx..','.xhdsssdssdddx..'],
 ['....xxx..xx.....','..xxhhlxxlhx....','.xhlhhhhhhhlxx..','.xhhhlhhhhhhdx..','.xhdhhhdhhhdhx..','.xhhdshhhddhdx..','.xhdssssddssdx..'],
 ['.....xxxxxxx....','...xxhlllhlhxx..','..xhlhhhlhhhhdx.','.xhlhhlhhhhhdx..','.xhhhhhhdhhhdx..','.xhhhhhddsshdx..','.xhhhhdssssd dx..'.replace(' ','')],
 ['....xxx.xx......','...xhllxhlxx....','..xlllhhhhhhx...','.xhlhhhhhlhhdx..','.xhahhdhhlhhdx..','.xhhhdshhhdhdx..','.xhdsssshdssdx..']
 ];top.splice(0,7,...styles[i%8]);
 if([0,2,4,6].includes(i%8))for(let y=8;y<13;y++){let r=(top[y]||'................').split('');r[0]='x';r[1]='h';r[2]='d';r[13]='d';r[14]='h';r[15]='x';top[y]=r.join('')}
 let body=['...xbca aaacbx...'.replace(' ',''),'..xcbmbgcbbbcx..','..xbbcmbbbcb bx..'.replace(' ',''),'..xtxbmmggmbxtx.','..xsxbbbbbb bxsx.'.replace(' ',''),'...xxjjxxjjxx...'];
 if(head)body=body.slice(0,2);
 else body.push(...(walk===1?['....xmmxxkkx....','....xxxx........']:walk===2?['....xkkxxmmx....','........xxxx....']:['....xmmxxmmx....','...xxxxx xxxx...'.replace(' ','x')]));
 return art('a'+i+'-'+head+'-'+walk,[...top,...body],p)
}
const drawings={
 logo:['...........xxxxxx.','..........xgggggx.','...xxxx..xgllggx..','...xllgxxglggxx...','....xgggxgxxx.....','.....xxgxgx.......','.......xgx........','.....xxlgllxx.....','...xxlllllllgxx...','.xxllggggggggggxx.','xgggggggggggggggdx','xggdggggdgdddgdddx','xmmdmgmmddmdmdmmmx','xmtmmmdmmdmmmdmmmx','.xxmttmmmdmdmmmxx.','...xxmmtmdmmmxx...','.....xxmmdmxx.....','.......xxxx.......'],
 apple:['.........mm....','..gggg..mm.....','...glgg.mm.....','....ggg.m......','..rrrrrmrrrrr..','.rooooorrrrrrh.','roowwooorrrrrrh','rowwooorrrrrrrh','roooooorrrrrrrh','rooooorrrrrrrrh','rrrrrrrrrrrrrhh','.rrrrrrrrrrrhh.','.hrrrrrrrrrhhh.','..hhrrrhhrrhh..','...hhh..hhhh...'],
 wood:['..........xxx...','........xxttmx..','......xxtttmmmx.','....xxtttmmmmxx.','...xtttmmmmxxmmx','..xooooxmxxmtmx.','..xoytoxxtttmx..','..xotmoxmtmmxx..','.xxoooxxmmxxmx..','xttxxxotxxmmx...','xtttmxyyoxxx....','xoyymxotoxmx....','xotymxoooxx.....','xoyymxxxx.......','.xxx............'],
 book:['..........ppxx..','........ppuuupx.','......ppuuukupx.','....ppuuukkkuux.','..ppuuuyukkuuux.','.puuuyyyuuuuuux.','.xpuuuyuuuupuwx.','.xkpuuuuupwwwax.','.xkkpuupwwaaxxx.','.xkkkpwwaaxxr...','..xkkxwaax.rr...','...xkxaxx..r....','....xxx.........'],
 sun:['.......y.......','..y....y....y..','...y.......y...','.....ooooo.....','....oyyyyyo....','...oywwyyyyo...','...oywyyyyyo...','yy.oyyyyyyyo.yy','...oyyyyyyyo...','...oyyyyyyoo...','....oyyyyoo....','.....ooooo.....','...y.......y...','..y....y....y..','.......y.......'],
 earth:['.....bbbbbb.....','...bbcccccgbb...','..bcclgggggggb..','.bcllgggggggggb.','.bcgggcgggggggb.','bccccccgggggcggb','bcccccccccggcccb','bccgggcccccccccb','bcggggggcccccbbb','bbgggggggccggbbb','bbbcggggbccgggbb','.bbbgggbbbggggb.','.bbbggbbbgggggb.','..bbggbbbbgggb..','...bbbbbbbbbb...','.....bbbbbb.....'],
 people:['......xxxx......','.....xyyyox.....','....xyyyyomx....','....xotottox....','....xtet etx....'.replace(' ','t'),'.....xttttx.....','....xbbbbcbx....','..xxbccccccbx...','.xyyoxbbbbbbxxx.','xoyoomxxxxxyyymx','xteetx...xotoomx','.xttx....xteetx.','xggggx....xttx..','xllggx...xrrrrx.','xxxxxx...xrrhhx.','.........xxxxxx.']
};
function pixel(name,size=22){
 let url=art(name,drawings[name],{x:'#201929',g:'#60bf56',l:'#a7ea66',d:'#357351',t:'#f8b369',o:name==='apple'?'#ff8052':'#f6a138',m:'#9e5c38',r:'#f44d49',h:'#b73142',w:'#fff5d0',y:'#ffe16c',p:'#cca1ff',u:'#9b6ced',k:'#6944bb',a:'#d1b5ce',b:'#367aca',c:'#51c4f6',e:'#2b2231'});
 return '<img class="pixel" alt="" width="'+size+'" height="'+size+'" src="'+url+'">'
}
function face(id,size=38){
 return '<span class="face" style="--tone:'+pigment(id)+';width:'+size+'px;height:'+size+'px"><img alt="" src="'+sprite(id,true)+'"></span>'
}
