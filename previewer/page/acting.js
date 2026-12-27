// A scene that is played again and again: somebody casts a spell, it flies, it hits, and something stays. Each thing says what it does, in seconds from the beginning of a round:
//   acts: [[when, which movement]], seen: [from, to], on: [number of another thing, a node of it], flies: [from there, to there], each a place [x, y, z] or a node like on. to: what a beam reaches for.
import * as THREE from 'three';
import { spot } from './world.js';

const STEP = 0.05;
const ONCE = /^(impact|cast\w+|kdbck\w*|damage\w*|cessation)$/; // these happen once

export class Acting {
  constructor(models, round) {
    Object.assign(this, { models, round, time: 0 });
    this.begin();
  }

  begin() {
    this.time = 0;
    for (const model of this.models) {
      const { seen, acts } = model.about;
      model.next = 0;
      model.hide(Boolean(seen));
      model.ended = false;
      for (const flame of model.flames) { flame.again(); if (flame.mesh) flame.drawn(); }
      if (acts) model.now?.action.stop();
    }
    this.act();
  }

  /** Where a thing or a node of it is now */
  place(where) {
    if (typeof where[1] === 'number') return spot(...where);
    const model = this.models[where[0]];
    const node = model.named.get(where[1]) ?? model.root;
    node.updateWorldMatrix(true, false);
    return new THREE.Vector3().setFromMatrixPosition(node.matrixWorld);
  }

  act() {
    for (const model of this.models) {
      const { seen, acts, on, flies, to, start } = model.about;
      while (acts && model.next < acts.length && acts[model.next][0] <= this.time) {
        model.play(acts[model.next][1], ONCE.test(acts[model.next][1]));
        model.next += 1;
      }
      if (!seen) continue;
      const [from, until] = seen;
      if (model.hidden && !model.ended && this.time >= from) {
        this.put(model, on, flies, to, 0);
        model.hide(false);
        if (start) model.play(start, ONCE.test(start));
      }
      if (model.hidden) continue;
      this.put(model, on, flies, to, Math.min(1, (this.time - from) / Math.max(0.01, until - from)));
      if (this.time >= until) model.ends(); // what it has given off already burns down by itself
    }
  }

  put(model, on, flies, to, part) {
    if (flies) model.root.position.lerpVectors(this.place(flies[0]), this.place(flies[1]), part);
    else if (on) model.root.position.copy(this.place(on));
    if (to) {
      const goal = this.place(to);
      model.root.lookAt(goal);
    }
    model.root.updateMatrixWorld(true);
  }

  update(passed) {
    this.time += passed;
    if (this.time >= this.round) this.begin();
    else this.act();
  }

  /** The whole stage as it is so many seconds after the beginning: sparks have a past, so it is played until then */
  at(seconds) {
    this.begin();
    for (let n = 0; n < Math.floor(seconds / STEP); n += 1) {
      this.update(STEP);
      for (const model of this.models) model.update(STEP);
    }
  }
}
