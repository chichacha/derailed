import {Rig2D} from './rig2d.js';
const $ = id => document.getElementById(id);
const json = async path => {const r=await fetch(path); if(!r.ok) throw Error(path); return r.json()};
const NS='http://www.w3.org/2000/svg';
let rig, poses, faces, selected='head', activePose='Rest', activeFace='As drawn', running=null, loopBase=null;
const status = text => $('status').textContent=text;
function buttons(el, names, callback) {
  names.forEach(name=>{const b=document.createElement('button');b.textContent=name;b.dataset.name=name;b.setAttribute('aria-pressed','false');b.addEventListener('click',()=>callback(name));el.append(b)});
}
function press(el, value) {for (const b of el.children) b.setAttribute('aria-pressed',String(b.dataset.name===value));}
function options(el, names) {for(const name of names) el.add(new Option(name,name));}
function refresh(){
  press($('poses'),activePose);press($('expressions'),activeFace);
  $('left-eye').value=rig.face.left;$('right-eye').value=rig.face.right;$('mouth').value=rig.face.mouth;
  for(const [id,val] of [['look-x',rig.face.side],['look-y',rig.face.up],['hip-x',rig.hipOffset[0]],['hip-y',rig.hipOffset[1]]]){
    $(id).value=val;$(id+'-value').value=Math.round(val)+(id.startsWith('look')?'°':'');
  }
  const b=rig.bones.get(selected);
  $('bone').value=selected;
  $('angle').min=b.limits[0];$('angle').max=b.limits[1];$('angle').value=rig.angles[selected]||0;
  $('angle-value').value=Math.round(rig.angles[selected]||0)+'°';
  drawJoints();
}
function drawJoints(){
  const overlay=rig.svg.querySelector('[data-overlay]');
  overlay.replaceChildren();
  if(!$('show-joints').checked)return;
  const svgMatrix=rig.svg.getScreenCTM();
  if(!svgMatrix)return;
  const inverse=svgMatrix.inverse();
  const points=new Map();
  for(const b of rig.spec.bones){
    if(b.name==='look')continue;
    const matrix=rig.elements.get(b.name).getScreenCTM();
    if(!matrix)continue;
    points.set(b.name,new DOMPoint(0,0).matrixTransform(inverse.multiply(matrix)));
  }
  for(const b of rig.spec.bones){
    const p=points.get(b.name),parent=points.get(b.parent);
    if(!p||!parent)continue;
    const line=document.createElementNS(NS,'line');
    for(const [k,v] of Object.entries({x1:parent.x,y1:parent.y,x2:p.x,y2:p.y,stroke:'#857B52','stroke-width':1,'stroke-dasharray':'3 4',opacity:.55,'pointer-events':'none'}))line.setAttribute(k,v);
    overlay.append(line);
  }
  for(const [name,p] of points){
    const circle=document.createElementNS(NS,'circle');
    for(const [k,v] of Object.entries({cx:p.x,cy:p.y,r:name===selected?6:4,fill:name===selected?'#CF5732':'#FBEFD8',stroke:'#CF5732','stroke-width':1.6,class:'joint','aria-label':name,role:'button',tabindex:0}))circle.setAttribute(k,v);
    const title=document.createElementNS(NS,'title');title.textContent=name;circle.append(title);
    const choose=()=>{selected=name;refresh();status('Selected: '+name)};
    circle.onclick=choose;circle.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();choose();$('bone').focus()}};
    overlay.append(circle);
  }
}
function stop(restore=false){
  if(running!==null)cancelAnimationFrame(running);
  running=null;
  if(restore&&loopBase)rig.applyPose(loopBase);
  loopBase=null;
  $('wave-loop').setAttribute('aria-pressed','false');$('walk-loop').setAttribute('aria-pressed','false');
}
function pose(name){stop();rig.applyPose(poses[name]);activePose=name;refresh();status('Pose: '+name)}
function expr(name){rig.applyExpression(name);activeFace=name;refresh();status('Expression: '+name)}
function manual(){stop();activePose=null;status('Custom pose')}
function play(kind){
  stop(); pose(kind==='wave'?'Wave':'Walk');loopBase=rig.snapshot();
  const base=loopBase;let start=null;activePose=null;
  $(kind+'-loop').setAttribute('aria-pressed','true');
  status('Playing '+kind);
  function tick(t){
    if(start===null)start=t;
    const a=Math.sin((t-start)/1000*Math.PI*2*(kind==='wave'?1:1.4));
    const set=(name,d)=>rig.setAngle(name,(base.angles[name]||0)+d);
    if(kind==='wave'){set('forearm.R',a*27);set('hand.R',a*14);set('hat_tip',a*3)}
    else{
      // Absolute oscillation around the midpoint of the two stride phases.
      rig.setAngle('thigh.R',a*27);rig.setAngle('thigh.L',-a*27);
      rig.setAngle('shin.R',-Math.max(0,a)*30);rig.setAngle('shin.L',Math.min(0,a)*30);
      rig.setAngle('upper_arm.R',-36-a*26);rig.setAngle('upper_arm.L',36-a*26);
      rig.setHips(0,Math.abs(a)*5);set('hat_tip',a*4);
    }
    refresh();running=requestAnimationFrame(tick);
  }
  running=requestAnimationFrame(tick);
}
async function init(){
  const [catalog,palette,expressions]=await Promise.all([json('data/characters.json'),json('data/palette.json'),json('data/expressions.json')]);
  const character=catalog.characters[0];faces=expressions;
  const [spec,preset,art]=await Promise.all([json(character.rig),json(character.poses),fetch(character.artwork).then(r=>{if(!r.ok)throw Error(character.artwork);return r.text()})]);poses=preset;
  const doc=new DOMParser().parseFromString(art,'image/svg+xml');
  if(doc.querySelector('parsererror'))throw Error('Invalid character SVG');
  const svg=document.importNode(doc.documentElement,true);
  $('stage').replaceChildren(svg);
  rig=new Rig2D(svg,spec,faces,palette);
  const overlay=document.createElementNS(NS,'g');overlay.setAttribute('data-overlay','joints');svg.append(overlay);
  buttons($('poses'),Object.keys(poses),pose);buttons($('expressions'),Object.keys(faces.presets),expr);
  for(const id of ['left-eye','right-eye'])options($(id),faces.eyes);options($('mouth'),faces.mouths);
  options($('bone'),spec.bones.filter(b=>b.name!=='look').map(b=>b.name));
  for(const [id,part] of [['left-eye','left'],['right-eye','right'],['mouth','mouth']])$(id).onchange=()=>{rig.setFace(part,$(id).value);activeFace=null;refresh();status('Custom expression')};
  for(const id of ['look-x','look-y'])$(id).oninput=()=>{rig.setLook(+$('look-y').value,+$('look-x').value);activeFace=null;refresh()};
  $('bone').onchange=()=>{selected=$('bone').value;refresh();status('Selected: '+selected)};
  $('angle').oninput=()=>{manual();rig.setAngle(selected,+$('angle').value);refresh()};
  $('reset-bone').onclick=()=>{manual();rig.setAngle(selected,0);refresh()};
  for(const id of ['hip-x','hip-y'])$(id).oninput=()=>{manual();rig.setHips(+$('hip-x').value,+$('hip-y').value);refresh()};
  $('show-joints').onchange=drawJoints;
  $('reset').onclick=()=>{pose('Rest');expr('As drawn');status('Reset to rest')};
  $('wave-loop').onclick=()=>play('wave');$('walk-loop').onclick=()=>play('walk');$('stop-loop').onclick=()=>{stop();refresh();status('Motion paused')};
  $('export').onclick=()=>{
    const blob=new Blob([rig.exportSVG()],{type:'image/svg+xml'});
    const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='oz-scarecrow-pose.svg';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
    status('Editable SVG exported');
  };
  window.addEventListener('resize',drawJoints);
  refresh();status('Ready · '+spec.bones.length+' named bones');
  // Read-only debugging entry point for exercises and smoke checks.
  window.ozLab={rig,poses,faces};
}
init().catch(err=>{console.error(err);status('Could not load project. Start a local web server (see README).');$('stage').textContent='Unable to load character assets.'});
