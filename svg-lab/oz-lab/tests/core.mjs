// Dependency-free test for the data and Rig2D state/transform logic.
// This DOM double does not replace the optional real-browser smoke test.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {Rig2D} from '../js/rig2d.js';
const read = n => JSON.parse(fs.readFileSync(new URL('../data/'+n,import.meta.url),'utf8'));
const spec=read('scarecrow-rig.json'), faces=read('expressions.json'), palette=read('palette.json'), poses=read('scarecrow-poses.json');
class El {
  constructor(dataset={},parentElement=null){this.dataset=dataset;this.parentElement=parentElement;this.attrs={}}
  closest(q){return q==='[data-bone]'&&this.dataset.bone?this:this.parentElement?.closest(q)??null}
  setAttribute(k,v){this.attrs[k]=String(v)}
  removeAttribute(k){delete this.attrs[k]}
  getAttribute(k){return this.attrs[k]??null}
}
const root=new El();
const bones=new Map();
for (const b of spec.bones) bones.set(b.name,new El({bone:b.name},bones.get(b.parent)??root));
const eyes=['L','R'].flatMap(side=>faces.eyes.map(variant=>new El({eye:side,variant})));
const mouths=faces.mouths.map(mouth=>new El({mouth}));
const pupils=['L','R'].map(pupil=>new El({pupil}));
const selectors={'[data-bone]':[...bones.values()],'[data-fill]':[],'[data-stroke]':[],'[data-eye]':eyes,'[data-mouth]':mouths,'[data-pupil]':pupils};
root.querySelectorAll=s=>selectors[s];
const rig=new Rig2D(root,spec,faces,palette);
assert.equal(bones.size,22);
for (const [name,p] of Object.entries(poses)){
 rig.applyPose(p);
 for(const b of spec.bones){
  if(b.name==='look')continue;
  assert.equal(rig.angles[b.name],p.angles?.[b.name]??0,name+':'+b.name);
  assert.match(bones.get(b.name).getAttribute('transform'),/^translate\(.+\) rotate\(.+\)$/);
 }
}
rig.applyPose(poses.Wave);
assert.equal(bones.get('upper_arm.R').getAttribute('transform'),'translate(-36 -29) rotate(115)');
rig.setAngle('head',1000);assert.equal(rig.angles.head,45);
rig.setHips(10,20);assert.equal(bones.get('hips').getAttribute('transform'),'translate(10 -87) rotate(0)');
for(const name of Object.keys(faces.presets)){
 rig.applyExpression(name);
 assert.equal(eyes.filter(e=>e.getAttribute('display')===null).length,2);
 assert.equal(mouths.filter(e=>e.getAttribute('display')===null).length,1);
}
rig.setFace('left','Wide');rig.setFace('right','Half');rig.setFace('mouth','Teeth');
rig.setLook(40,-40);
assert.equal(pupils[0].getAttribute('transform'),'translate(-5.5 -5)');
assert.equal(rig.face.left,'Wide');assert.equal(rig.face.right,'Half');
rig.applyExpression('Blink');assert.equal(rig.face.mouth,'Teeth');assert.equal(rig.face.up,40);
const snap=rig.snapshot();snap.angles.head=999;assert.notEqual(rig.angles.head,999);
console.log('PASS: 22 bones, 7 poses, local transforms, angle limits, hip translation, 10 expressions, pupil offsets, partial presets, snapshot independence.');
