'use strict';
const $=id=>document.getElementById(id),W=1200;
const palettes=[
 {name:'Bubblegum',bg:'#fff0d7',c:['#e53783','#315cd5','#008b80','#ef8c14','#7742d1','#ec6950','#007b89','#b038a8']},
 {name:'Flux Pop',bg:'#1539b4',c:['#bbf75c','#ee8ac4','#fff5db','#65ddf4','#ff914d','#d9afff','#ffec58','#ffffff']},
 {name:'Laser Grape',bg:'#20153e',c:['#ff4caf','#45e8ec','#f6e65b','#a88bff','#ff855c','#80efac','#f8b4df','#ffffff']},
 {name:'Porcelain',bg:'#f4efe5',c:['#19365e','#477ca3','#7aa4b8','#294f88','#5c94a6','#244570','#a7bdc9','#32698e']},
 {name:'Peach Soda',bg:'#fff0ea',c:['#e66a56','#d13985','#6a60c5','#087e91','#df971a','#783bb4','#c43e24','#3866ab']},
 {name:'Ink',bg:'#f8f4e9',c:['#202532','#414a59','#555d6b','#6d7480','#777b84','#858894','#969ba5','#a9adb5']}
];
const classLabels=['Arterial','Collector','Local','Service','Paths / tracks'],weights=[2.8,1.9,1.05,.68,.48];
const expectedColumns=['x1','y1','x2','y2','class_id','length_m','orientation_deg'];
const defaults={finish:'clean',organic:0,grain:0,rule:'orientation',bins:8,offset:0,palette:0,width:1.3,opacity:.85,hierarchy:true,border:true,extent:8,classes:[true,true,true,true,false]};
let state={...defaults,classes:[...defaults.classes]},dataset=null,raf=0,loadToken=0,last=null;
function clamp(n,a,b){return Math.max(a,Math.min(b,n))}
function mod(n,m){return ((n%m)+m)%m}
function validData(d){let m=d?.meta;if(!m||m.schema_version!==1||!Array.isArray(d.segments)||!d.segments.length||!Number.isFinite(m.extent_m)||m.extent_m<1000||m.extent_m>50000||JSON.stringify(m.columns)!==JSON.stringify(expectedColumns)||JSON.stringify(m.classes)!==JSON.stringify(['arterial','collector','local','service','path']))throw Error('Unsupported geometry schema. Run the R preparation script.');
 let h=m.extent_m/2;
 for(const s of d.segments){if(!Array.isArray(s)||s.length!==7||!s.every(Number.isFinite)||s.slice(0,4).some(v=>Math.abs(v)>h+.1)||!Number.isInteger(s[4])||s[4]<0||s[4]>4||s[5]<=0||s[6]<0||s[6]>180)throw Error('Invalid segment geometry or attributes.')}
 return d;
}
function makeDemo(){let seg=[];function add(x,y,u,v,c){let dx=u-x,dy=v-y,l=Math.hypot(dx,dy);if(l>0)seg.push([x,y,u,v,c,l,mod(Math.atan2(dx,dy)*180/Math.PI,180)])}
 for(let x=-3600;x<=3600;x+=220){for(let y=-3600;y<3600;y+=200){if((x+900)**2+(y+150)**2<1050**2)continue;add(x,y,x,y+200,x%1100===0?0:2)}}
 for(let y=-3600;y<=3600;y+=200){for(let x=-3600;x<3600;x+=220){if((x+900)**2+(y+150)**2<1050**2)continue;add(x,y,x+220,y,y%1000===0?1:2)}}
 for(let x=-3400;x<3400;x+=200)add(x,x*.52,x+200,(x+200)*.52,0);
 return {meta:{schema_version:1,id:'demo',city:'Synthetic preview',label:'Not Victoria · test geometry only',extent_m:8000,columns:expectedColumns,classes:['arterial','collector','local','service','path'],synthetic:true},segments:seg};
}
// Liang–Barsky clipping, x and y in local metres.
function clip(s,h){let [x,y,u,v]=s,dx=u-x,dy=v-y,t0=0,t1=1;for(let [p,q] of [[-dx,x+h],[dx,h-x],[-dy,y+h],[dy,h-y]]){if(p===0){if(q<0)return null;continue}let r=q/p;if(p<0)t0=Math.max(t0,r);else t1=Math.min(t1,r);if(t0>t1)return null}if(t1-t0<=1e-10)return null;return [x+t0*dx,y+t0*dy,x+t1*dx,y+t1*dy,Math.hypot(dx,dy)*(t1-t0)]}
function axialBin(angle,st){return Math.floor(mod(angle-st.offset+90/st.bins,180)/(180/st.bins))%st.bins}
function group(s,cl,st,h){switch(st.rule){case 'orientation':return axialBin(s[6],st);case 'class':return s[4];case 'length':return s[5]<20?0:s[5]<50?1:s[5]<100?2:s[5]<200?3:4;case 'radial':return Math.min(4,Math.floor(Math.hypot((cl[0]+cl[2])/2,(cl[1]+cl[3])/2)/(h*Math.SQRT2)*5));default:return 0}}
function names(st){if(st.rule==='orientation')return Array.from({length:st.bins},(_,i)=>{let a=mod(st.offset+i*180/st.bins,180);return a.toFixed(a%1?1:0)+'° axis'});if(st.rule==='class')return classLabels;if(st.rule==='length')return ['< 20 m','20–50 m','50–100 m','100–200 m','≥ 200 m'];if(st.rule==='radial')return ['Inner 20%','20–40%','40–60%','60–80%','Outer 20%'];return ['All visible roads']}
function composition(d,st){let h=st.extent*500,labels=names(st),totals=labels.map(()=>0),orientationTotals=Array(st.bins).fill(0),batches=new Map(),count=0,total=0,margin=st.border?30:0,size=W-margin*2,project=(x,y)=>[margin+(x+h)/(2*h)*size,margin+(h-y)/(2*h)*size];
 for(let s of d.segments){if(!st.classes[s[4]])continue;let c=clip(s,h);if(!c)continue;let k=group(s,c,st,h);totals[k]+=c[4];orientationTotals[axialBin(s[6],st)]+=c[4];total+=c[4];count++;let key=s[4]*10+k;if(!batches.has(key))batches.set(key,{cls:s[4],k,lines:[]});let a=project(c[0],c[1]),b=project(c[2],c[3]);batches.get(key).lines.push([...a,...b]);}
 return {labels,totals,orientationTotals,total,count,batches:[...batches.values()].sort((a,b)=>b.cls-a.cls||a.k-b.k),margin,size};
}
function strokeWidth(cls,st){return st.width*(st.hierarchy?weights[cls]:1)}
// Rendering only: exact segment endpoints, deterministic bends, shared vector path
// data for Canvas and SVG. Paper pattern uses the same marks in both renderers.
const finishes=[
 {id:'clean',name:'Clean',desc:'Precise vector'},
 {id:'paper',name:'Paper ink',desc:'Soft printed edges'},
 {id:'thread',name:'Thread',desc:'Layered coloured cord'},
 {id:'sketch',name:'Pencil',desc:'Light, irregular strokes'}
];
function noise(n){let v=Math.sin(n*12.9898+78.233)*43758.5453;return v-Math.floor(v)}
function mix(a,b,t){return '#'+[1,3,5].map(i=>Math.round(parseInt(a.slice(i,i+2),16)*(1-t)+parseInt(b.slice(i,i+2),16)*t).toString(16).padStart(2,'0')).join('')}
function f2(n){return Number(n.toFixed(2))}
function linePath(l,st){let [x,y,u,v]=l,dx=u-x,dy=v-y,len=Math.hypot(dx,dy);let path='M'+f2(x)+' '+f2(y);if(st.finish==='clean'||st.organic===0||len<.8)return path+'L'+f2(u)+' '+f2(v);
 let seed=(x+u)*.37+(y+v)*.73,amp=Math.min(len*.10,(st.finish==='sketch'?2.1:st.finish==='thread'?.85:1.25)*st.organic);
 let bend=(noise(seed)*2-1)*amp,px=-dy/len,py=dx/len;
 return path+'Q'+f2((x+u)/2+px*bend)+' '+f2((y+v)/2+py*bend)+' '+f2(u)+' '+f2(v);
}
function inkLayers(color,w,st){let a=st.organic,o=st.opacity;if(st.finish==='clean'||a===0)return [{color,w,alpha:o}];
 if(st.finish==='paper')return [{color:mix(color,'#30291f',.20),w:w+.8*a,alpha:o*.22*a},{color,w,alpha:o}];
 if(st.finish==='thread')return [{color:mix(color,'#201a19',.48),w:w+1.5*a,alpha:o*.65*a},{color,w:w+.35*a,alpha:o},{color:mix(color,'#fff7e1',.65),w:Math.max(.25,w*.25),alpha:o*.57*a}];
 return [{color,w:w+.9*a,alpha:o*.16*a},{color,w:Math.max(.25,w*.83),alpha:o*.83},{color:mix(color,'#382d28',.25),w:Math.max(.2,w*.25),alpha:o*.32*a}];
}
function inkBatches(c,st){let p=palettes[st.palette];return c.batches.map(b=>({path:b.lines.map(l=>linePath(l,st)).join(''),layers:inkLayers(p.c[b.k],strokeWidth(b.cls,st),st)}))}
const TILE=192;
const paperMarks=Array.from({length:1050},(_,i)=>({x:f2(noise(i*7+1)*TILE),y:f2(noise(i*7+2)*TILE),r:f2(.16+noise(i*7+3)*.75),light:i%3===0}));
// Precompute a tiny paper tile once; its texture stays stationary during all edits.
let grainTile=null;
function grainCanvas(ctx,grain,w=W,h=W){if(grain<=0)return;if(!grainTile){grainTile=document.createElement('canvas');grainTile.width=grainTile.height=TILE;let g=grainTile.getContext('2d');for(let m of paperMarks){g.fillStyle=m.light?'rgba(255,255,255,.40)':'rgba(48,34,25,.26)';g.beginPath();g.arc(m.x,m.y,m.r,0,Math.PI*2);g.fill()}for(let i=0;i<35;i++){let x=noise(i*11+21)*TILE,y=noise(i*11+22)*TILE;g.strokeStyle=i%2?'rgba(255,255,255,.28)':'rgba(48,34,25,.19)';g.lineWidth=.45;g.beginPath();g.moveTo(x,y);g.lineTo(x+1+noise(i*11+23)*4,y+noise(i*11+24)*2-1);g.stroke()}}ctx.save();ctx.globalAlpha=grain;ctx.fillStyle=ctx.createPattern(grainTile,'repeat');ctx.fillRect(0,0,w,h);ctx.restore()}
function grainPattern(id){let circles=paperMarks.map(m=>'<circle cx="'+m.x+'" cy="'+m.y+'" r="'+m.r+'" fill="'+(m.light?'#fff':'#302219')+'" opacity="'+(m.light?.4:.26)+'"/>').join('');let fibres=Array.from({length:35},(_,i)=>{let x=noise(i*11+21)*TILE,y=noise(i*11+22)*TILE;return '<path d="M'+f2(x)+' '+f2(y)+'L'+f2(x+1+noise(i*11+23)*4)+' '+f2(y+noise(i*11+24)*2-1)+'" stroke="'+(i%2?'#fff':'#302219')+'" stroke-width=".45" opacity="'+(i%2?.28:.19)+'"/>'}).join('');return '<pattern id="'+id+'" patternUnits="userSpaceOnUse" width="'+TILE+'" height="'+TILE+'">'+circles+fibres+'</pattern>'}
function draw(ctx,d,st,c){let p=palettes[st.palette];ctx.clearRect(0,0,W,W);ctx.fillStyle=p.bg;ctx.fillRect(0,0,W,W);ctx.save();ctx.beginPath();ctx.rect(c.margin,c.margin,c.size,c.size);ctx.clip();ctx.lineCap='round';ctx.lineJoin='round';for(let b of inkBatches(c,st)){let path=new Path2D(b.path);for(let l of b.layers){ctx.strokeStyle=l.color;ctx.lineWidth=l.w;ctx.globalAlpha=l.alpha;ctx.stroke(path)}}ctx.restore();if(st.border){ctx.strokeStyle=p.c[0];ctx.globalAlpha=.65;ctx.lineWidth=1.5;ctx.strokeRect(c.margin,c.margin,c.size,c.size);ctx.beginPath();ctx.moveTo(W/2-7,W/2);ctx.lineTo(W/2+7,W/2);ctx.moveTo(W/2,W/2-7);ctx.lineTo(W/2,W/2+7);ctx.stroke();ctx.globalAlpha=1}grainCanvas(ctx,st.grain)}
function roseStats(c,st){let total=c.orientationTotals.reduce((a,b)=>a+b,0),shares=c.orientationTotals.map(v=>total?v/total:0),max=Math.max(...shares),dominant=total?shares.indexOf(max):-1,entropy=total?-shares.reduce((a,p)=>a+(p>0?p*Math.log(p):0),0)/Math.log(st.bins):null;return {total,shares,max,dominant,entropy:entropy===null?null:clamp(entropy,0,1)}}
function axisLabel(a){return Number(mod(a,180).toFixed(1))+'°'}
function polar(a,r,cx=150,cy=150){let rad=a*Math.PI/180;return [f2(cx+r*Math.sin(rad)),f2(cy-r*Math.cos(rad))]}
function ringSector(a,b,outer,inner){let p=polar(a,outer),q=polar(b,outer),r=polar(b,inner),s=polar(a,inner);return 'M'+p.join(' ')+'A'+outer+' '+outer+' 0 0 1 '+q.join(' ')+'L'+r.join(' ')+'A'+inner+' '+inner+' 0 0 0 '+s.join(' ')+'Z'}
// Identically shaped, scaled petals: area is proportional to share for a fixed
// bin count. Both mirrored petals encode the same axial observation.
function petalPath(a,r,half,organic){let l=polar(a-half*.89,r*.57),q=polar(a-half*.65,r*.94),tip=polar(a,r),s=polar(a+half*.65,r*.94),v=polar(a+half*.89,r*.57),base='M150 150';return base+'Q'+l.join(' ')+' '+q.join(' ')+'Q'+polar(a-half*.18,r*(1+.025*organic)).join(' ')+' '+tip.join(' ')+'Q'+polar(a+half*.18,r*(1+.025*organic)).join(' ')+' '+s.join(' ')+'Q'+v.join(' ')+' 150 150Z'}
function roseSVG(st,c,{exported=false,d=null}={}){let p=palettes[st.palette],stats=roseStats(c,st),n=st.bins,step=180/n,half=step/2,ink=mix(p.bg,((parseInt(p.bg.slice(1,3),16)*.299+parseInt(p.bg.slice(3,5),16)*.587+parseInt(p.bg.slice(5,7),16)*.114)>145?'#211b23':'#fff9ed'),.88),analog=st.finish==='clean'?0:st.organic,patternId=exported?'rose-export-paper':'rose-live-paper',height=exported?356:300;
 let svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 '+height+'" width="300" height="'+height+'" role="img" aria-label="Length-weighted orientation flower, '+n+' axial bins, colour wheel rotated '+st.offset+' degrees"><title>Orientation flower · '+n+' axes · '+st.offset+'° rotation</title><rect width="300" height="'+height+'" fill="'+p.bg+'"/>';
 if(st.grain>0)svg+='<defs>'+grainPattern(patternId)+'</defs>';
 // Thin coloured outer ring is the complete classification key, including bins
 // with zero roads. Fixed cardinal guides make the rotation visibly distinct.
 for(let i=0;i<2*n;i++){let a=st.offset+i*step,k=i%n;svg+='<path d="'+ringSector(a-half+.45,a+half-.45,124,112)+'" fill="'+p.c[k]+'"><title>'+axisLabel(a)+' axis: '+(stats.shares[k]*100).toFixed(1)+'%</title></path>'}
 for(let r of [35,70,105])svg+='<circle cx="150" cy="150" r="'+r+'" fill="none" stroke="'+ink+'" stroke-width=".65" stroke-opacity=".19" stroke-dasharray="2 3"/>';
 for(let a of [0,90,180,270]){let q=polar(a,128);svg+='<path d="M150 150L'+q.join(' ')+'" stroke="'+ink+'" stroke-width=".7" stroke-opacity=".28" stroke-dasharray="3 3"/>'}
 for(let i=0;i<2*n;i++){let k=i%n,share=stats.shares[k];if(!share||!stats.max)continue;let a=st.offset+i*step,r=105*Math.sqrt(share/stats.max),path=petalPath(a,r,half,analog);if(analog)svg+='<path d="'+path+'" fill="'+mix(p.c[k],'#292321',.35)+'" opacity="'+(.18*analog)+'" transform="translate(.7 .9)"/>';svg+='<path d="'+path+'" fill="'+p.c[k]+'" fill-opacity=".91" stroke="'+mix(p.c[k],'#30291f',.3)+'" stroke-opacity="'+(.18+.42*analog)+'" stroke-width="'+(.3+.45*analog)+'"><title>'+axisLabel(a)+' axis · '+(share*100).toFixed(1)+'% · '+(c.orientationTotals[k]/1000).toFixed(2)+' km</title></path>'}
 svg+='<circle cx="150" cy="150" r="4.5" fill="'+p.bg+'" stroke="'+ink+'" stroke-width="1"/>';
 // Fixed grid-north compass plus a small pointer for the zero colour axis.
 let pointer=polar(st.offset,108),p1=polar(st.offset-2.5,101),p2=polar(st.offset+2.5,101);
 svg+='<path d="M'+pointer.join(' ')+'L'+p1.join(' ')+'L'+p2.join(' ')+'Z" fill="'+ink+'"/>';
 if(st.grain>0)svg+='<rect width="300" height="300" fill="url(#'+patternId+')" opacity="'+st.grain+'" pointer-events="none"/>';
 for(let [a,t] of [[0,'N'],[90,'E'],[180,'S'],[270,'W']]){let q=polar(a,139);svg+='<text x="'+q[0]+'" y="'+(q[1]+3.5)+'" text-anchor="middle" fill="'+ink+'" font-family="sans-serif" font-size="10" font-weight="700">'+t+'</text>'}
 if(!stats.total)svg+='<text x="150" y="168" text-anchor="middle" fill="'+ink+'" font-size="10" font-family="sans-serif">No visible roads</text>';
 if(exported&&d){svg+='<text x="150" y="313" text-anchor="middle" fill="'+ink+'" font-family="sans-serif" font-size="11">'+esc(d.meta.city+' · '+st.extent+' km square')+'</text><text x="150" y="327" text-anchor="middle" fill="'+ink+'" font-family="sans-serif" font-size="9">'+n+' axes · '+st.offset+'° rotation · length-weighted</text><text x="150" y="341" text-anchor="middle" fill="'+ink+'" font-family="sans-serif" font-size="7.5">'+esc(attribution(d))+'</text>'}
 return svg+'</svg>'
}
function updateRose(st,c){let stats=roseStats(c,st),p=palettes[st.palette];$('roseGraphic').innerHTML=roseSVG(st,c);$('dominant').textContent=stats.dominant<0?'—':axisLabel(st.offset+stats.dominant*180/st.bins)+' · '+(stats.max*100).toFixed(1)+'%';$('entropy').textContent=stats.entropy===null?'—':stats.entropy.toFixed(2);$('roseModeNote').textContent='The outer ring is your map colour key; the petals measure road length.';$('roseValues').replaceChildren(...stats.shares.map((share,i)=>{let row=document.createElement('div');row.className='rose-value';let name=document.createElement('span'),sw=document.createElement('i');sw.style.background=p.c[i];name.append(sw,document.createTextNode(axisLabel(st.offset+i*180/st.bins)));let val=document.createElement('span');val.textContent=(share*100).toFixed(1)+'%';row.append(name,val);return row}))}
function esc(s){return String(s).replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[x]))}
function attribution(d){return d.meta.synthetic?'SYNTHETIC TEST PATTERN — not geographic data':'© OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright'}
function exportSVG(d,st,c){let p=palettes[st.palette],title=esc(d.meta.city+' · '+d.meta.label+' · '+st.extent+' km square');let out='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1240" viewBox="0 0 1200 1240"><title>'+title+'</title><desc>'+esc(attribution(d)+'; retrieved '+(d.meta.retrieved_at||'not applicable')+'; '+st.rule+'; '+st.finish)+'</desc><rect width="1200" height="1240" fill="'+p.bg+'"/><defs><clipPath id="crop"><rect x="'+c.margin+'" y="'+c.margin+'" width="'+c.size+'" height="'+c.size+'"/></clipPath>'+(st.grain>0?grainPattern('paper'):'')+'</defs><g clip-path="url(#crop)" fill="none" stroke-linecap="round" stroke-linejoin="round">';
 for(let b of inkBatches(c,st))for(let l of b.layers)out+='<path stroke="'+l.color+'" stroke-width="'+l.w+'" stroke-opacity="'+l.alpha+'" d="'+b.path+'"/>';
 out+='</g>';if(st.border)out+='<rect x="'+c.margin+'" y="'+c.margin+'" width="'+c.size+'" height="'+c.size+'" fill="none" stroke="'+p.c[0]+'" stroke-opacity=".65" stroke-width="1.5"/><path d="M593 600H607M600 593V607" stroke="'+p.c[0]+'" stroke-opacity=".65" stroke-width="1.5"/>';
 if(st.grain>0)out+='<rect width="1200" height="1200" fill="url(#paper)" opacity="'+st.grain+'"/>';
 out+='<text x="18" y="1218" font-family="sans-serif" font-size="12" fill="'+p.c[0]+'">'+title+'</text><text x="18" y="1234" font-family="sans-serif" font-size="11" fill="'+p.c[0]+'">'+esc(attribution(d))+'</text></svg>';return out;
}
function updateOrientationControls(st,c){const visible=st.rule==='orientation';for(const id of ['binsField','offsetField','roseCard'])$(id).hidden=!visible;if(visible&&c)updateRose(st,c)}
function update(){if(!dataset)return;let d=dataset,st=state,p=palettes[st.palette];last=composition(d,st);draw($('map').getContext('2d'),d,st,last);$('extentLabel').textContent=st.extent+' × '+st.extent+' km · grid north ↑';$('extentV').textContent=st.extent+' km';$('offsetV').textContent=st.offset+'°';$('widthV').textContent=st.width.toFixed(1)+'×';$('opacityV').textContent=Math.round(st.opacity*100)+'%';updateOrientationControls(st,last);$('km').textContent=(last.total/1000).toLocaleString(undefined,{maximumFractionDigits:1})+' km';$('n').textContent=last.count.toLocaleString();$('swatches').replaceChildren(...[p.bg,...p.c].map(c=>{let e=document.createElement('span');e.style.background=c;return e}));for(let b of document.querySelectorAll('[data-palette]'))b.setAttribute('aria-pressed',String(Number(b.dataset.palette)===st.palette));
 $('legend').replaceChildren(...last.labels.map((label,i)=>{let row=document.createElement('div');row.className='legend-row';let sw=document.createElement('i');sw.style.background=p.c[i];let text=document.createElement('div');text.textContent=label;let meter=document.createElement('div');meter.className='meter';let fill=document.createElement('span');fill.style.background=p.c[i];fill.style.width=(last.total?last.totals[i]/last.total*100:0)+'%';meter.append(fill);text.append(meter);let val=document.createElement('b');val.textContent=(last.totals[i]/1000).toFixed(1)+' km';row.append(sw,text,val);return row}));}
function schedule(){if(!raf)raf=requestAnimationFrame(()=>{raf=0;update()})}
function sync(){updateOrientationControls(state,null);for(let k of ['rule','bins','offset','width','opacity','extent'])$(k).value=state[k];$('hierarchy').checked=state.hierarchy;$('border').checked=state.border;document.querySelectorAll('[data-class]').forEach(b=>b.checked=state.classes[Number(b.dataset.class)])}
function setData(d,warning='',preserveCrop=false){dataset=validData(d);let m=d.meta,maxExtent=m.extent_m/1000;state.extent=preserveCrop?clamp(state.extent,Math.min(1,maxExtent),maxExtent):maxExtent;$('extent').max=maxExtent;$('extent').min=Math.min(1,maxExtent);$('extent').step=.5;$('place').textContent=m.city+' / '+m.label;$('stamp').textContent=m.synthetic?'SYNTHETIC · NOT A REAL MAP':'GRID NORTH ↑';$('credit').hidden=!!m.synthetic;$('source').textContent=m.synthetic?'Synthetic test data':('OSM retrieved · '+String(m.retrieved_at||'date unavailable').slice(0,10));$('dataInfo').textContent=m.synthetic?'No OSM data loaded. This is a generated grid for testing only.':m.id+' · EPSG:'+m.epsg+' · '+d.segments.length.toLocaleString()+' segments · '+(m.retrieved_at||'date unavailable');$('notice').hidden=!warning;$('notice').textContent=warning;sync();update()}
async function load(){let token=++loadToken,select=$('studyArea'),id=select.value,label=select.selectedOptions[0].textContent; $('notice').hidden=false;$('notice').textContent='Loading '+label+'…';try{let r=await fetch('data/'+encodeURIComponent(id)+'.json');if(!r.ok)throw Error('HTTP '+r.status);let d=validData(await r.json());if(d.meta.id!==id||d.meta.synthetic)throw Error('Unexpected study area metadata');if(token===loadToken)setData(d,'',!!dataset&&!dataset.meta.synthetic)}catch(e){if(token===loadToken){let warning=label+' is not loaded yet. Generate its JSON with the R script, then reload. ('+e.message+')';if(!dataset||dataset.meta.synthetic)setData(makeDemo(),warning+' Synthetic test pattern — not geographic data.');else{$('notice').hidden=false;$('notice').textContent=warning+' Still displaying '+dataset.meta.city+'.'}}}}
function download(blob,name){let u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function filename(){return 'urban-fingerprints-'+String(dataset.meta.id).replace(/[^a-z0-9_-]/gi,'-')+'-'+state.extent+'km-'+state.rule}
function init(){
 function shiftOffset(v){state.offset=mod(v,180);$('offset').value=state.offset;schedule()}
 $('offsetMinus').onclick=()=>shiftOffset(state.offset-5);$('offsetPlus').onclick=()=>shiftOffset(state.offset+5);$('offsetReset').onclick=()=>shiftOffset(0);
 $('roseExport').onclick=()=>{if(!dataset||state.rule!=='orientation')return;download(new Blob([roseSVG(state,composition(dataset,state),{exported:true,d:dataset})],{type:'image/svg+xml'}),filename()+'-orientation-flower.svg')};
 for(let [i,p] of palettes.entries()){let b=document.createElement('button');b.dataset.palette=i;b.setAttribute('aria-pressed','false');let mini=document.createElement('div');mini.className='mini';for(let c of [p.bg,...p.c.slice(0,4)]){let e=document.createElement('i');e.style.background=c;mini.append(e)}b.append(mini,document.createTextNode(p.name));b.onclick=()=>{state.palette=i;schedule()};$('palettes').append(b)}
 for(let [i,name] of classLabels.entries()){let l=document.createElement('label');l.className='check';let b=document.createElement('input');b.type='checkbox';b.dataset.class=i;b.checked=state.classes[i];b.onchange=()=>{state.classes[i]=b.checked;schedule()};l.append(b,document.createTextNode(name));$('classes').append(l)}
 let tabs=[...document.querySelectorAll('[data-tab]')];function tab(b){for(let t of tabs){let a=t===b;t.setAttribute('aria-selected',String(a));t.tabIndex=a?0:-1;$('panel-'+t.dataset.tab).hidden=!a}}tabs.forEach((b,i)=>{b.onclick=()=>tab(b);b.onkeydown=e=>{let k=e.key==='ArrowRight'?(i+1)%tabs.length:e.key==='ArrowLeft'?(i+tabs.length-1)%tabs.length:-1;if(k>=0){e.preventDefault();tab(tabs[k]);tabs[k].focus()}}});
 for(let k of ['rule','bins','offset','width','opacity','extent'])$(k).oninput=()=>{state[k]=k==='rule'?$(k).value:Number($(k).value);if(k==='rule')updateOrientationControls(state,null);schedule()};for(let k of ['hierarchy','border'])$(k).onchange=()=>{state[k]=$(k).checked;schedule()};
 $('reset').onclick=()=>{state={...defaults,extent:dataset?dataset.meta.extent_m/1000:8,classes:[...defaults.classes]};sync();schedule()};$('studyArea').onchange=load;$('retry').onclick=load;$('demo').onclick=()=>{++loadToken;setData(makeDemo(),'Synthetic test pattern — not geographic data.')};
 $('upload').onchange=async()=>{let f=$('upload').files[0];if(!f)return;let token=++loadToken;try{let d=JSON.parse(await f.text());if(token===loadToken)setData(d)}catch(e){if(token===loadToken){$('notice').hidden=false;$('notice').textContent='Could not load file: '+e.message}}};
 $('svg').onclick=()=>{if(!dataset)return;let c=composition(dataset,state);download(new Blob([exportSVG(dataset,state,c)],{type:'image/svg+xml'}),filename()+'.svg')};
 $('png').onclick=()=>{if(!dataset)return;let canvas=document.createElement('canvas');canvas.width=W;canvas.height=W+40;let c=canvas.getContext('2d'),p=palettes[state.palette];c.fillStyle=p.bg;c.fillRect(0,0,W,W+40);draw(c,dataset,state,composition(dataset,state));c.fillStyle=p.c[0];c.font='12px sans-serif';c.fillText(dataset.meta.city+' · '+dataset.meta.label+' · '+state.extent+' km square',18,1218);c.font='11px sans-serif';c.fillText(attribution(dataset),18,1234);let name=filename()+'.png';canvas.toBlob(b=>{if(b)download(b,name)},'image/png')};sync();load();}
if(typeof document!=='undefined')init();
