// Many of the thing that hangs at the mouse, with one stroke: trees along a road, bones in a cave. Each looks somewhere else, and none stands in another one. They are seen at once, and are one step for Undo
import * as THREE from 'three';
import { clone } from 'three/utils/SkeletonUtils.js';

const [NEAR, FAR] = [0.8, 9]; // meters between two of them, however small or large they are
const LOOSE = 0.35; // how far one is beside the stroke, as a share of that: in a row they would look planted
export const MOST = 60; // in one stroke

const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const some = (most) => (Math.random() * 2 - 1) * most;

export class Scatter {
  constructor(world) {
    this.group = new THREE.Group();
    world.scene.add(this.group);
    this.stop();
  }

  /** Only what stands by itself, out of the palette */
  static can(held) {
    return held?.kind === 'placeable' && !held.key.startsWith('thing:') && !held.parts;
  }

  /** ghost: the thing as it hangs at the mouse. looks: where its front is in there. taken: spots at which something stands already. spot: where the button went down */
  begin(ghost, looks, taken, spot) {
    this.stop();
    const models = ghost.children.slice(1), box = new THREE.Box3(); // the first is the ring
    for (const model of models) box.expandByObject(model);
    const { x, z } = models.length ? box.getSize(new THREE.Vector3()) : { x: 1, z: 1 };
    Object.assign(this, { on: true, models, looks, taken, last: spot.clone(), gap: Math.min(FAR, Math.max(NEAR, Math.max(x, z) * 1.15)) });
  }

  /** The mouse is there. floor(at): how high the ground is, or undefined */
  drag(spot, floor) {
    const { gap, things } = this, from = this.last;
    const steps = Math.max(1, Math.ceil(flat(from, spot) / (gap / 2))); // a quick mouse leaves no hole
    for (let n = things.length ? 1 : 0; n <= steps && things.length < MOST; n += 1) {
      const at = from.clone().lerp(spot, n / steps).add(new THREE.Vector3(some(gap * LOOSE), 0, some(gap * LOOSE)));
      if (things.some((one) => flat(one.at, at) < gap) || this.taken.some((one) => flat(one, at) < gap / 2)) continue;
      const high = floor(at);
      if (high === undefined) continue;
      this.add(at.setY(high), Math.floor(Math.random() * 360));
    }
    this.last = spot.clone();
  }

  add(at, facing) {
    const one = new THREE.Group();
    one.add(...this.models.map((model) => clone(model)));
    one.position.copy(at);
    one.rotation.y = THREE.MathUtils.degToRad(facing - this.looks);
    this.group.add(one);
    this.things.push({ at, facing });
  }

  /** It is let go -> [{x, y, facing}] in meters. What is seen stays until stop(), for the module needs a moment */
  end() {
    this.on = false;
    return this.things.map(({ at, facing }) => ({ x: Math.round(at.x * 100) / 100, y: Math.round(-at.z * 100) / 100, facing }));
  }

  stop() {
    this.group.clear();
    Object.assign(this, { on: false, things: [], last: null });
  }
}
