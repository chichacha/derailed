/** Anatomy of a Donut — a viewer for the actual Blender GLB.
 *  No model topology is generated here. Only presentation and transforms.
 */
const viewport = document.querySelector('#donut-viewport');
const specimen = document.querySelector('#donut-specimen');
const status = document.querySelector('#donut-status');
const labelLayer = document.querySelector('#donut-labels');
const slider = document.querySelector('#donut-explode');
const value = document.querySelector('#donut-explode-value');
const toggle = document.querySelector('#donut-annotations');
const layerInfo = [
  { key: 'sprinkles', prefix: '03', label: 'Sprinkles', visible: true },
  { key: 'icing', prefix: '02', label: 'Chocolate icing', visible: true },
  { key: 'dough', prefix: '01', label: 'Baked dough', visible: true },
  { key: 'torus', prefix: '04', label: 'Reference torus', visible: true }
];

/** GLTFLoader sanitizes names (e.g. removes pipes); the stable numeric prefixes survive. */
export function findAnatomyParts(gltf, info = layerInfo) {
  const root = gltf.scene;
  const parts = {};
  for (const item of info) {
    const node = root.children.find(n => n.name.startsWith(item.prefix));
    let hasMesh = false;
    node?.traverse(o => { if (o.isMesh && o.geometry?.attributes.position?.count) hasMesh = true; });
    if (!node || !hasMesh) throw new Error('Missing mesh: ' + item.label);
    parts[item.key] = node;
  }
  return parts;
}

async function start() {
  if (!viewport || !specimen) return;
  let renderer, environment, room, pmrem;
  try {
    const [THREE, { GLTFLoader }, { OrbitControls }, { RoomEnvironment }] = await Promise.all([
      import('three'), import('three/addons/loaders/GLTFLoader.js'),
      import('three/addons/controls/OrbitControls.js'), import('three/addons/environments/RoomEnvironment.js')
    ]);
    renderer = new THREE.WebGLRenderer({ antialias:true, alpha:true, powerPreference:'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.0;
    renderer.setClearColor(0x000000, 0);
    renderer.domElement.setAttribute('aria-label', 'Rotate the chocolate donut. Use arrow keys to rotate, plus or minus to zoom.');
    renderer.domElement.tabIndex = 0;
    viewport.prepend(renderer.domElement);
    const scene = new THREE.Scene();
    // Soft reflections and warm studio light approximate the original Blender scene.
    pmrem = new THREE.PMREMGenerator(renderer);
    room = new RoomEnvironment();
    environment = pmrem.fromScene(room, .04);
    scene.environment = environment.texture;
    scene.environmentIntensity = .6;
    room.dispose(); pmrem.dispose(); room = pmrem = null;
    scene.add(new THREE.HemisphereLight(0xfff4e2, 0x6b9b91, .9));
    const key = new THREE.DirectionalLight(0xfff3da, 1.9);
    key.position.set(-4, 8, 6); scene.add(key);
    const fill = new THREE.DirectionalLight(0xc5e4ff, 1.0);
    fill.position.set(5, 3, -5); scene.add(fill);

    const camera = new THREE.OrthographicCamera(-3, 3, 3, -3, .1, 100);
    const initialDirection = new THREE.Vector3(5, 3.0, 8).normalize();
    camera.position.copy(initialDirection).multiplyScalar(16);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enablePan = false;
    controls.enableDamping = true;
    controls.dampingFactor = .12;
    controls.minZoom = .7; controls.maxZoom = 2.8;
    controls.minPolarAngle = .13; controls.maxPolarAngle = Math.PI - .13;

    const loader = new GLTFLoader();
    const model = await loader.loadAsync(new URL('./assets/donut-exploded.glb', import.meta.url).href, progress => {
      if (progress.lengthComputable) status.textContent = 'Loading the Blender specimen… ' + Math.round(progress.loaded/progress.total*100) + '%';
    });
    // The file contains other scene definitions; use only the active anatomy scene.
    const parts = findAnatomyParts(model);
    const specimenGroup = new THREE.Group();
    scene.add(specimenGroup);
    model.scene.updateMatrixWorld(true);
    const exportedY = {};
    for (const {key} of layerInfo) {
      // Preserve world transforms and local meshes; attach only the named anatomy parts.
      specimenGroup.attach(parts[key]);
      exportedY[key] = parts[key].position.y;
      parts[key].visible = layerInfo.find(item => item.key === key).visible;
    }
    // Convert the exported exploded translations into relative distances.
    const doughY = exportedY.dough;
    const offsets = Object.fromEntries(layerInfo.map(({key}) => [key, exportedY[key] - doughY]));
    // The procedural Blender dough shader has no portable baked texture or base color.
    // Approximate its toasted appearance without changing the uploaded model.
    parts.dough.traverse(mesh => {
      if (!mesh.isMesh) return;
      const tint = m => { const copy = m.clone(); copy.color.set(0xd7a064); return copy; };
      mesh.material = Array.isArray(mesh.material) ? mesh.material.map(tint) : tint(mesh.material);
    });

    const annotationNodes = {};
    for (const info of layerInfo) {
      const name = document.createElement('span');
      name.className = 'specimen-annotation'; name.textContent = info.label;
      const line = document.createElement('span'); line.className = 'specimen-leader';
      const anchor = document.createElement('span'); anchor.className = 'specimen-anchor';
      labelLayer.append(line, anchor, name);
      annotationNodes[info.key] = { name, line, anchor };
    }
    const checks = [...specimen.querySelectorAll('[data-visible]')];
    function syncUI() {
      for (const check of checks) {
        const visible = parts[check.dataset.visible].visible;
        check.checked = visible;
        check.closest('.specimen-layer').classList.toggle('inactive', !visible);
      }
    }
    let dirty = true;
    controls.addEventListener('change', () => { dirty = true; });
    const bounds = new THREE.Box3();
    function visibleBounds() {
      bounds.makeEmpty();
      specimenGroup.updateMatrixWorld(true);
      for (const item of layerInfo) if (parts[item.key].visible) bounds.union(new THREE.Box3().setFromObject(parts[item.key]));
      return bounds;
    }
    function frame(reset = false) {
      dirty = true;
      const box = visibleBounds();
      if (box.isEmpty()) return;
      const center = box.getCenter(new THREE.Vector3());
      const size = box.getSize(new THREE.Vector3());
      const direction = reset ? initialDirection.clone() : camera.position.clone().sub(controls.target).normalize();
      controls.target.copy(center);
      camera.position.copy(center).addScaledVector(direction, 16);
      if (reset) camera.zoom = 1;
      // Fit both an assembled and fully exploded view, including narrow screens.
      const aspect = Math.max(.1, viewport.clientWidth / Math.max(1,viewport.clientHeight));
      const horizontalRadius = Math.max(size.x,size.z) / 2;
      const verticalSpan = size.y + horizontalRadius * 1.1;
      const height = Math.max(verticalSpan + .8,(horizontalRadius*2 + 1.45)/aspect,3.2);
      camera.left = -height * aspect / 2; camera.right = height * aspect / 2;
      camera.top = height / 2; camera.bottom = -height / 2;
      camera.updateProjectionMatrix();
      controls.update();
    }
    function setExplosion(amount, resetCamera = false) {
      slider.value = String(amount);
      value.textContent = amount + '%';
      const t = amount/100;
      for (const item of layerInfo) {
        // At zero, the three edible meshes share the original construction origin.
        // The reference is always held below the dough rather than intersecting it.
        parts[item.key].position.y = item.key === 'torus'
          ? -Math.max(1.25, Math.abs(offsets.torus) * t)
          : offsets[item.key] * t;
      }
      frame(resetCamera);
    }
    function setVisible(key, show) {
      parts[key].visible = show;
      // Keep at least one model visible.
      if (!layerInfo.some(item => parts[item.key].visible)) parts[key].visible = true;
      syncUI(); frame();
    }
    for (const check of checks) check.addEventListener('change', () => setVisible(check.dataset.visible, check.checked));
    for (const button of specimen.querySelectorAll('[data-isolate]')) button.addEventListener('click', () => {
      for (const item of layerInfo) parts[item.key].visible = item.key === button.dataset.isolate;
      syncUI(); frame(true);
    });
    document.querySelector('#donut-all').addEventListener('click', () => {
      for (const item of layerInfo) parts[item.key].visible = item.key !== 'torus';
      syncUI(); frame(true);
    });
    slider.addEventListener('input', () => setExplosion(Number(slider.value)));
    for (const button of specimen.querySelectorAll('[data-explode]')) button.addEventListener('click', () => setExplosion(Number(button.dataset.explode)));
    document.querySelector('#donut-reset').addEventListener('click', () => frame(true));
    toggle.addEventListener('change', () => { labelLayer.hidden = !toggle.checked; dirty = true; });

    renderer.domElement.addEventListener('keydown', e => {
      const spherical = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
      const step = Math.PI/18;
      const moves = {ArrowLeft:[-step,0], ArrowRight:[step,0], ArrowUp:[0,-step], ArrowDown:[0,step]};
      if (moves[e.key]) {
        e.preventDefault();
        spherical.theta += moves[e.key][0]; spherical.phi += moves[e.key][1];
        spherical.phi = THREE.MathUtils.clamp(spherical.phi, controls.minPolarAngle, controls.maxPolarAngle);
        camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(spherical));
        controls.update();
      } else if (['+','=','-'].includes(e.key)) {
        e.preventDefault();
        camera.zoom = THREE.MathUtils.clamp(camera.zoom * (e.key==='-' ? .9 : 1.1),controls.minZoom,controls.maxZoom);
        camera.updateProjectionMatrix();
        dirty = true;
      }
    });
    function resize() {
      renderer.setSize(Math.max(1,viewport.clientWidth),Math.max(1,viewport.clientHeight),false);
      frame();
    }
    const observer = new ResizeObserver(resize);
    observer.observe(viewport);

    // Dynamic, screen-space labels with non-overlapping leader lines.
    const point = new THREE.Vector3(), right = new THREE.Vector3();
    const box = new THREE.Box3();
    function updateAnnotations() {
      const w = viewport.clientWidth,h = viewport.clientHeight;
      const visibleCount = layerInfo.filter(i => parts[i.key].visible).length;
      const show = toggle.checked && (Number(slider.value)>=28 || visibleCount===1);
      const list = [];
      right.setFromMatrixColumn(camera.matrixWorld,0);
      for (const item of layerInfo) {
        const els = annotationNodes[item.key];
        let display = show && parts[item.key].visible;
        if (display) {
          box.setFromObject(parts[item.key]);
          box.getCenter(point);
          const halfWidth = (box.max.x-box.min.x)/2;
          point.addScaledVector(right,halfWidth * .8);
          point.project(camera);
          display = Math.abs(point.x)<1 && Math.abs(point.y)<1 && Math.abs(point.z)<1;
        }
        for (const el of Object.values(els)) el.hidden = !display;
        if (!display) continue;
        const x = (point.x*.5+.5)*w, y = (-point.y*.5+.5)*h;
        list.push({els,x,y,ty:y});
      }
      list.sort((a,b)=>a.y-b.y);
      // A small vertical collision pass keeps labels readable during orbiting.
      const min = 12, max = h-17, gap = 29;
      for (let i=0;i<list.length;i++) list[i].ty = Math.max(min,list[i].ty,i ? list[i-1].ty+gap : min);
      for (let i=list.length-1;i>=0;i--) list[i].ty = Math.min(max,list[i].ty,i<list.length-1 ? list[i+1].ty-gap : max);
      for (const {els,x,y,ty} of list) {
        const labelWidth = els.name.offsetWidth, labelHeight = els.name.offsetHeight;
        const tx = Math.max(5, Math.min(w-labelWidth-8,x+21));
        els.name.style.transform = 'translate('+tx+'px,'+(ty-labelHeight/2)+'px)';
        els.anchor.style.transform = 'translate('+(x-2.5)+'px,'+(y-2.5)+'px)';
        const dx=tx-x,dy=ty-y;
        els.line.style.width = Math.hypot(dx,dy)+'px';
        els.line.style.transform = 'translate('+x+'px,'+y+'px) rotate('+Math.atan2(dy,dx)+'rad)';
      }
    }
    syncUI();
    setExplosion(Number(slider.value),true);
    resize();
    status.hidden = true;
    for (const control of specimen.querySelectorAll('button,input')) control.disabled = false;
    const visibility = new IntersectionObserver(entries => {
      inView = entries[0].isIntersecting;
      if (inView) dirty = true;
    }, {rootMargin:'120px'});
    let inView = true;
    visibility.observe(viewport);
    renderer.setAnimationLoop(() => {
      if (!inView || document.hidden) return;
      controls.update();
      if (!dirty) return;
      renderer.render(scene,camera); updateAnnotations(); dirty = false;
    });
  } catch (error) {
    console.error('Anatomy viewer:',error);
    if (room) room.dispose(); if (pmrem) pmrem.dispose(); if (environment) environment.dispose();
    if (renderer) { renderer.dispose(); renderer.domElement.remove(); }
    status.hidden = false;
    status.textContent = 'The 3D specimen could not be loaded. Try refreshing in a WebGL-enabled browser, or download the GLB below to inspect it in Blender.';
  }
}
// Wait until visitors approach the anatomy chapter before loading the 8.8 MB GLB.
if (viewport && 'IntersectionObserver' in window) {
  const lazy = new IntersectionObserver(entries => {
    if (entries.some(e => e.isIntersecting)) { lazy.disconnect(); start(); }
  },{rootMargin:'400px'});
  lazy.observe(specimen);
} else if (viewport) start();
