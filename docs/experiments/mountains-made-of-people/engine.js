import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
const $=id=>document.getElementById(id);
const stage=$('stage'), fmt=new Intl.NumberFormat('en',{maximumFractionDigits:1});
const palettes={
 Spectrum:{bg:'#e5d7ca',stops:['#32282d','#34296a','#1767a0','#1e9fac','#eed36e','#e45b4d']},
 Ember:{bg:'#e6d6c5',stops:['#372327','#63352f','#9e4e35','#ce703c','#edb265','#fff1ae']},
 Porcelain:{bg:'#e8e5df',stops:['#c4ced8','#9dacc3','#6985af','#3a6197','#183b70','#11294c']},
 'Tokyo Pop':{bg:'#e8e0d4',stops:['#352d49','#7259a7','#3e98a5','#b2d862','#ffb54b','#f15b87']},
 Midnight:{bg:'#141d29',stops:['#263041','#384e85','#397bc0','#5bc3ca','#f0ca6c','#ff805e']}
};
const regionNames={japan:'Japan',kanto:'Greater Tokyo / Kanto',kansai:'Kansai',demo:'Imaginary Worlds'};
const scene=new THREE.Scene(), camera=new THREE.PerspectiveCamera(37,1,.1,3000);
let renderer;
try{renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});}catch(e){$('status').textContent='WebGL is unavailable on this device.';throw e;}
renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));renderer.outputColorSpace=THREE.SRGBColorSpace;stage.prepend(renderer.domElement);
renderer.domElement.setAttribute('aria-label','Rotatable 3D population sculpture');
const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.autoRotateSpeed=.45;controls.maxPolarAngle=Math.PI/2-.025;controls.minDistance=.5;controls.maxDistance=1400;
scene.add(new THREE.HemisphereLight(0xfff6e7,0x65576b,2.1));
const key=new THREE.DirectionalLight(0xffe6cf,2.3);key.position.set(-100,200,100);scene.add(key);
const fill=new THREE.DirectionalLight(0xdceaff,.65);fill.position.set(100,60,-150);scene.add(fill);
const dummy=new THREE.Object3D(),ray=new THREE.Raycaster(),pointer=new THREE.Vector2();
const geometry=new THREE.CylinderGeometry(1,1,1,6,1);const material=new THREE.MeshStandardMaterial({roughness:.83,metalness:0});
let mesh=null,rows=[],meta=null,extent=100,origin=[0,0],unit=1,maxValue=0,request=0,down=null;
// Keep the seed stable when changing colours or returning to the demo.
let demoSeed = Math.floor(Math.random()*4294967296) >>> 0;
function synthetic(seed) {
  // Siblings, not strangers: each world shares an archipelago-shaped spine.
  let state = seed >>> 0;
  function random() {
    state = (state + 0x6D2B79F5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), state | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  const range = (a,b) => a + (b-a)*random();
  const amp = range(10,14), frequency = range(.043,.053);
  const tilt = range(.19,.28), phase = range(-.35,.35);
  const width = range(4.5,6), swell = range(3,5);
  const widthPhase = range(-.7,.7), texture = range(0,6.28);
  const spine = j => amp*Math.sin(j*frequency+phase)+j*tilt;
  const halfWidth = j => width+swell*Math.sin(j*.1+widthPhase)**2;
  // Anchor imaginary cities on land, rather than scattering peaks into the sea.
  const peaks = [-35,-13,18,34].map((anchor,i)=>{
    const j = anchor+range(-5,5);
    return {x:spine(j)+range(-2.2,2.2),z:j*.866,
      intensity:[4200,14000,8500,3600][i]*range(.75,1.25),
      sx:range(12,25),sz:range(17,32)};
  });
  const rows=[];
  for(let j=-48;j<=48;j++) {
    for(let i=-38;i<=38;i++) {
      const x=i+((j+48)%2)*.5,z=j*.866,center=spine(j);
      // Smooth coastline variation and a slight taper at the ends.
      const taper=Math.max(.48,1-.52*(Math.abs(j)/49)**6);
      const edge=halfWidth(j)*taper+.7*Math.sin(j*.31+texture);
      if(Math.abs(x-center)>edge)continue;
      const cities=peaks.reduce((sum,p)=>sum+p.intensity*Math.exp(-((x-p.x)**2/p.sx+(z-p.z)**2/p.sz)),0);
      const corridor=range(35,95)*Math.exp(-((x-center)**2)/8);
      const grain=.55+.45*random();
      const population=Math.round(12+cities*grain+corridor+130*Math.sin(i*.9+j*.35+texture)**6);
      rows.push(['demo-'+(rows.length+1),x,z,population,.866]);
    }
  }
  return {schema:1,synthetic:true,seed,rows,source:'Imaginary Worlds · seeded procedural landscape. All locations and population values are invented; not Kontur or H3 observations.'};
}

function syncWorldControls() {
  const visible = $('region').value === 'demo';
  $('worldControls').hidden = !visible;
  $('worldSeed').value = String(demoSeed);
}
function validate(d){if(d.schema!==1||!Array.isArray(d.rows)||!d.rows.length||d.rows.some(r=>!Array.isArray(r)||r.length!==5||typeof r[0]!=='string'||!r.slice(1).every(Number.isFinite)||r[3]<0||r[4]<=0))throw Error('Invalid population asset');return d;}
function fit(){const angle=$('camera').value;controls.target.set(0,0,0);const framing=Math.max(1,1/camera.aspect);if(angle==='top')camera.position.set(0,extent*1.85*framing,.01);else camera.position.set(extent*.85*framing,extent*.95*framing,extent*1.3*framing);camera.near=.05;camera.far=extent*20;camera.updateProjectionMatrix();controls.update();}
function transform(v){return $('transform').value==='log'?Math.log1p(v):$('transform').value==='sqrt'?Math.sqrt(v):v;}
function value(r){return $('metric').value==='population'?r[3]:r[3]/r[4];}
function update(){if(!mesh)return;const p=palettes[$('palette').value];scene.background=new THREE.Color(p.bg);const stops=p.stops.map(c=>new THREE.Color(c));maxValue=rows.reduce((m,r)=>Math.max(m,value(r)),0);const den=transform(maxValue)||1;const factor=Number($('height').value)/100;const width=Number($('width').value)/100;const color=new THREE.Color();for(let i=0;i<rows.length;i++){const r=rows[i],t=Math.max(0,Math.min(1,transform(value(r))/den));const h=Math.max(.025,t*extent*.55*factor);const rad=Math.sqrt(2*r[4]/(3*Math.sqrt(3)))*unit*width;dummy.position.set((r[1]-origin[0])*unit,h/2,(r[2]-origin[1])*unit);dummy.scale.set(rad,h,rad);dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix);const k=t*(stops.length-1),lo=Math.min(stops.length-2,Math.floor(k));color.copy(stops[lo]).lerp(stops[lo+1],k-lo);mesh.setColorAt(i,color);}
mesh.instanceMatrix.needsUpdate=true;mesh.instanceColor.needsUpdate=true;mesh.computeBoundingSphere();$('heightValue').value=$('height').value+'%';$('widthValue').value=$('width').value+'%';$('gradient').style.background='linear-gradient(to right,'+p.stops.join(',')+')';$('legendMax').textContent=fmt.format(maxValue);$('legendNote').textContent=($('metric').value==='density'?'people / km²':'people / cell')+' · '+$('transform').selectedOptions[0].text+' · view-relative';}
function mount(d){meta=d;rows=d.rows;let minX=Infinity,maxX=-Infinity,minZ=Infinity,maxZ=-Infinity;for(const r of rows){minX=Math.min(minX,r[1]);maxX=Math.max(maxX,r[1]);minZ=Math.min(minZ,r[2]);maxZ=Math.max(maxZ,r[2]);}origin=[(minX+maxX)/2,(minZ+maxZ)/2];unit=100/Math.max(maxX-minX,maxZ-minZ,1);extent=100;if(mesh){scene.remove(mesh);mesh.dispose();}mesh=new THREE.InstancedMesh(geometry,material,rows.length);mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);scene.add(mesh);update();fit();$('selection').textContent='Select a column to inspect it.';$('sceneTitle').textContent=d.synthetic?'Imaginary Worlds':regionNames[d.region]+' · H3 '+d.resolution;$('status').textContent=fmt.format(rows.length)+' columns · '+(d.synthetic?'invented population · seed '+d.seed:'estimated residential population');$('provenance').textContent=d.synthetic?d.source+' Seed: '+d.seed+'.':'Source: '+d.source+' · '+d.input+' · '+d.prepared+' · CC BY 4.0. Regional selections use source-cell centres.';}
async function load(){const id=++request;const region=$('region').value,res=$('resolution').value;syncWorldControls();$('resolution').disabled=region==='demo';$('status').textContent='Loading landscape…';try{const d=region==='demo'?synthetic(demoSeed):await fetch('data/'+region+'-r'+res+'.json').then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.json();});if(id!==request)return;mount(validate(d));}catch(e){if(id!==request)return;mount(synthetic(demoSeed));$('status').textContent='Real asset unavailable · imaginary preview only · seed '+demoSeed;$('sceneTitle').textContent='Imaginary preview · '+regionNames[region]+' asset missing';console.warn('Population asset unavailable',e);}}
for(const id of ['height','width','metric','transform','palette'])$(id).addEventListener('input',update);
for(const id of ['region','resolution'])$(id).addEventListener('change',load);
$('newWorld').addEventListener('click',()=>{
  demoSeed=(demoSeed+1+Math.floor(Math.random()*4294967295))>>>0;
  load();
});
$('worldForm').addEventListener('submit',e=>{
  e.preventDefault();
  const field=$('worldSeed'),seed=Number(field.value);
  if(!field.value.trim()||!Number.isInteger(seed)||seed<0||seed>4294967295)return;
  demoSeed=seed>>>0;
  load();
});
$('camera').addEventListener('change',fit);$('reset').addEventListener('click',fit);$('spin').addEventListener('change',()=>controls.autoRotate=$('spin').checked);
renderer.domElement.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY]);renderer.domElement.addEventListener('pointerup',e=>{if(!mesh||!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return;const b=renderer.domElement.getBoundingClientRect();pointer.set((e.clientX-b.left)/b.width*2-1,-(e.clientY-b.top)/b.height*2+1);ray.setFromCamera(pointer,camera);const hit=ray.intersectObject(mesh)[0];if(!hit){$('selection').textContent='Select a column to inspect it.';return;}const r=rows[hit.instanceId];$('selection').textContent=(meta.synthetic?'Synthetic cell ':'H3 ')+r[0]+' · '+fmt.format(r[3])+' people · '+fmt.format(r[3]/r[4])+' people/km²';});
$('export').addEventListener('click',()=>{renderer.render(scene,camera);renderer.domElement.toBlob(blob=>{if(!blob)return;const u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download='mountains-'+(meta?.synthetic?'imaginary-'+meta.seed:meta?.region||'view')+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);});});
function resize(){const w=stage.clientWidth,h=stage.clientHeight;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();}
new ResizeObserver(resize).observe(stage);resize();renderer.setAnimationLoop(()=>{controls.update();renderer.render(scene,camera);});load();
