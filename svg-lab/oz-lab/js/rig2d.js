// Small SVG forward-kinematics engine. No browser framework required.
// SVG x points right, y down; positive rotation is clockwise.
// Every bone group uses its parent's local coordinate system.
export class Rig2D {
  constructor(svg, spec, expressions, palette) {
    this.svg = svg;
    this.spec = spec;
    this.expressions = expressions;
    this.bones = new Map(spec.bones.map(b => [b.name, b]));
    this.elements = new Map([...svg.querySelectorAll('[data-bone]')].map(el => [el.dataset.bone, el]));
    for (const b of spec.bones) {
      const el = this.elements.get(b.name);
      if (!el || (el.parentElement.closest('[data-bone]')?.dataset.bone ?? null) !== b.parent)
        throw new Error('Invalid SVG bone hierarchy: ' + b.name);
    }
    for (const el of svg.querySelectorAll('[data-fill]')) el.setAttribute('fill', palette[el.dataset.fill]);
    for (const el of svg.querySelectorAll('[data-stroke]')) el.setAttribute('stroke', palette[el.dataset.stroke]);
    this.angles = {};
    this.hipOffset = [0, 0];
    this.face = {left:'As drawn', right:'As drawn', mouth:'As drawn', up:0, side:0};
    this.applyPose({});
    this.renderFace();
  }
  setAngle(name, degrees) {
    const b = this.bones.get(name);
    if (!b || name === 'look' || !Number.isFinite(degrees)) return;
    this.angles[name] = Math.max(b.limits[0], Math.min(b.limits[1], degrees));
    this.renderBone(name);
  }
  renderBone(name) {
    const b = this.bones.get(name);
    let [x,y] = b.pivot;
    if (name === 'hips') { x += this.hipOffset[0]; y += this.hipOffset[1]; }
    this.elements.get(name).setAttribute('transform', `translate(${x} ${y}) rotate(${b.restAngle + (this.angles[name] || 0)})`);
  }
  setHips(x,y) {
    this.hipOffset = [x,y]; this.renderBone('hips');
  }
  applyPose(pose) {
    this.hipOffset = [...(pose.hipOffset ?? [0,0])];
    for (const name of this.bones.keys()) {
      if (name === 'look') continue;
      this.setAngle(name, pose.angles?.[name] ?? 0);
    }
  }
  setFace(part, value) {
    const options = part === 'mouth' ? this.expressions.mouths : this.expressions.eyes;
    if (!['left','right','mouth'].includes(part) || !options.includes(value)) return;
    this.face[part] = value; this.renderFace();
  }
  setLook(up,side) {
    this.face.up = Math.max(-40,Math.min(40,up));
    this.face.side = Math.max(-40,Math.min(40,side));
    this.renderFace();
  }
  applyExpression(name) {
    const preset = this.expressions.presets[name];
    if (!preset) return;
    ['left','right','mouth','up','side'].forEach((key,i) => {
      if (preset[i] !== null) this.face[key] = preset[i];
    });
    this.renderFace();
  }
  renderFace() {
    for (const el of this.svg.querySelectorAll('[data-eye]')) {
      const active = this.face[el.dataset.eye === 'L' ? 'left' : 'right'] === el.dataset.variant;
      if (active) el.removeAttribute('display'); else el.setAttribute('display','none');
    }
    for (const el of this.svg.querySelectorAll('[data-mouth]')) {
      if (this.face.mouth === el.dataset.mouth) el.removeAttribute('display'); else el.setAttribute('display','none');
    }
    for (const el of this.svg.querySelectorAll('[data-pupil]')) {
      const x = (el.dataset.pupil === 'R' ? 1.5 : -1.5) + this.face.side / 40 * 4;
      const y = -this.face.up / 40 * 5;
      el.setAttribute('transform', `translate(${x} ${y})`);
    }
  }
  snapshot() {
    return {angles:{...this.angles}, hipOffset:[...this.hipOffset], face:{...this.face}};
  }
  // Clone the actual drawing, not a screenshot. Hidden variants are retained.
  exportSVG() {
    const clone = this.svg.cloneNode(true);
    clone.querySelector('[data-overlay]')?.remove();
    clone.removeAttribute('class');
    clone.setAttribute('width','560');
    clone.setAttribute('height','520');
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + new XMLSerializer().serializeToString(clone);
  }
}
