// How far it is: a click for each corner of a way, and it says how long that is and how long somebody runs it. And the whole area from above, as a picture to keep. Nothing of both is written into the module
import * as THREE from 'three';
import { above } from '../view/above.js';
import { dots } from './corners.js';
import { $, element } from './small.js';
import { show } from './handover.js';

const COLOR = '#ffd27a', ABOVE = 0.08;
const RUNS = 4; // meters in a second that a player runs, creaturespeed.2da: PC_Movement
export const HINT = 'Click where the way begins, and each corner of it. Backspace takes the last one back, Esc ends it.';

export class Ruler {
  constructor(world) {
    this.line = new THREE.Group();
    world.scene.add(this.line);
    this.take(false);
  }

  take(on) {
    Object.assign(this, { on, points: [] });
    this.draw();
  }

  add(spot) {
    this.points.push(spot.clone());
    this.draw(spot);
  }

  back() {
    this.points.pop();
    this.draw();
  }

  draw(spot) {
    for (const one of this.line.children) { one.geometry.dispose(); one.material.dispose(); }
    this.line.clear();
    const all = [...this.points, ...(spot && this.points.length ? [spot] : [])].map((at) => at.clone().setY(at.y + ABOVE));
    if (all.length > 1) this.line.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(all), new THREE.LineBasicMaterial({ color: COLOR, depthTest: false, transparent: true })));
    if (this.points.length) this.line.add(dots(this.points.map(({ x, y, z }) => [x, -z, y]), COLOR, 8));
  }

  /** What stands at the mouse: from the last corner to here, and all of it */
  words(spot) {
    const all = [...this.points, spot], long = all.slice(1).map((at, n) => at.distanceTo(all[n])), whole = long.reduce((sum, one) => sum + one, 0);
    if (!long.length) return `Begins here: ${spot.x.toFixed(1)}, ${(-spot.z).toFixed(1)}`;
    return `${long.length > 1 ? `${long.at(-1).toFixed(1)} m, all of it ` : ''}${whole.toFixed(1)} m. Running: ${(whole / RUNS).toFixed(1)} s`;
  }
}

/** Shows it, with a button that saves it where the browser saves things */
export function plan(middle, tiles) {
  const title = $('title').textContent, { world, frame, ring, frames, lines } = middle, page = above(world, tiles, { aside: [frame, ring, frames, lines] }), picture = element('img', undefined, { src: page.toDataURL('image/png'), alt: `${title} from above`, className: 'plan' });
  const save = () => element('a', undefined, { href: picture.src, download: `${title.replace(/[^\w -]+/g, '').trim() || 'area'}.png` }).click();
  show(`${title} from above`, [element('p', `North is at the top. ${tiles[0]} x ${tiles[1]} tiles, ${tiles[0] * 10} x ${tiles[1] * 10} m, in the light that you have chosen.`, { className: 'word' }), picture], [['Close', null], ['Save the picture', save, true]]);
}
