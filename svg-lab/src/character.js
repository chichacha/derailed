// A small, framework-free SVG rig controller. All coordinates are in SVG user units.
export class Character {
  constructor(svg, rig) {
    this.svg = svg;
    this.rig = rig;
    this.state = {};
    this.setPose(rig.defaults);
  }
  part(id) {
    const node = this.svg.querySelector('#' + CSS.escape(id));
    if (!node) throw new Error('Missing SVG part: ' + id);
    return node;
  }
  setVariant(slot, value, remember = true) {
    const variants = this.rig.variants[slot];
    if (!variants || !Object.hasOwn(variants, value)) throw new Error('Unknown variant: ' + slot + '/' + value);
    for (const [name, id] of Object.entries(variants)) {
      this.part(id).setAttribute('display', name === value ? 'inline' : 'none');
    }
    if (remember) this.state[slot] = value;
  }
  setAngle(joint, value, remember = true) {
    const spec = this.rig.joints[joint];
    if (!spec || !Number.isFinite(Number(value))) throw new Error('Invalid joint: ' + joint);
    const angle = Math.max(spec.min, Math.min(spec.max, Number(value)));
    this.part(spec.id).setAttribute('transform', 'rotate(' + [angle, ...spec.pivot].join(' ') + ')');
    if (remember) this.state[joint] = angle;
  }
  setPose(pose) {
    for (const [key, value] of Object.entries(pose)) {
      if (Object.hasOwn(this.rig.variants, key)) this.setVariant(key, value);
      if (Object.hasOwn(this.rig.joints, key)) this.setAngle(key, value);
    }
  }
  reset() { this.setPose(this.rig.defaults); }
  svgText() { return new XMLSerializer().serializeToString(this.svg); }
}
