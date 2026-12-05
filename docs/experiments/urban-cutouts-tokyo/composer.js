'use strict';
const $=id=>document.getElementById(id),W=1600;
const areas={shibuya:'Shibuya',ginza:'Ginza',hiroo:'Hiroo',kamata:'Kamata',yokohama:'Yokohama',machida:'Machida',fujisawa:'Fujisawa',sangenjaya:'Sangenjaya',tsujido:'Tsujido',kamiooka:'Kamiooka',unoki:'Unoki',niijima:'Niijima'},AREA_M=4000,MAX_KM=AREA_M/1000;
const japanese={shibuya:'渋谷',ginza:'銀座',hiroo:'広尾',kamata:'蒲田',yokohama:'横浜',machida:'町田',fujisawa:'藤沢',sangenjaya:'三軒茶屋',tsujido:'辻堂',kamiooka:'上大岡',unoki:'鵜の木',niijima:'新島'};
const palettes=[
 {name:'Tokyo Pop',bg:'#18234b',c:['#f9c32a','#f25586','#72dec6','#a5b8ff','#fd854f','#d8ef82','#efe0c8','#bd90e7']},
 {name:'Porcelain',bg:'#eae7df',c:['#12385d','#245983','#42789c','#6296ae','#477e89','#789aa5','#9ab7c3','#233f74']},
 {name:'Candy Shop',bg:'#ffe7d2',c:['#ed3775','#263ec4','#009a8e','#f29013','#a23bd1','#ef5945','#166db5','#69a719']},
 {name:'Electric Blue',bg:'#173cc7',c:['#f8e95a','#ff8dbb','#9bf2d3','#ff9b48','#d6aaff','#f6efe5','#b6f45f','#6bc9ff']},
 {name:'Cherry Cola',bg:'#651e39',c:['#ffcb78','#ff7a9e','#f7efe0','#81d9c9','#df9df2','#f99752','#b8d46b','#7fbcff']},
 {name:'Lemon Sorbet',bg:'#fce579',c:['#e83c7a','#3341b4','#007d87','#8e3b9c','#d54a2a','#255b83','#2e8156','#f7f0e1']},
 {name:'Mint Arcade',bg:'#d2f4e2',c:['#da3269','#3045c9','#bd54c6','#e58413','#166f7d','#c7493d','#6750a9','#34834f']},
 {name:'Plum Jam',bg:'#29183e',c:['#ff558d','#ffcb5b','#5ae4d2','#8d9fff','#ef8350','#de9bea','#c6f879','#f7e5d6']},
 {name:'Ultramarine & Ink',bg:'#faf0df',c:['#193dc3','#e84245','#008b91','#f1a116','#964ed0','#315c9e','#eb6b91','#3d7556']},
 {name:'Shibuya After Dark',bg:'#15151b',c:['#ff416c','#ffca38','#44d2d1','#597dff','#ff8047','#d89bff','#a4e668','#fff1df']},
 {name:'Ginza Paper',bg:'#fff5df',c:['#d52453','#1d42c4','#ed9027','#15938c','#8a43bf','#dc596e','#4376a1','#839a32']}
];
const defaults={rule:'confetti',palette:0,extent:1.5,cx:0,cy:0,opacity:1,minArea:0,outline:false,lift:false,seed:42};
const specs={
 area:{title:'The scale of a building.',labels:['Under 50 m²','50–150 m²','150–500 m²','500–1,500 m²','1,500 m² and over'],note:'Colour encodes full mapped footprint area, not total floor area.'},
 compact:{title:'The geometry of a shape.',labels:['0–0.25','0.25–0.50','0.50–0.75','0.75–1.00'],note:'Compactness = 4π × area / perimeter². A circle is 1; elongated or complex shapes have lower values.'},
 type:{title:'The language of tags.',labels:['Generic / yes','Residential','Commercial / retail','Industrial / warehouse','Civic / institutional','Other tagged type'],note:'Broad groups of OSM building tags, not verified current uses. Generic building=yes provides no specific type.'},
 confetti:{title:'A handful of confetti.',labels:['Colour 1','Colour 2','Colour 3','Colour 4','Colour 5','Colour 6','Colour 7','Colour 8'],note:'Stable colour assignment from OSM feature identifier and seed; not a measured building property.'},
 mono:{title:'Shape alone.',labels:['Mapped footprints'],note:'All selected building footprints share one colour.'}
};
let state={...defaults},data=null,raf=0,token=0;
function esc(s){return String(s).replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[x]))}
function hash(s){let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);return h>>>0}
function group(f,st){
 if(st.rule==='area')return f.area_m2<50?0:f.area_m2<150?1:f.area_m2<500?2:f.area_m2<1500?3:4;
 if(st.rule==='compact')return Math.min(3,Math.floor(f.compactness*4));
 if(st.rule==='confetti')return hash(f.id+'|'+st.seed)%8;
 if(st.rule==='type'){
  let t=f.type;
  if(t==='yes')return 0;
  if(['house','apartments','residential','detached','terrace','semidetached_house','bungalow','dormitory','cabin','static_caravan'].includes(t))return 1;
  if(['commercial','retail','office','supermarket','hotel','kiosk'].includes(t))return 2;
  if(['industrial','warehouse','factory','manufacture'].includes(t))return 3;
  if(['school','university','hospital','civic','public','government','church','cathedral','library','kindergarten','fire_station','train_station'].includes(t))return 4;
  return 5;
 }
 return 0;
}
function validate(d){
 if(d?.meta?.schema_version!==1||!Object.prototype.hasOwnProperty.call(areas,d.meta.id)||!Number.isFinite(d.meta.extent_m)||d.meta.extent_m!==AREA_M||!Array.isArray(d.features)||!d.features.length)throw Error('Unexpected building schema. Run script 07.');
 let ids=new Set();
 for(let f of d.features){
  if(typeof f.id!=='string'||ids.has(f.id)||typeof f.type!=='string'||!Number.isFinite(f.area_m2)||f.area_m2<=0||!Number.isFinite(f.compactness)||f.compactness<0||f.compactness>1||!Array.isArray(f.polygons)||!f.polygons.length)throw Error('Invalid building feature');
  ids.add(f.id);let box=[Infinity,Infinity,-Infinity,-Infinity],parts=[];
  for(let poly of f.polygons){
   if(!Array.isArray(poly)||!poly.length)throw Error('Invalid polygon');
   for(let ring of poly){
    if(!Array.isArray(ring)||ring.length<4||!ring.every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)))throw Error('Invalid ring');
    if(ring[0][0]!==ring.at(-1)[0]||ring[0][1]!==ring.at(-1)[1])throw Error('Open ring');
    for(let [x,y] of ring){box[0]=Math.min(box[0],x);box[1]=Math.min(box[1],y);box[2]=Math.max(box[2],x);box[3]=Math.max(box[3],y)}
    parts.push('M'+ring.map(p=>p[0]+' '+(-p[1])).join('L')+'Z');
   }
  }
  f.box=box;f.path=parts.join('');
 }
 return d;
}
function visible(f,st){let h=st.extent*500,b=f.box;return f.area_m2>=st.minArea&&b[0]<=st.cx+h&&b[1]<=st.cy+h&&b[2]>=st.cx-h&&b[3]>=st.cy-h}
function composition(d,st){let h=st.extent*500,scale=W/(2*h),p=palettes[st.palette];return {h,scale,p,features:d.features.filter(f=>visible(f,st))}}
function contrast(bg){return parseInt(bg.slice(1,3),16)*.299+parseInt(bg.slice(3,5),16)*.587+parseInt(bg.slice(5,7),16)*.114>145?'#283044':'#fff7df'}
function draw(ctx,d,st){let c=composition(d,st);ctx.clearRect(0,0,W,W);ctx.fillStyle=c.p.bg;ctx.fillRect(0,0,W,W);ctx.save();ctx.beginPath();ctx.rect(0,0,W,W);ctx.clip();ctx.translate(W/2-st.cx*c.scale,W/2+st.cy*c.scale);ctx.scale(c.scale,c.scale);
 for(let f of c.features){let path=f.canvasPath||(f.canvasPath=new Path2D(f.path));if(st.lift){ctx.save();ctx.translate(1.8/c.scale,2.3/c.scale);ctx.fillStyle='#241b20';ctx.globalAlpha=.22*st.opacity;ctx.fill(path,'evenodd');ctx.restore()}ctx.globalAlpha=st.opacity;ctx.fillStyle=c.p.c[group(f,st)];ctx.fill(path,'evenodd');if(st.outline){ctx.strokeStyle=contrast(c.p.bg);ctx.lineWidth=.65/c.scale;ctx.globalAlpha=.55*st.opacity;ctx.stroke(path)}}
 ctx.restore();return c;
}
function caption(d,st){return d.meta.city+' / '+d.meta.label+' · '+st.extent+' km square · centre offset '+Math.round(st.cx)+' m E, '+Math.round(st.cy)+' m N'}
const attribution='© OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright';
function exportSVG(d,st){let c=composition(d,st),out='<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'" height="'+(W+52)+'" viewBox="0 0 '+W+' '+(W+52)+'"><title>'+esc(caption(d,st))+'</title><desc>'+esc(attribution+'; '+st.rule)+'</desc><rect width="100%" height="100%" fill="'+c.p.bg+'"/><defs><clipPath id="crop"><rect width="'+W+'" height="'+W+'"/></clipPath></defs><g clip-path="url(#crop)"><g transform="translate('+(W/2-st.cx*c.scale)+' '+(W/2+st.cy*c.scale)+') scale('+c.scale+')">';
 for(let f of c.features){let path='<path d="'+f.path+'" fill-rule="evenodd"';if(st.lift)out+=path+' transform="translate('+(1.8/c.scale)+' '+(2.3/c.scale)+')" fill="#241b20" opacity="'+(.22*st.opacity)+'"/>';out+=path+' fill="'+c.p.c[group(f,st)]+'" fill-opacity="'+st.opacity+'"'+(st.outline?' stroke="'+contrast(c.p.bg)+'" stroke-width="'+(.65/c.scale)+'" stroke-opacity="'+(.55*st.opacity)+'"':'')+'/>'}
 return out+'</g></g><g fill="'+contrast(c.p.bg)+'" font-family="sans-serif" font-size="16"><text x="16" y="'+(W+22)+'">'+esc(caption(d,st))+'</text><text x="16" y="'+(W+42)+'">'+esc(attribution)+'</text></g></svg>';
}
function clampCentre(st){let limit=Math.max(0,AREA_M/2-st.extent*500);st.cx=Math.max(-limit,Math.min(limit,st.cx));st.cy=Math.max(-limit,Math.min(limit,st.cy));return st}
function zoomTo(extent){state.extent=Math.max(.25,Math.min(MAX_KM,Math.round(extent*4)/4));clampCentre(state);$('extent').value=state.extent;schedule()}
let overviewCache=null;
function drawOverview(d,st){let canvas=$('overview'),ctx=canvas.getContext('2d'),size=canvas.width,scale=size/AREA_M;
 if(!overviewCache||overviewCache.dataset!==d){let base=document.createElement('canvas');base.width=base.height=size;let g=base.getContext('2d');g.fillStyle='#ede8df';g.fillRect(0,0,size,size);g.save();g.translate(size/2,size/2);g.scale(scale,scale);g.fillStyle='#636875';for(let f of d.features){let p=f.canvasPath||(f.canvasPath=new Path2D(f.path));g.fill(p,'evenodd')}g.restore();overviewCache={dataset:d,canvas:base}}
 ctx.clearRect(0,0,size,size);ctx.drawImage(overviewCache.canvas,0,0);let x=size/2+(st.cx-st.extent*500)*scale,y=size/2+(-st.cy-st.extent*500)*scale,w=st.extent*1000*scale;
 ctx.fillStyle='rgba(229,55,131,.16)';ctx.fillRect(x,y,w,w);ctx.strokeStyle='#d52367';ctx.lineWidth=2;ctx.strokeRect(x,y,w,w);
}
function update(){let st=state,p=palettes[st.palette],spec=specs[st.rule];
 $('positionLabel').textContent='Centre offset: '+Math.round(st.cx)+' m E / '+Math.round(st.cy)+' m N';$('extentLabel').textContent=st.extent+' × '+st.extent+' km · grid north ↑';$('extentV').textContent=st.extent+' km';$('opacityV').textContent=Math.round(st.opacity*100)+'%';$('minAreaV').textContent=st.minArea+' m²';$('seedV').textContent=st.seed;$('seedField').hidden=st.rule!=='confetti';$('legendTitle').textContent=spec.title;$('legendNote').textContent=spec.note;
 document.querySelectorAll('[data-palette]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.palette)===st.palette)));
 $('legend').replaceChildren(...spec.labels.map((label,i)=>{let row=document.createElement('div'),sw=document.createElement('i'),text=document.createElement('span');row.className='legend-row';sw.style.background=p.c[i];text.textContent=label;row.append(sw,text);return row}));
 if(data){let comp=draw($('art').getContext('2d'),data,st);drawOverview(data,st);$('frameStats').textContent=comp.features.length.toLocaleString()+' candidate footprints in crop (bounding-box overlap; includes edge features)';$('source').textContent=data.features.length.toLocaleString()+' mapped features in loaded 4 km study · '+(data.meta.retrieved_at?'retrieved '+String(data.meta.retrieved_at).slice(0,10):'retrieval date unavailable')}
}
function schedule(){if(!raf)raf=requestAnimationFrame(()=>{raf=0;update()})}
function setData(d){let next=validate(d),changed=!data||data.meta.id!==next.meta.id;data=next;if(changed){state.cx=state.cy=0;}clampCentre(state);$('studyArea').value=data.meta.id;$('place').textContent=data.meta.label+' · '+japanese[data.meta.id];$('notice').hidden=true;$('credit').hidden=false;$('svg').disabled=$('png').disabled=false;update()}
function error(e){$('notice').hidden=false;$('notice').textContent='Selected geometry not loaded: '+e.message+'. Generate the selected area with script 07 from the repository root, then reload.'+(data?' Still displaying '+data.meta.label+'.':'')}
async function load(){let t=++token,id=$('studyArea').value;$('notice').hidden=false;$('notice').textContent='Loading '+areas[id]+' footprints…';try{let r=await fetch('data/'+encodeURIComponent(id)+'.json');if(!r.ok)throw Error('HTTP '+r.status);let d=await r.json();if(d.meta?.id!==id)throw Error('Unexpected study area');if(t===token)setData(d)}catch(e){if(t===token)error(e)}}
function sync(){for(let k of ['rule','extent','opacity','minArea','seed'])$(k).value=state[k];for(let k of ['outline','lift'])$(k).checked=state[k]}
function download(blob,name){let u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function filename(){return 'urban-cutouts-tokyo-'+data.meta.id+'-'+state.extent+'km-e'+Math.round(state.cx)+'-n'+Math.round(state.cy)+'-'+state.rule}
function init(){
 const art=$('art'),overview=$('overview');let drag=null;
 art.addEventListener('pointerdown',e=>{if(!data||e.button!==0||drag)return;let rect=art.getBoundingClientRect();drag={id:e.pointerId,x:e.clientX,y:e.clientY,cx:state.cx,cy:state.cy,metres:state.extent*1000/rect.width};art.setPointerCapture(e.pointerId);art.classList.add('dragging')});
 art.addEventListener('pointermove',e=>{if(!drag||e.pointerId!==drag.id)return;state.cx=drag.cx-(e.clientX-drag.x)*drag.metres;state.cy=drag.cy+(e.clientY-drag.y)*drag.metres;clampCentre(state);schedule()});
 function endDrag(e){if(drag&&drag.id===e.pointerId){drag=null;art.classList.remove('dragging')}}
 for(let type of ['pointerup','pointercancel','lostpointercapture'])art.addEventListener(type,endDrag);
 function moveOverview(e){if(!data)return;let r=overview.getBoundingClientRect();state.cx=((e.clientX-r.left)/r.width-.5)*AREA_M;state.cy=(.5-(e.clientY-r.top)/r.height)*AREA_M;clampCentre(state);schedule()}
 overview.addEventListener('pointerdown',e=>{if(!data||e.button!==0)return;overview.setPointerCapture(e.pointerId);moveOverview(e)});
 overview.addEventListener('pointermove',e=>{if(overview.hasPointerCapture(e.pointerId))moveOverview(e)});
 function keyboard(e){if(!data)return;let step=state.extent*100;switch(e.key){case 'ArrowLeft':state.cx-=step;break;case 'ArrowRight':state.cx+=step;break;case 'ArrowUp':state.cy+=step;break;case 'ArrowDown':state.cy-=step;break;case '+':case '=':zoomTo(state.extent-.25);break;case '-':zoomTo(state.extent+.25);break;default:return}e.preventDefault();clampCentre(state);schedule()}
 art.addEventListener('keydown',keyboard);overview.addEventListener('keydown',keyboard);
 $('recenter').onclick=()=>{state.cx=state.cy=0;schedule()};$('studyArea').onchange=load;
 palettes.forEach((p,i)=>{let b=document.createElement('button'),mini=document.createElement('div');b.dataset.palette=i;b.type='button';mini.className='mini';mini.style.background=p.bg;p.c.forEach(c=>{let e=document.createElement('i');e.style.background=c;mini.append(e)});b.append(mini,document.createTextNode(p.name));b.onclick=()=>{state.palette=i;schedule()};$('palettes').append(b)});
 for(let k of ['rule','extent','opacity','minArea','seed'])$(k).oninput=()=>{state[k]=k==='rule'?$(k).value:Number($(k).value);clampCentre(state);schedule()};
 for(let k of ['outline','lift'])$(k).onchange=()=>{state[k]=$(k).checked;schedule()};
 $('reset').onclick=()=>{state={...defaults,cx:state.cx,cy:state.cy,extent:state.extent};sync();schedule()};$('reload').onclick=load;$('upload').onchange=async()=>{let f=$('upload').files[0];if(!f)return;let t=++token;try{let d=JSON.parse(await f.text());if(t===token)setData(d)}catch(e){if(t===token)error(e)}};
 $('svg').onclick=()=>{if(data)download(new Blob([exportSVG(data,state)],{type:'image/svg+xml'}),filename()+'.svg')};
 $('png').onclick=()=>{if(!data)return;let canvas=document.createElement('canvas');canvas.width=W;canvas.height=W+52;let ctx=canvas.getContext('2d'),p=palettes[state.palette];ctx.fillStyle=p.bg;ctx.fillRect(0,0,W,W+52);draw(ctx,data,state);ctx.fillStyle=contrast(p.bg);ctx.font='16px sans-serif';ctx.fillText(caption(data,state),16,W+22);ctx.fillText(attribution,16,W+42);let name=filename()+'.png';canvas.toBlob(b=>{if(b)download(b,name)},'image/png')};
 sync();update();load();
}
if(typeof document!=='undefined')init();
