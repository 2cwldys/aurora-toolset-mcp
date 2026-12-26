// What lies under each picture of a sheet: the number of the thing and how far away it is, as a coarse grid. The page for the phone has no 3D, and still knows with it what a finger points at, and where that
// is in all other pictures. The graphics card finds it out in one drawing, where a ray for each spot would take minutes.
import * as THREE from 'three';
import { namesOf } from './world.js';

const DOTS = 1600; // of a picture. What is flat needs no more: between two of them the page reckons
const LEVELS = 4095; // steps between near and far. 1/far is what is even across a flat face, so that is what they count
const short = (v, by = 1000) => Math.round(v * by) / by;
export const eyeOf = (camera) => [...camera.position.toArray().map((v) => short(v)), ...camera.quaternion.toArray().map((v) => short(v, 1e5))];

/** Packs bytes so that text can carry them */
async function packed(bytes) {
  const small = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new CompressionStream('deflate-raw'))).arrayBuffer());
  let text = '';
  for (let n = 0; n < small.length; n += 8192) text += String.fromCharCode(...small.subarray(n, n + 8192));
  return btoa(text);
}

export class Scan {
  /** near, far: between them lies all that counts. parts: a map that is filled with the pieces of what stands alone, so that one can say which hand it is, or nothing: then a whole thing has one number */
  constructor(world, [wide, high], [near, far], parts) {
    const across = Math.round(Math.sqrt(DOTS * wide / high));
    Object.assign(this, { world, parts, wide: across, high: Math.round(across * high / wide), near, far, eyes: [], pages: [], known: new Map() });
    this.target = new THREE.WebGLRenderTarget(this.wide, this.high, { magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter });
    this.dots = new Uint8Array(this.wide * this.high * 4);
  }

  /** Draws no color but a number, and 1 / distance. One looks through the back of a wall as in the picture */
  number(n, side) {
    const key = `${n} ${side}`;
    if (!this.known.has(key)) {
      const material = new THREE.MeshBasicMaterial({ side, fog: false, blending: THREE.NoBlending, toneMapped: false });
      material.color.setRGB((n % 256) / 255, Math.floor(n / 256) / 255, 0);
      const { near, far } = this;
      material.onBeforeCompile = (shader) => {
        Object.assign(shader.uniforms, { low: { value: 1 / far }, top: { value: 1 / near } });
        shader.fragmentShader = shader.fragmentShader.replace('void main() {', 'uniform float low; uniform float top;\nvoid main() {').replace('#include <dithering_fragment>',
          'float step_ = floor(clamp((gl_FragCoord.w - low) / (top - low), 0.0, 1.0) * 65535.0 + 0.5);\n gl_FragColor = vec4(floor(step_ / 256.0) / 255.0, mod(step_, 256.0) / 255.0, diffuse.r, diffuse.g);');
      };
      material.customProgramCacheKey = () => 'scan';
      this.known.set(key, material);
    }
    return this.known.get(key);
  }

  /** The number of the piece a mesh belongs to */
  piece(mesh) {
    const names = namesOf(mesh, this.world.scene).join(' ');
    if (!this.parts.has(names) && this.parts.size < 1000) this.parts.set(names, this.parts.size + 2);
    return this.parts.get(names) ?? 1;
  }

  /** Looks once from where the camera is */
  take() {
    const { world, target } = this;
    const { renderer, scene, camera, models, ground } = world;
    const back = [];
    const set = (node, name, value) => { back.push([node, name, node[name]]); node[name] = value; };
    const roots = new Map([...models.map(({ root }, n) => [root, n + 2]), ...(ground ? [[ground, 1]] : [])]);
    for (const node of scene.children) if (!roots.has(node) && node.visible && !node.isLight) set(node, 'visible', false);
    for (const [root, n] of roots) {
      root.traverse((node) => {
        if (node.isPoints || node.isSprite || node.isLine) set(node, 'visible', false);
        if (!node.isMesh) return;
        const own = Array.isArray(node.material) ? node.material[0] : node.material;
        if (own.blending === THREE.AdditiveBlending || own.opacity < 0.05) { set(node, 'visible', false); return; } // see World.under: one looks past it
        set(node, 'material', this.number(this.parts && n > 1 ? this.piece(node) : Math.min(n, 2047), own.side));
      });
    }
    set(scene, 'background', null);
    set(scene, 'overrideMaterial', null);
    set(renderer.shadowMap, 'autoUpdate', false);
    const [color, alpha] = [renderer.getClearColor(new THREE.Color()), renderer.getClearAlpha()];
    try {
      renderer.setClearColor(0, 0);
      renderer.setRenderTarget(target);
      renderer.render(scene, camera);
      renderer.readRenderTargetPixels(target, 0, 0, this.wide, this.high, this.dots);
    } finally {
      renderer.setRenderTarget(null);
      renderer.setClearColor(color, alpha);
      for (const [node, name, value] of back.reverse()) node[name] = value;
    }
    this.eyes.push(eyeOf(camera));
    this.pages.push(this.rows());
  }

  /** [the number of what lies at that spot of the picture just taken or 0 for nothing, how far away it is] */
  at(x, y) {
    const [a, b] = [Math.floor(x * this.wide), this.high - 1 - Math.floor(y * this.high)].map((v, n) => Math.min((n ? this.high : this.wide) - 1, Math.max(0, v)));
    const k = (b * this.wide + a) * 4;
    const what = this.dots[k + 2] + this.dots[k + 3] * 256;
    const [low, top] = [1 / this.far, 1 / this.near];
    return [what, what ? 1 / (low + (top - low) * (this.dots[k] * 256 + this.dots[k + 1]) / 65535) : Infinity];
  }

  /** The dots of one picture: three times as many bytes. First how much each differs from what a flat face would have there, then the numbers */
  rows() {
    const { wide, high, dots } = this;
    const out = new Uint8Array(wide * high * 3);
    const far = new Int32Array(wide * high);
    let before = 0;
    for (let y = 0; y < high; y += 1) {
      for (let x = 0; x < wide; x += 1) {
        const n = y * wide + x;
        const k = ((high - 1 - y) * wide + x) * 4; // the card counts from below
        const what = dots[k + 2] + dots[k + 3] * 256;
        const guess = Math.min(LEVELS, Math.max(0, x && y ? far[n - 1] + far[n - wide] - far[n - wide - 1] : x ? far[n - 1] : y ? far[n - wide] : 0));
        far[n] = what ? Math.round((dots[k] * 256 + dots[k + 1]) / 65535 * LEVELS) : guess;
        const off = far[n] - guess;
        const [low, top] = [(off < 0 ? -off * 2 - 1 : off * 2) & 255, (off < 0 ? -off * 2 - 1 : off * 2) >> 8];
        // the numbers rarely go past 255: what is left of them stands above the 5 bits that a difference needs
        out[n] = low;
        out[wide * high + n] = top | ((what >> 8) << 5);
        out[wide * high * 2 + n] = (what ^ before) & 255;
        before = what;
      }
    }
    return out;
  }

  /** -> what the page needs of it: the eye of each picture, and the grids */
  async done() {
    const { camera } = this.world;
    const all = new Uint8Array(this.pages.reduce((sum, page) => sum + page.length, 0));
    const one = this.wide * this.high;
    this.pages.forEach((page, n) => { for (let k = 0; k < 3; k += 1) all.set(page.subarray(k * one, (k + 1) * one), (k * this.pages.length + n) * one); });
    this.target.dispose();
    for (const material of this.known.values()) material.dispose();
    return { wide: this.wide, high: this.high, near: short(this.near), far: short(this.far), open: short(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), 1e5), aspect: short(camera.aspect, 1e5), eyes: this.eyes.flat(), data: await packed(all) };
  }
}
