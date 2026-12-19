'use strict';
const colors=['#68f8c2','#ffab61','#be92ff','#63dcff','#ff899d','#fada7e','#80b0ff','#58edda','#fa91d4','#b9e889','#f29b70','#a9a3ff','#75e8ff','#e595e9'];
const pigment=i=>colors[i%colors.length],cache=new Map();
function sprite(i,head=false,walk=0){
 const k=[i%42,head,walk].join('/');
 if(cache.has(k))return cache.get(k);
 let c=pigment(i),mode=i%3,shift=walk===1?5:walk===2?-5:0;
 let s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+(head?'16 20 68 68':'0 0 100 112')+'" fill="'+c+'">';
 if(!head){
 s+='<ellipse cx="50" cy="94" rx="38" ry="10" fill="'+c+'" fill-opacity=".09" stroke="'+c+'" stroke-opacity=".6"/>';
 for(let side of [-1,1])for(let back of [1,-1]){
 let x=50+side*(back===1?36:24),y=back===1?83:98,x1=x+side*6+shift*side*back;
 let d='M50 65L'+x+' '+(y-21)+'L'+x1+' '+y;
 s+='<path d="'+d+'" stroke="#060c11" stroke-width="10" fill="none"/><path d="'+d+'" stroke="'+c+'" stroke-width="5" fill="none"/><circle cx="'+x+'" cy="'+(y-21)+'" r="5" fill="#14202b" stroke="'+c+'" stroke-width="2"/><circle cx="'+x1+'" cy="'+y+'" r="3"/>'
 }
 s+='<ellipse cx="50" cy="16" rx="31" ry="8" fill="none" stroke="'+c+'" stroke-width="1.4"/><circle cx="50" cy="8" r="4"/><circle cx="20" cy="18" r="3"/><circle cx="72" cy="22" r="2.5"/><path d="M50 22V38" stroke="'+c+'" stroke-dasharray="2 3"/>'
 }
 let shape=['M22 45L43 29L71 34L81 56L65 79L34 80L19 63Z','M21 37L56 28L80 42V72L47 82L21 68Z','M50 25L81 53L71 76L46 83L18 62L24 43Z'][mode];
 s+='<path d="'+shape+'" stroke="'+c+'" stroke-width="2"/><clipPath id="body"><path d="'+shape+'"/></clipPath><g clip-path="url(#body)"><path d="M10 33L53 51L90 36V87H12Z" fill="#001425" opacity=".34"/><path d="M53 51L90 36V85H51Z" fill="#001425" opacity=".36"/><path d="M15 39L54 49L39 19Z" fill="white" opacity=".55"/><path d="M20 68L51 58L80 80L45 91Z" fill="#061521" opacity=".25"/></g><rect x="25" y="49" width="32" height="20" rx="8" fill="#08131d" stroke="'+c+'" stroke-width="2"/><rect x="31" y="55" width="4" height="8" rx="2"/><rect x="45" y="55" width="4" height="8" rx="2"/></svg>';
 cache.set(k,'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(s));return cache.get(k)
}
function face(id,size=38){return '<span class="face" style="--tone:'+pigment(id)+';width:'+size+'px;height:'+size+'px"><img alt="" src="'+sprite(id,true)+'"></span>'}
function pixel(key,size){
 let [img,color]={earth:['Globe','#84e5ff'],book:['Brain','#be9bff'],people:['UsersRound','#6ff5c3'],apple:['Apple','#ffac7b'],wood:['Trees','#8bdaf9'],sun:['Sun','#ffd87d'],logo:['Orbit','#6ff5c3']}[key];
 return '<span class="sigil" style="color:'+color+'">'+(img==='Orbit'?'<svg width="36" height="36" viewBox="0 0 40 40" stroke="currentColor" fill="none" stroke-width="1.6"><ellipse cx="20" cy="20" rx="19" ry="8" transform="rotate(-35 20 20)"/><ellipse cx="20" cy="20" rx="19" ry="8" transform="rotate(35 20 20)"/><circle cx="20" cy="20" r="4" fill="currentColor"/><circle cx="33" cy="9" r="3" fill="currentColor"/></svg>':icon(img,size>25?25:size))+'</span>'
}
