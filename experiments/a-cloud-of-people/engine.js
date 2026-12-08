import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const $ = id => document.getElementById(id);
const stage = $('stage');
const fmt = new Intl.NumberFormat('en', {maximumFractionDigits: 1});
const h3 = globalThis.h3, proj4 = globalThis.proj4;
if (!h3?.cellToBoundary || !proj4) throw new Error('Missing geographic libraries');
const projection = '+proj=laea +lat_0=37 +lon_0=138 +datum=WGS84 +units=m +no_defs';
// PROJ (R/sf) defaults omitted offsets to zero. Older Proj4js does not
// do so for LAEA, producing NaN. Keep the source metadata unchanged,
// but make the mathematically equivalent browser definition explicit.
const project = proj4('EPSG:4326', projection + ' +x_0=0 +y_0=0');

function projectKm(lon, lat) {
  const [x,y] = project.forward([lon,lat]);
  if(!Number.isFinite(x)||!Number.isFinite(y))
    throw new Error('Non-finite LAEA coordinates for '+lon+', '+lat);
  return [x/1000,-y/1000];
}

// Projection centre must map to the origin; fail early and explicitly.
if(Math.hypot(...projectKm(138,37))>1e-6)
  throw new Error('LAEA projection origin mismatch');
const palettes = {
  Starlight: {bg:'#0a1421', stops:['#35566d','#77b5b9','#e3e8da','#f9d28f']},
  Porcelain: {bg:'#f0e9dc', stops:['#a6b9be','#537f9a','#20466c','#122c48']},
  'Tokyo Pop': {bg:'#16182a', stops:['#6560a8','#40b7b6','#f0ce74','#ff82aa']},
  Ember: {bg:'#21171c', stops:['#86545d','#cb755e','#edaa68','#fff0be']}
};
const regions = {
  japan: {name:'Japan'},
  tokyo: {name:'Greater Tokyo', center:[139.7016,35.6580], halfWidth:80,halfHeight:75},
  osaka: {name:'Osaka / Kyoto', center:[135.58,34.86],halfWidth:75,halfHeight:65}
};
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42,1,.1,2500);
const renderer = new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
renderer.outputColorSpace = THREE.SRGBColorSpace;
stage.prepend(renderer.domElement);
renderer.domElement.setAttribute('aria-label','Interactive population particle cloud');
const controls = new OrbitControls(camera,renderer.domElement);
controls.enableDamping = true;
controls.autoRotateSpeed = .40;
controls.minDistance = 5;
controls.maxDistance = 850;
controls.maxPolarAngle = Math.PI / 2 - .01;
let cloud = null, current = null, request = 0, maxDensity = 0;
const assets = new Map();
let boundaryPromise=null,outlineLayers=null;
const formations = {
  flat: {mode:0, note:'A flat dot-density map. The geographic distribution is the entire composition.'},
  density: {mode:1, note:'Cloud height follows the population density of each source H3 cell. Dense places rise; sparse places stay near the ground.'},
  atmosphere: {mode:2, note:'A smoothed population field shapes a continuous, low cloud over neighboring settlements.'},
  nebula: {mode:3, note:'A suspended cloud band follows the smoothed density field. The extra elevation is artistic.'},
  original: {mode:4, note:'The original experiment: independent vertical dispersion, like curtains of light.'}
};

// Seeded randomness keeps the cloud stable when styling or orbiting.
function seededRandom(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), s | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Systematic rounding apportions a fixed number of equal-weight particles.
// Each cell gets either floor or ceil of its ideal proportional allocation.
function allocate(rows,total,budget,offset) {
  let cumulative = 0, assigned = 0;
  return rows.map((r,i) => {
    cumulative += r[3];
    const end = i === rows.length-1 ? budget :
      Math.min(budget,Math.floor(cumulative / total * budget + offset));
    const n = end - assigned;
    assigned = end;
    return n;
  });
}
function validate(d,res) {
  if(d.schema !== 1 || d.synthetic !== false || d.region !== 'japan' ||
    Number(d.resolution) !== Number(res) || !Array.isArray(d.rows) ||
    !d.rows.length || d.columns?.join(',') !== 'h3,x_km,z_km,population,cell_area_km2' ||
    d.projection !== projection ||
    d.rows.some(r=>!Array.isArray(r)||r.length!==5||typeof r[0]!=='string'||
      !r.slice(1).every(Number.isFinite)||r[3]<0||r[4]<=0))
    throw new Error('Unexpected population asset schema');
  const total = d.rows.reduce((s,r)=>s+r[3],0);
  if(!Number.isFinite(total)||total<=0||Math.abs(total-d.total_population)>Math.max(.01,total*1e-8))
    throw new Error('Population total does not reconcile');
  return d;
}
async function getAsset(res) {
  if(!assets.has(res)) {
    const d = await fetch('../mountains-made-of-people/data/japan-r'+res+'.json')
      .then(r=>{if(!r.ok) throw new Error('HTTP '+r.status);return r.json();});
    assets.set(res,validate(d,res));
  }
  return assets.get(res);
}
function subset(d,region) {
  const spec=regions[region];
  if(!spec.center) return d.rows.filter(r=>r[3]>0);
  const [cx,cz]=projectKm(...spec.center);
  return d.rows.filter(r=>r[3]>0&&Math.abs(r[1]-cx)<=spec.halfWidth&&Math.abs(r[2]-cz)<=spec.halfHeight);
}

// Use real H3 vertices and the same LAEA projection as the sister exhibition.
// Triangulate each projected polygon around its centre; sample triangles
// in proportion to their areas, then use uniform barycentric coordinates.
function makeSampler(row) {
  // Verify the browser CRS agrees with the prepared R/sf coordinates.
  const [lat,lon]=h3.cellToLatLng(row[0]);
  const c=projectKm(lon,lat);
  if(Math.hypot(c[0]-row[1],c[1]-row[2])>.005)
    throw new Error('Projected centre mismatch for '+row[0]);
  const vertices=h3.cellToBoundary(row[0]).map(([lat,lon])=>{
    return projectKm(lon,lat);
  });
  let total=0;
  const triangles=vertices.map((a,i)=>{
    const b=vertices[(i+1)%vertices.length];
    total+=Math.abs((a[0]-c[0])*(b[1]-c[1])-(a[1]-c[1])*(b[0]-c[0]))/2;
    return {a,b,end:total};
  });
  if(!Number.isFinite(total)||total<=0) throw new Error('Invalid H3 polygon '+row[0]);
  return random=>{
    const t=random()*total;
    const {a,b}=triangles.find(v=>t<v.end)||triangles[triangles.length-1];
    const u=Math.sqrt(random()),v=random();
    return [(1-u)*c[0]+u*(1-v)*a[0]+u*v*b[0],
            (1-u)*c[1]+u*(1-v)*a[1]+u*v*b[1]];
  };
}
// Make a continuous, view-relative field from cell population mass.
// Deposit each cell's mass bilinearly on a regular grid, then convolve
// with a separable Gaussian. The bandwidth is 1.5% of the view's span,
// not a fixed physical distance. This is a visual field, not a new dataset.
function makeDensityField(rows,originX,originZ,scale) {
  const n=121,half=60,sigma=1.5,radius=Math.ceil(3*sigma);
  const mass=new Float64Array(n*n),temp=new Float64Array(n*n),field=new Float64Array(n*n);
  const grid=(x,z)=>[Math.max(0,Math.min(n-1.000001,x+half)),Math.max(0,Math.min(n-1.000001,z+half))];
  for(const r of rows){
    const [x,z]=grid((r[1]-originX)*scale,(r[2]-originZ)*scale);
    const i=Math.floor(x),j=Math.floor(z),u=x-i,v=z-j;
    mass[j*n+i]+=r[3]*(1-u)*(1-v);
    mass[j*n+i+1]+=r[3]*u*(1-v);
    mass[(j+1)*n+i]+=r[3]*(1-u)*v;
    mass[(j+1)*n+i+1]+=r[3]*u*v;
  }
  const weights=Array.from({length:2*radius+1},(_,i)=>Math.exp(-.5*((i-radius)/sigma)**2));
  const norm=weights.reduce((a,b)=>a+b,0);
  for(let j=0;j<n;j++)for(let i=0;i<n;i++){
    let value=0;
    for(let k=-radius;k<=radius;k++)if(i+k>=0&&i+k<n)value+=mass[j*n+i+k]*weights[k+radius];
    temp[j*n+i]=value/norm;
  }
  let peak=0;
  for(let j=0;j<n;j++)for(let i=0;i<n;i++){
    let value=0;
    for(let k=-radius;k<=radius;k++)if(j+k>=0&&j+k<n)value+=temp[(j+k)*n+i]*weights[k+radius];
    field[j*n+i]=value/norm;
    peak=Math.max(peak,field[j*n+i]);
  }
  return (x,z)=>{
    const [gx,gz]=grid(x,z);
    const i=Math.floor(gx),j=Math.floor(gz),u=gx-i,v=gz-j;
    const value=field[j*n+i]*(1-u)*(1-v)+field[j*n+i+1]*u*(1-v)+
      field[(j+1)*n+i]*(1-u)*v+field[(j+1)*n+i+1]*u*v;
    return Math.sqrt(Math.max(0,Math.min(1,value/(peak||1))));
  };
}
function build(rows,budget,seed) {
  const total=rows.reduce((s,r)=>s+r[3],0);
  if(!rows.length||total<=0) throw new Error('No population in this window');
  let minX=Infinity,maxX=-Infinity,minZ=Infinity,maxZ=-Infinity;
  maxDensity=0;
  for(const r of rows) {
    minX=Math.min(minX,r[1]);maxX=Math.max(maxX,r[1]);
    minZ=Math.min(minZ,r[2]);maxZ=Math.max(maxZ,r[2]);
    maxDensity=Math.max(maxDensity,r[3]/r[4]);
  }
  const originX=(minX+maxX)/2,originZ=(minZ+maxZ)/2;
  const scale=100/Math.max(maxX-minX,maxZ-minZ,1);
  const random=seededRandom(seed);
  const counts=allocate(rows,total,budget,random());
  const pos=new Float32Array(budget*3), density=new Float32Array(budget), smooth=new Float32Array(budget);
  const field=makeDensityField(rows,originX,originZ,scale);
  let j=0;
  for(let i=0;i<rows.length;i++) {
    if(!counts[i])continue;
    const r=rows[i],sample=makeSampler(r);
    const shade=Math.sqrt((r[3]/r[4])/maxDensity);
    for(let k=0;k<counts[i];k++) {
      const [x,z]=sample(random);
      pos[j*3]=(x-originX)*scale;
      // Keep the original seeded height variate for all formation modes.
      pos[j*3+1]=(random()+random()+random())/3*18;
      pos[j*3+2]=(z-originZ)*scale;
      density[j]=shade;
      smooth[j]=field(pos[j*3],pos[j*3+2]);
      j++;
    }
  }
  if(j!==budget||!pos.every(Number.isFinite))throw new Error('Particle allocation failed');
  if(!smooth.every(Number.isFinite))throw new Error('Density field failed');
  return {pos,density,smooth,total,budget,originX,originZ,scale};
}
// Geographic anchors share the exact projection, origin and scale of the cloud.
// Clip each segment (not whole polygons) to the selected regional rectangle.
function clipSegment(a,b,box){
  if(!box)return [a,b];
  const dx=b[0]-a[0],dz=b[1]-a[1];
  let t0=0,t1=1;
  for(const [p,q] of [[-dx,a[0]-box[0]],[dx,box[1]-a[0]],[-dz,a[1]-box[2]],[dz,box[3]-a[1]]]){
    if(p===0){if(q<0)return null;continue;}
    const t=q/p;
    if(p<0)t0=Math.max(t0,t);else t1=Math.min(t1,t);
    if(t0>t1)return null;
  }
  return [[a[0]+t0*dx,a[1]+t0*dz],[a[0]+t1*dx,a[1]+t1*dz]];
}
function boundaryData(){
  if(!boundaryPromise)boundaryPromise=fetch('./data/japan-lines.json')
    .then(r=>{if(!r.ok)throw Error('Boundary HTTP '+r.status);return r.json();})
    .then(d=>{
      if(d.schema!==1||d.prefecture_count!==47)throw Error('Unexpected boundary schema');
      const convert=lines=>{
        if(!Array.isArray(lines)||!lines.length)throw Error('Missing boundary lines');
        return lines.map(line=>line.map(([lon,lat])=>projectKm(lon,lat)));
      };
      return {coast:convert(d.coast),prefecture:convert(d.prefecture)};
    }).catch(e=>{boundaryPromise=null;throw e;});
  return boundaryPromise;
}
function clearOutlines(){
  if(!outlineLayers)return;
  for(const line of Object.values(outlineLayers)){
    scene.remove(line);line.geometry.dispose();line.material.dispose();
  }
  outlineLayers=null;
}
function makeOutline(lines,result,box){
  const positions=[];
  const {originX,originZ,scale}=result;
  for(const line of lines)for(let i=1;i<line.length;i++){
    const seg=clipSegment(line[i-1],line[i],box);
    if(!seg)continue;
    for(const [x,z] of seg)positions.push((x-originX)*scale,-.12,(z-originZ)*scale);
  }
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  const material=new THREE.LineBasicMaterial({transparent:true,depthWrite:false,depthTest:false});
  const layer=new THREE.LineSegments(geometry,material);
  // Draw the linework before the transparent cloud, never on top of the stars.
  layer.renderOrder=-10;
  return layer;
}
function updateOutlineStyle(){
  const opacity=Number($('outlineOpacity').value)/100;
  $('outlineOpacityValue').value=$('outlineOpacity').value+'%';
  $('outlineOpacity').disabled=!$('showJapanOutline').checked&&!$('showPrefOutline').checked;
  if(!outlineLayers)return;
  const color=$('palette').value==='Porcelain'?'#35556a':'#b4cbd0';
  outlineLayers.coast.visible=$('showJapanOutline').checked;
  outlineLayers.prefecture.visible=$('showPrefOutline').checked;
  outlineLayers.coast.material.color.set(color);
  outlineLayers.prefecture.material.color.set(color);
  outlineLayers.coast.material.opacity=opacity;
  outlineLayers.prefecture.material.opacity=opacity*.55;
}
async function mountOutlines(result,region,id){
  clearOutlines();
  $('outlineStatus').textContent='Loading geographic outlines…';
  try{
    const data=await boundaryData();
    if(id!==request)return;
    const spec=regions[region];
    let box=null;
    if(spec.center){
      const [x,z]=projectKm(...spec.center);
      box=[x-spec.halfWidth,x+spec.halfWidth,z-spec.halfHeight,z+spec.halfHeight];
    }
    outlineLayers={coast:makeOutline(data.coast,result,box),prefecture:makeOutline(data.prefecture,result,box)};
    for(const layer of Object.values(outlineLayers))scene.add(layer);
    updateOutlineStyle();
    $('outlineStatus').textContent='Simplified Natural Earth boundaries · visual reference only.';
  }catch(e){
    if(id!==request)return;
    clearOutlines();
    $('outlineStatus').textContent='Outlines unavailable. The population cloud is unaffected.';
    console.warn('Boundary layer unavailable',e);
  }
}
function makeMaterial() {
  return new THREE.ShaderMaterial({
    uniforms:{
      uLift:{value:.70},uFormation:{value:1},uSize:{value:1.0},uOpacity:{value:.65},
      // Optional effects: zero keeps the original static rendering.
      uBreathAmp:{value:0},uBreathPhase:{value:0},
      uGlow:{value:0},uTwinkle:{value:0},uTime:{value:0},
      uPixelRatio:{value:renderer.getPixelRatio()},uUseDensity:{value:1},
      uC0:{value:new THREE.Color()},uC1:{value:new THREE.Color()},
      uC2:{value:new THREE.Color()},uC3:{value:new THREE.Color()}
    },
    vertexShader:`
      attribute float aDensity;
      attribute float aSmooth;
      uniform float uLift,uSize,uPixelRatio,uFormation;
      uniform float uBreathAmp,uBreathPhase,uGlow,uTwinkle,uTime;
      varying float vDensity,vSpark;
      varying float vGlowScale;
      void main(){
        vec3 p=position;
        float r=position.y/18.0;
        // Same X/Z and count in every mode. Only the vertical encoding changes.
        if(uFormation<0.5) p.y=0.0;
        else if(uFormation<1.5) p.y=r*(0.4+17.0*pow(aDensity,1.25))*uLift;
        else if(uFormation<2.5) p.y=r*(0.5+13.0*aSmooth)*uLift;
        else if(uFormation<3.5) p.y=max(0.0,1.0+9.0*aSmooth+(r-0.5)*(1.0+8.0*aSmooth))*uLift;
        else p.y=position.y*uLift;
        // A spatially coherent phase: neighbouring settlements breathe together,
        // rather than making each particle oscillate independently.
        if(uFormation>0.5){
          float phase=position.x*0.045+position.z*0.035+aSmooth*0.8;
          p.y*=1.0+uBreathAmp*sin(uBreathPhase+phase);
        }
        // A stable per-particle phase and frequency for slow, gentle twinkling.
        float seed=fract(sin(dot(position,vec3(12.9898,78.233,37.719)))*43758.5453);
        vSpark=1.0-uTwinkle*0.5*(1.0-sin(uTime*(0.6+seed*1.1)+seed*6.2831853));
        gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.0);
        // Enlarge the sprite only for its soft halo, keeping the core unchanged.
        vGlowScale=1.0+2.0*uGlow;
        gl_PointSize=uSize*uPixelRatio*vGlowScale;
        vDensity=aDensity;
      }`,
    fragmentShader:`
      uniform float uOpacity,uUseDensity,uGlow;
      uniform vec3 uC0,uC1,uC2,uC3;
      varying float vDensity,vSpark;
      varying float vGlowScale;
      void main(){
        float d=length(gl_PointCoord-vec2(.5))*2.0;
        if(d>1.0)discard;
        float t=mix(.66,clamp(vDensity,0.0,1.0),uUseDensity)*3.0;
        vec3 c=t<1.0?mix(uC0,uC1,t):t<2.0?mix(uC1,uC2,t-1.0):mix(uC2,uC3,t-2.0);
        float core=1.0-smoothstep(.35,1.0,d*vGlowScale);
        // Shader-local halo, not a full-screen post-processing bloom pass.
        float halo=uGlow*0.18*exp(-3.5*d*d)*(1.0-smoothstep(.65,1.0,d));
        float alpha=uOpacity*max(core,halo)*vSpark;
        gl_FragColor=vec4(c,alpha);
        #include <colorspace_fragment>
      }`,
    transparent:true,depthWrite:false,depthTest:false,blending:THREE.NormalBlending
  });
}
function mount(result) {
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.BufferAttribute(result.pos,3));
  geometry.setAttribute('aDensity',new THREE.BufferAttribute(result.density,1));
  geometry.setAttribute('aSmooth',new THREE.BufferAttribute(result.smooth,1));
  if(cloud){scene.remove(cloud);cloud.geometry.dispose();cloud.material.dispose();}
  cloud=new THREE.Points(geometry,makeMaterial());
  cloud.frustumCulled=false;
  scene.add(cloud);
  updateStyle();
}
function updateStyle() {
  const p=palettes[$('palette').value];
  const formation=formations[$('formation').value];
  $('formationNote').textContent=formation.note;
  $('lift').disabled=formation.mode===0;
  scene.background=new THREE.Color(p.bg);
  $('gradient').style.background=$('colour').value==='uniform'?p.stops[2]:
    'linear-gradient(to right,'+p.stops.join(',')+')';
  document.querySelector('.legend').style.visibility=$('colour').value==='uniform'?'hidden':'visible';
  $('liftValue').value=$('lift').value+'%';
  $('sizeValue').value=$('size').value;
  $('opacityValue').value=$('opacity').value+'%';
  $('breathAmpValue').value=$('breathAmp').value+'%';
  $('breathSpeedValue').value=Number($('breathSpeed').value).toFixed(2)+' rad/s';
  $('glowValue').value=$('glow').value+'%';
  $('twinkleValue').value=$('twinkle').value+'%';
  const breathing=$('breathing').checked&&formation.mode!==0;
  $('breathing').disabled=formation.mode===0;
  $('breathAmp').disabled=!breathing;
  $('breathSpeed').disabled=!breathing;
  $('glow').disabled=!$('stardust').checked;
  $('twinkle').disabled=!$('twinkling').checked;
  updateOutlineStyle();
  if(!cloud)return;
  const u=cloud.material.uniforms;
  u.uLift.value=Number($('lift').value)/100;
  u.uFormation.value=formation.mode;
  u.uSize.value=Number($('size').value);
  u.uOpacity.value=Number($('opacity').value)/100;
  u.uUseDensity.value=$('colour').value==='density'?1:0;
  u.uBreathAmp.value=breathing?Number($('breathAmp').value)/100:0;
  u.uGlow.value=$('stardust').checked?Number($('glow').value)/100:0;
  u.uTwinkle.value=$('twinkling').checked?Number($('twinkle').value)/100:0;
  p.stops.forEach((c,i)=>u['uC'+i].value.set(c));
}
function fit() {
  const top=$('view').value==='top';
  const distance=145*Math.max(1,1/camera.aspect);
  controls.target.set(0,0,0);
  if(top)camera.position.set(0,distance,.01);
  else camera.position.set(distance*.08,distance*1.05,distance*.55);
  controls.update();
}
function clearCloud(){
  clearOutlines();
  $('outlineStatus').textContent='Outlines waiting for population view.';
  if(cloud){scene.remove(cloud);cloud.geometry.dispose();cloud.material.dispose();cloud=null;}
  current=null;
  $('export').disabled=true;
  for(const id of ['population','particles','weight'])$(id).textContent='—';
}
async function load() {
  const id=++request,res=$('resolution').value,region=$('region').value;
  const budget=Number($('budget').value),seed=Number($('seed').value);
  $('status').textContent='Preparing particles…';
  $('export').disabled=true;
  try {
    const d=await getAsset(res);
    if(id!==request)return;
    const rows=subset(d,region);
    // Yield once so the loading text can paint before synchronous geometry work.
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    if(id!==request)return;
    const result=build(rows,budget,seed);
    mount(result);
    // Optional geography must never block a working population view.
    void mountOutlines(result,region,id);
    const resetCamera=!current||current.region!==region;
    current={region,res,seed};
    if(resetCamera)fit();
    $('sceneTitle').textContent=regions[region].name+' · H3 '+res;
    $('status').textContent=fmt.format(rows.length)+' occupied cells · modeled population';
    $('population').textContent=fmt.format(result.total);
    $('particles').textContent=fmt.format(budget);
    $('weight').textContent=fmt.format(result.total/budget);
    $('provenance').textContent='Source: '+d.source+' · '+d.input+' · prepared '+d.prepared+
      '. Shared Japan H3 '+res+' asset; no separate population extraction.';
    $('export').disabled=false;
  }catch(e){
    if(id!==request)return;
    clearCloud();
    $('sceneTitle').textContent='Population unavailable';
    $('status').textContent='Could not load or render this population asset. Check the data file and browser console.';
    $('provenance').textContent='No synthetic population is substituted.';
    console.error(e);
  }
}
for(const id of ['lift','size','opacity','palette','colour','breathing','breathAmp','breathSpeed','stardust','glow','twinkling','twinkle'])$(id).addEventListener('input',updateStyle);
for(const id of ['showJapanOutline','showPrefOutline','outlineOpacity'])$(id).addEventListener('input',updateOutlineStyle);
for(const id of ['region','resolution','budget','seed'])$(id).addEventListener('change',load);
$('formation').addEventListener('change',()=>{
  // A cartographic view starts north-up. Returning to a cloud restores
  // the gallery camera, without zeroing the user's thickness setting.
  if($('formation').value==='flat'){$('view').value='top';fit();}
  else if($('view').value==='top'){$('view').value='orbit';fit();}
  updateStyle();
});
$('view').addEventListener('change',fit);
$('reset').addEventListener('click',fit);
$('spin').addEventListener('change',()=>controls.autoRotate=$('spin').checked);
$('export').addEventListener('click',()=>{
  if(!current)return;
  const name='cloud-of-people-'+current.region+'-r'+current.res+'-'+$('formation').value+'-seed'+current.seed+'.png';
  renderer.render(scene,camera);
  renderer.domElement.toBlob(blob=>{
    if(!blob)return;
    const url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url;a.download=name;a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
});
function resize(){
  const w=stage.clientWidth,h=stage.clientHeight;
  if(!w||!h)return;
  renderer.setSize(w,h,false);
  camera.aspect=w/h;camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(stage);
resize();updateStyle();fit();
// Integrate phase rather than multiplying absolute time by the speed slider:
 // changing speed won't cause a visible jump in the breathing cycle.
let previousFrame=null,breathPhase=0,twinkleTime=0;
renderer.setAnimationLoop(now=>{
  const dt=previousFrame===null?0:Math.max(0,Math.min(.1,(now-previousFrame)/1000));
  previousFrame=now;
  if(cloud){
    const u=cloud.material.uniforms;
    if(u.uBreathAmp.value>0)breathPhase=(breathPhase+dt*Number($('breathSpeed').value))%(2*Math.PI);
    if(u.uTwinkle.value>0)twinkleTime+=dt;
    u.uBreathPhase.value=breathPhase;
    u.uTime.value=twinkleTime;
  }
  controls.update();
  renderer.render(scene,camera);
});
load();
