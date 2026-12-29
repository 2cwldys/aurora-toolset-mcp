// Small pictures beside the rows of the palettes, so that one sees which of five barrels it is. The game has none, so each is taken here, of the very model that will stand in the area. Only what is on
// the screen gets one, one after the other, and a step in the module goes first
import * as THREE from 'three';
import { GLTFLoader } from 'three/loaders/GLTFLoader.js';
import { Model, material } from '../view/model.js';
import { oncemore } from '../view/oncemore.js';
import { placed } from '../view/world.js';
import { element } from './small.js';

const DOTS = 96; // each way, for screens that show three where others show one
const AWAY = -1000; // no lamp of the area that is shown reaches so far
const [SIDE, ABOVE, HIGH] = [30, 17, 38].map(THREE.MathUtils.degToRad); // from there one sees what it is, and how deep it is. The ground is seen from higher up
const LEVEL = THREE.MathUtils.degToRad(2); // a face is looked at from its own height
const wait = (ms) => new Promise((done) => setTimeout(done, ms));

export class Pictures {
  /** look(key) -> what stands there, as in a scene. busy(): whether a step is at work. dots: how large each is, both ways */
  constructor(list, look, busy, dots = DOTS) {
    Object.assign(this, { list, look, busy, dots, known: new Map(), wanted: new Set(), at: false });
    this.eye = new IntersectionObserver((those) => {
      for (const { target, isIntersecting } of those) if (isIntersecting) this.wanted.add(target); else this.wanted.delete(target);
      this.work();
    }, { root: list, rootMargin: '100px 0px' });
  }

  /** The rows are new ones. those: {row: the key of what it shows} */
  over(those) {
    this.eye.disconnect();
    this.wanted.clear();
    this.those = those;
    for (const [row, key] of those) if (this.known.has(key)) this.put(row); else this.eye.observe(row);
  }

  /** What was changed looks different now */
  forget(keys = [...this.known.keys()]) {
    for (const key of keys) this.known.delete(key);
  }

  put(row) {
    const seen = this.known.get(this.those.get(row));
    if (seen) row.querySelector('.sign, .small')?.replaceWith(seen);
  }

  async work() {
    if (this.at) return;
    this.at = true;
    while (this.wanted.size) {
      if (this.busy() || document.hidden) { await wait(150); continue; }
      const [row] = this.wanted;
      const key = this.those.get(row);
      if (!this.known.has(key)) this.known.set(key, await this.take(key).catch(() => null)); // without one its sign stays
      this.wanted.delete(row);
      if (row.isConnected) this.put(row);
    }
    this.at = false;
  }

  /** -> a picture of it, or null if there is nothing to be seen of it. close: {near: only so many meters from its top, turn: by so many degrees from the front}. Then it stays, to be turned, see again() */
  async take(key, close) {
    const those = await this.look(key);
    const [thing] = those;
    if (!thing) return null;
    const { dots } = this, made = element('canvas', undefined, { width: dots, height: dots, className: 'small' });
    const pen = made.getContext('2d');
    if (thing.card) {
      const flat = Object.assign(new Image(), { src: `pictures/${thing.card}` });
      await flat.decode();
      const by = Math.min(dots / flat.width, dots / flat.height);
      pen.drawImage(flat, (dots - flat.width * by) / 2, (dots - flat.height * by) / 2, flat.width * by, flat.height * by);
      return made;
    }
    this.loader ??= new GLTFLoader(); // one of its own: what was looked at in passing isn't kept in the memory, as the models of an area are
    if (/^put:(ground|set)\//.test(key)) return this.land(those.filter(({ model }) => model), pen, made);
    const { scene, animations } = await oncemore(() => this.loader.loadAsync(thing.model));
    scene.traverse((node) => { if (node.isMesh) node.material = material(node.material); });
    const model = new Model(scene, animations);
    if (thing.start) { model.play(thing.start); model.update(0); } // people stand as they do in the game
    placed(model.root, { ...thing, at: [AWAY, 0, 0] });
    pen.drawImage(this.taken(model.root, thing, key.startsWith('put:item/'), ABOVE, close), 0, 0);
    if (close) {
      this.gone();
      this.held = { model, scene, thing };
      model.root.removeFromParent();
      return made;
    }
    model.gone();
    const seen = pen.getImageData(0, 0, dots, dots).data.some((dot, n) => n % 4 === 3 && dot > 60); // some things of the game are there to be used and not to be seen
    this.free(scene);
    return seen ? made : null;
  }

  free(scene) {
    scene.traverse(({ geometry, material: its }) => { geometry?.dispose(); its?.map?.dispose(); its?.dispose?.(); });
  }

  /** What was looked at from close by, from another side */
  again(close) {
    if (!this.held) return null;
    const { model, thing } = this.held, made = element('canvas', undefined, { width: this.dots, height: this.dots, className: 'small' });
    made.getContext('2d').drawImage(this.taken(model.root, thing, false, ABOVE, close), 0, 0);
    model.root.removeFromParent();
    return made;
  }

  /** Nobody looks at it any more */
  gone() {
    if (!this.held) return;
    this.held.model.gone();
    this.free(this.held.scene);
    this.held = null;
  }

  /** A piece of the ground, a building of many tiles, or all that stands in a set */
  async land(those, pen, made) {
    const all = new THREE.Group();
    for (const one of those) {
      const { scene, animations } = await oncemore(() => this.loader.loadAsync(one.model));
      scene.traverse((node) => { if (node.isMesh) node.material = material(node.material); });
      const model = new Model(scene, animations);
      if (one.start) { model.play(one.start); model.update(0); }
      placed(model.root, { ...one, at: [one.at[0] + AWAY, one.at[1], one.at[2]] });
      all.add(model.root);
    }
    pen.drawImage(this.taken(all, {}, false, HIGH), 0, 0);
    all.removeFromParent();
    all.traverse(({ geometry, material: its }) => { geometry?.dispose(); its?.map?.dispose(); its?.dispose?.(); });
    return pen.getImageData(0, 0, this.dots, this.dots).data.some((dot, n) => n % 4 !== 3 && dot > 40) ? made : null; // solid rock is nothing but black
  }

  /** small: something one takes, and not somebody who wears it. above: from how high up it is seen */
  taken(root, { looks = 180, start }, small, above = ABOVE, close = null) {
    if (!this.camera) {
      this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      Object.assign(this.renderer, { outputColorSpace: THREE.LinearSRGBColorSpace, toneMapping: THREE.NoToneMapping });
      this.renderer.setSize(this.dots, this.dots, false);
      this.camera = new THREE.PerspectiveCamera(20, 1, 0.01, 1000);
      this.scene = new THREE.Scene();
      this.sun = new THREE.DirectionalLight(0xffffff, Math.PI * 0.75);
      this.scene.add(new THREE.AmbientLight(0xffffff, Math.PI * 0.75), this.sun, this.sun.target);
    }
    const { camera, scene, sun, renderer } = this;
    scene.add(root);
    root.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(root, true);
    if (close?.near) { // only the head of somebody
      const at = box.getCenter(new THREE.Vector3());
      box.min.y = Math.max(box.min.y, box.max.y - close.near);
      for (const side of ['x', 'z']) [box.min[side], box.max[side]] = [Math.max(box.min[side], at[side] - close.near / 2), Math.min(box.max[side], at[side] + close.near / 2)];
      above = LEVEL;
    }
    const { x: wide, y: high, z: deep } = box.getSize(new THREE.Vector3());
    const thin = high > 2.2 * Math.max(wide, deep);
    if (thin && start && !close) box.min.y += high * 0.42; // people are known by their head and what they wear
    const middle = box.getCenter(new THREE.Vector3());
    const front = THREE.MathUtils.degToRad(looks + (close?.turn ?? 0)) + (close ? 0 : SIDE); // counterclockwise from north, and north is -z
    const way = new THREE.Vector3(-Math.sin(front) * Math.cos(above), Math.sin(above), -Math.cos(front) * Math.cos(above));
    camera.position.copy(middle).add(way);
    camera.lookAt(middle);
    if (small && !start && Math.max(wide, high, deep) > 2.2 * [wide, high, deep].sort((a, b) => a - b)[1]) camera.rotateZ(Math.PI / 4); // a blade lies across the picture
    camera.updateMatrixWorld();
    const back = camera.quaternion.clone().invert();
    let far = 0.1; // until all corners are in the picture
    for (let n = 0; n < 8; n += 1) {
      const corner = new THREE.Vector3(n & 1 ? box.max.x : box.min.x, n & 2 ? box.max.y : box.min.y, n & 4 ? box.max.z : box.min.z).sub(middle).applyQuaternion(back);
      far = Math.max(far, Math.max(Math.abs(corner.x), Math.abs(corner.y)) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) + corner.z);
    }
    camera.position.copy(middle).addScaledVector(way, far * 1.02);
    sun.position.copy(middle).add(new THREE.Vector3().copy(way).applyAxisAngle(new THREE.Vector3(0, 1, 0), 0.7).setY(1.1));
    sun.target.position.copy(middle);
    renderer.render(scene, camera);
    return renderer.domElement;
  }
}
