'use strict';
const $=id=>document.getElementById(id),W=1600;
const palettes=[
 {name:'Paper Parade',bg:'#f2e6cf',c:['#d23f55','#1b7081','#c08b21','#364c99','#7d5594','#5f854f','#ce7552','#243c50']},
 {name:'Tokyo Pop',bg:'#18234b',c:['#f9c32a','#f25586','#72dec6','#a5b8ff','#fd854f','#d8ef82','#efe0c8','#bd90e7']},
 {name:'Pacific Modern',bg:'#f3e5c9',c:['#bf3f2c','#165b68','#b98419','#4b8275','#344a73','#9b526b','#566d3a','#cb7542']},
 {name:'Japanese Print',bg:'#eee6d5',c:['#263e64','#b74b40','#9a7837','#477e73','#537c9d','#7c5266','#667242','#ca835c']},
 {name:'Playground',bg:'#f2b75c',c:['#b43172','#272d85','#186a60','#fcf0cf','#783a82','#c63e36','#2c526e','#759d35']},
 {name:'Porcelain',bg:'#eae7df',c:['#12385d','#245983','#42789c','#6296ae','#477e89','#789aa5','#9ab7c3','#233f74']}
];
const defaults={rule:'area',palette:0,extent:2,opacity:1,minArea:0,outline:false,lift:false,seed:42};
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
 if(d?.meta?.schema_version!==1||d.meta.id!=='victoria-inner-harbour'||!Number.isFinite(d.meta.extent_m)||d.meta.extent_m!==8000||!Array.isArray(d.features)||!d.features.length)throw Error('Unexpected building schema. Run script 06.');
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
function visible(f,st){let h=st.extent*500,b=f.box;return f.area_m2>=st.minArea&&b[0]<=h&&b[1]<=h&&b[2]>=-h&&b[3]>=-h}
function composition(d,st){let h=st.extent*500,scale=W/(2*h),p=palettes[st.palette];return {h,scale,p,features:d.features.filter(f=>visible(f,st))}}
function contrast(bg){return parseInt(bg.slice(1,3),16)*.299+parseInt(bg.slice(3,5),16)*.587+parseInt(bg.slice(5,7),16)*.114>145?'#283044':'#fff7df'}
function draw(ctx,d,st){let c=composition(d,st);ctx.clearRect(0,0,W,W);ctx.fillStyle=c.p.bg;ctx.fillRect(0,0,W,W);ctx.save();ctx.beginPath();ctx.rect(0,0,W,W);ctx.clip();ctx.translate(W/2,W/2);ctx.scale(c.scale,c.scale);
 for(let f of c.features){let path=f.canvasPath||(f.canvasPath=new Path2D(f.path));if(st.lift){ctx.save();ctx.translate(1.8/c.scale,2.3/c.scale);ctx.fillStyle='#241b20';ctx.globalAlpha=.22*st.opacity;ctx.fill(path,'evenodd');ctx.restore()}ctx.globalAlpha=st.opacity;ctx.fillStyle=c.p.c[group(f,st)];ctx.fill(path,'evenodd');if(st.outline){ctx.strokeStyle=contrast(c.p.bg);ctx.lineWidth=.65/c.scale;ctx.globalAlpha=.55*st.opacity;ctx.stroke(path)}}
 ctx.restore();return c;
}
function caption(d,st){return d.meta.city+' / '+d.meta.label+' · '+st.extent+' km square'}
const attribution='© OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright';
function exportSVG(d,st){let c=composition(d,st),out='<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'" height="'+(W+52)+'" viewBox="0 0 '+W+' '+(W+52)+'"><title>'+esc(caption(d,st))+'</title><desc>'+esc(attribution+'; '+st.rule)+'</desc><rect width="100%" height="100%" fill="'+c.p.bg+'"/><defs><clipPath id="crop"><rect width="'+W+'" height="'+W+'"/></clipPath></defs><g clip-path="url(#crop)"><g transform="translate('+W/2+' '+W/2+') scale('+c.scale+')">';
 for(let f of c.features){let path='<path d="'+f.path+'" fill-rule="evenodd"';if(st.lift)out+=path+' transform="translate('+(1.8/c.scale)+' '+(2.3/c.scale)+')" fill="#241b20" opacity="'+(.22*st.opacity)+'"/>';out+=path+' fill="'+c.p.c[group(f,st)]+'" fill-opacity="'+st.opacity+'"'+(st.outline?' stroke="'+contrast(c.p.bg)+'" stroke-width="'+(.65/c.scale)+'" stroke-opacity="'+(.55*st.opacity)+'"':'')+'/>'}
 return out+'</g></g><g fill="'+contrast(c.p.bg)+'" font-family="sans-serif" font-size="16"><text x="16" y="'+(W+22)+'">'+esc(caption(d,st))+'</text><text x="16" y="'+(W+42)+'">'+esc(attribution)+'</text></g></svg>';
}
function update(){let st=state,p=palettes[st.palette],spec=specs[st.rule];
 $('extentLabel').textContent=st.extent+' × '+st.extent+' km · grid north ↑';$('extentV').textContent=st.extent+' km';$('opacityV').textContent=Math.round(st.opacity*100)+'%';$('minAreaV').textContent=st.minArea+' m²';$('seedV').textContent=st.seed;$('seedField').hidden=st.rule!=='confetti';$('legendTitle').textContent=spec.title;$('legendNote').textContent=spec.note;
 document.querySelectorAll('[data-palette]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.palette)===st.palette)));
 $('legend').replaceChildren(...spec.labels.map((label,i)=>{let row=document.createElement('div'),sw=document.createElement('i'),text=document.createElement('span');row.className='legend-row';sw.style.background=p.c[i];text.textContent=label;row.append(sw,text);return row}));
 if(data){draw($('art').getContext('2d'),data,st);$('source').textContent=data.features.length.toLocaleString()+' mapped features in loaded 8 km study · '+(data.meta.retrieved_at?'retrieved '+String(data.meta.retrieved_at).slice(0,10):'retrieval date unavailable')}
}
function schedule(){if(!raf)raf=requestAnimationFrame(()=>{raf=0;update()})}
function setData(d){data=validate(d);$('place').textContent=data.meta.city+' / '+data.meta.label;$('notice').hidden=true;$('credit').hidden=false;$('svg').disabled=$('png').disabled=false;update()}
function error(e){$('notice').hidden=false;$('notice').textContent='Victoria geometry not loaded: '+e.message+'. Run source("scripts/06_prepare_urban_cutouts.R") from the repository root, then reload.'+(data?' Still displaying the previous dataset.':'')}
async function load(){let t=++token;$('notice').hidden=false;$('notice').textContent='Loading Victoria footprints…';try{let r=await fetch('data/victoria-inner-harbour.json');if(!r.ok)throw Error('HTTP '+r.status);let d=await r.json();if(t===token)setData(d)}catch(e){if(t===token)error(e)}}
function sync(){for(let k of ['rule','extent','opacity','minArea','seed'])$(k).value=state[k];for(let k of ['outline','lift'])$(k).checked=state[k]}
function download(blob,name){let u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function filename(){return 'urban-cutouts-victoria-'+state.extent+'km-'+state.rule}
function init(){palettes.forEach((p,i)=>{let b=document.createElement('button'),mini=document.createElement('div');b.dataset.palette=i;b.type='button';mini.className='mini';mini.style.background=p.bg;p.c.forEach(c=>{let e=document.createElement('i');e.style.background=c;mini.append(e)});b.append(mini,document.createTextNode(p.name));b.onclick=()=>{state.palette=i;schedule()};$('palettes').append(b)});
 for(let k of ['rule','extent','opacity','minArea','seed'])$(k).oninput=()=>{state[k]=k==='rule'?$(k).value:Number($(k).value);schedule()};
 for(let k of ['outline','lift'])$(k).onchange=()=>{state[k]=$(k).checked;schedule()};
 $('reset').onclick=()=>{state={...defaults};sync();schedule()};$('reload').onclick=load;$('upload').onchange=async()=>{let f=$('upload').files[0];if(!f)return;let t=++token;try{let d=JSON.parse(await f.text());if(t===token)setData(d)}catch(e){if(t===token)error(e)}};
 $('svg').onclick=()=>{if(data)download(new Blob([exportSVG(data,state)],{type:'image/svg+xml'}),filename()+'.svg')};
 $('png').onclick=()=>{if(!data)return;let canvas=document.createElement('canvas');canvas.width=W;canvas.height=W+52;let ctx=canvas.getContext('2d'),p=palettes[state.palette];ctx.fillStyle=p.bg;ctx.fillRect(0,0,W,W+52);draw(ctx,data,state);ctx.fillStyle=contrast(p.bg);ctx.font='16px sans-serif';ctx.fillText(caption(data,state),16,W+22);ctx.fillText(attribution,16,W+42);let name=filename()+'.png';canvas.toBlob(b=>{if(b)download(b,name)},'image/png')};
 sync();update();load();
}
if(typeof document!=='undefined')init();
