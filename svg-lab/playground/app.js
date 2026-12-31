import { Character } from '../src/character.js';
const oz = '../characters/oz/';
const characters = {lion:'Lion',scarecrow:'Scarecrow','tin-woodman':'Tin Woodman',girl:'Girl',terrier:'Terrier',crow:'Crow'};
const $ = id => document.getElementById(id);
let current, instance, presets, timer, token = 0;
const fetchOK = async url => { const r = await fetch(url); if (!r.ok) throw Error(url + ': ' + r.status); return r; };
function sync() {
  if (!instance) return;
  for (const key of ['eyes','mouth','head','tail']) $(key).value = instance.state[key];
  for (const key of ['head','tail']) $(key+'-value').textContent = instance.state[key]+'°';
}
function stop() {
  clearInterval(timer); timer = undefined;
  $('animate').textContent = 'Play idle'; $('animate').setAttribute('aria-pressed','false');
  if(instance) instance.setPose(instance.state);
}
async function select(id) {
  const request = ++token;
  stop(); instance = undefined; current = id;
  $('download').disabled = true; $('controls').hidden = true; $('static-info').hidden = true;
  $('art').replaceChildren(); $('status').textContent = 'Loading artwork…'; $('name').textContent = characters[id];
  for(const b of $('characters').children) b.setAttribute('aria-pressed',String(b.dataset.id===id));
  try {
    const based = id==='lion'?'rigs':'assets';
    const xml = await (await fetchOK(oz+based+'/'+id+'.svg')).text();
    const svg = new DOMParser().parseFromString(xml,'image/svg+xml').documentElement;
    if(svg.localName!=='svg') throw Error('Invalid SVG');
    let rig, ex;
    if(id==='lion') [rig,ex] = await Promise.all([fetchOK(oz+'rigs/lion.json').then(r=>r.json()),fetchOK(oz+'expressions/lion.json').then(r=>r.json())]);
    if(request!==token) return;
    const node = document.importNode(svg,true);
    $('art').replaceChildren(node); $('art').setAttribute('aria-label',characters[id]);
    if(rig) {
      instance = new Character(node,rig); presets=ex;
      $('expression').replaceChildren(new Option('Custom','custom'),...Object.keys(ex).map(k=>new Option(k,k)));
      $('expression').value='happy'; sync(); $('controls').hidden=false;
    } else $('static-info').hidden=false;
    $('download').disabled=false; $('status').textContent = rig?'Interactive rig · SVG':'Editable source asset · SVG';
  } catch(e) { if(request===token) $('status').textContent='Could not load artwork: '+e.message; }
}
for(const [id,name] of Object.entries(characters)) {
  const b=document.createElement('button'); b.textContent=name; b.dataset.id=id; b.setAttribute('aria-pressed','false'); b.onclick=()=>select(id); $('characters').append(b);
}
$('expression').onchange=()=>{if(instance && presets[$('expression').value]) { stop(); instance.setPose(presets[$('expression').value]); sync(); }};
for(const key of ['eyes','mouth','head','tail']) $(key).oninput=()=>{if(!instance)return; stop(); const value=$(key).value; if(key==='eyes'||key==='mouth')instance.setVariant(key,value);else instance.setAngle(key,Number(value)); $('expression').value='custom';sync();};
$('reset').onclick=()=>{if(instance){stop();instance.reset();$('expression').value='happy';sync();}};
$('animate').onclick=()=>{
  if(!instance)return;
  if(timer){stop();return;}
  $('animate').textContent='Stop idle';$('animate').setAttribute('aria-pressed','true');
  let frame=0;
  timer=setInterval(()=>{
    frame++; const phase=frame/12;
    instance.setAngle('head',instance.state.head+3*Math.sin(phase*2),false);
    instance.setAngle('tail',instance.state.tail+6*Math.sin(phase*3),false);
    instance.setVariant('eyes',frame%39<3?'closed':instance.state.eyes,false);
  },1000/12);
};
$('download').onclick=()=>{
  const svg=$('art').querySelector('svg');if(!svg)return;
  const blob=new Blob([new XMLSerializer().serializeToString(svg)],{type:'image/svg+xml'});
  const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=current+'-pose.svg';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
select('lion');
