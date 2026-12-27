// How far it is: a click for each corner of a way, and it says how long that is and how long somebody runs it. And the whole area from above, as a picture to keep. Nothing of both is written into the module
import * as THREE from 'three';
import { dots } from './corners.js';
import { $, element } from './small.js';
import { show } from './handover.js';

const COLOR = '#ffd27a', ABOVE = 0.08;
const RUNS = 4; // meters in a second that a player runs, creaturespeed.2da: PC_Movement
const TILE = 96, MOST = 4096; // pixels for a tile, and of the longer side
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

/** An area straight from above, north at the top. tiles: [how many from west to east, from south to north] -> a canvas */
export function above({ world, frame, ring, frames, lines }, [wide, high]) {
  const { renderer, scene } = world, each = Math.min(TILE, Math.floor(MOST / Math.max(wide, high))), size = [wide * each, high * each];
  const eye = new THREE.OrthographicCamera(-wide * 5, wide * 5, high * 5, -high * 5, 1, 1000);
  eye.position.set(wide * 5, 500, -high * 5);
  eye.up.set(0, 0, -1);
  eye.lookAt(wide * 5, 0, -high * 5);
  const hidden = [frame, ring, frames, lines, ...(world.heaven?.domes.values() ?? [])].filter((one) => one.visible), { fog } = scene;
  for (const one of hidden) one.visible = false;
  scene.fog = null;
  const page = document.createElement('canvas');
  [page.width, page.height] = size;
  try {
    renderer.setPixelRatio(1);
    renderer.setSize(...size, false);
    renderer.render(scene, eye);
    page.getContext('2d').drawImage(world.canvas, 0, 0);
  } finally {
    for (const one of hidden) one.visible = true;
    scene.fog = fog;
    world.fit();
  }
  return page;
}

/** Shows it, with a button that saves it where the browser saves things */
export function plan(middle, tiles) {
  const title = $('title').textContent, page = above(middle, tiles), picture = element('img', undefined, { src: page.toDataURL('image/png'), alt: `${title} from above`, className: 'plan' });
  const save = () => element('a', undefined, { href: picture.src, download: `${title.replace(/[^\w -]+/g, '').trim() || 'area'}.png` }).click();
  show(`${title} from above`, [element('p', `North is at the top. ${tiles[0]} x ${tiles[1]} tiles, ${tiles[0] * 10} x ${tiles[1] * 10} m, in the light that you have chosen.`, { className: 'word' }), picture], [['Close', null], ['Save the picture', save, true]]);
}
