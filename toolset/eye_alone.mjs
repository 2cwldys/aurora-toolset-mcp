// How the camera follows somebody who plays (follows() in page/play.js), without a browser: node eye_alone.mjs PAGE THREE runs each case and says as JSON what stood before them. There is a floor, a player, and what a case puts
// between them and the camera. With the real three.js, for all that is asked here is where a line meets something
import { readFile } from 'node:fs/promises';

const [page, three] = process.argv.slice(2);
const THREE = await import(three);
const text = await readFile(new URL('play.js', page), 'utf8');
const names = [...text.matchAll(/^import (?:\* as (\w+)|\{([^}]*)\}) from .*$/gm)].flatMap(([, whole, some]) => whole ?? some.split(',').map((one) => one.trim()));
const spot = (x, y, z) => new THREE.Vector3(x, z, -y), gives = { THREE, spot };
globalThis.addEventListener = () => {};
const Play = new Function(...names, `${text.replace(/^import .*$/gm, '').replace(/^export /gm, '')}\nreturn Play;`)(...names.map((name) => gives[name] ?? (() => null)));

const EYES = 1.4, FAR = 7.5, DOWN = 27;
const box = (x, y, z, wide, long, high) => { const one = new THREE.Mesh(new THREE.BoxGeometry(wide, high, long), new THREE.MeshBasicMaterial()); one.position.copy(spot(x, y, z)); one.updateMatrixWorld(true); return one; };
/** The player stands at 0, 0 and looks north, the camera behind them. tiles, things: what stands there */
function stage({ tiles = [], things = [] }) {
  const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 500), ground = new THREE.Group(), tilt = THREE.MathUtils.degToRad(DOWN), scale = Math.cos(tilt);
  ground.add(box(0, 0, -0.1, 100, 100, 0.2), ...tiles);
  const root = (mesh) => { const one = new THREE.Group(); one.add(mesh); return one; }, models = things.map(({ mesh }) => ({ root: root(mesh) }));
  ground.updateMatrixWorld(true); for (const { root: its } of models) its.updateMatrixWorld(true);
  const world = { camera, ground, ray: new THREE.Raycaster(), controls: { target: spot(0, 0, EYES), minDistance: 1.2 }, models };
  camera.position.copy(spot(0, -FAR * scale, EYES + FAR * Math.sin(tilt)));
  const play = Object.assign(Object.create(Play.prototype), { middle: { world, things: things.map(({ key }, at) => ({ key: `thing:hall/${key}`, at })) }, at: [0, 0, 0], turn: Math.PI / 2, high: 0, far: FAR, near: 0, area: 'hall', came: new Map(), acts: false, box: {} });
  const look = new THREE.Raycaster(), all = [ground, ...models.map(({ root: its }) => its)];
  /** Whether what is drawn between the camera and a spot hides it: nothing nearer than camera.near is drawn */
  const hidden = (x, y, z) => {
    camera.lookAt(world.controls.target); camera.updateMatrixWorld(true);
    const to = spot(x, y, z).sub(camera.position), ahead = camera.getWorldDirection(new THREE.Vector3());
    look.set(camera.position, to.clone().normalize()); look.far = to.length() - 0.3;
    return look.intersectObjects(all, true).some(({ point, object }) => object.visible && object.parent.visible && point.clone().sub(camera.position).dot(ahead) > camera.near);
  };
  return { play, world, camera, models, hidden };
}
/** So many seconds, with so many pictures in each. each: what the player does meanwhile */
function goes(its, seconds, rate, each) { // -> hides: for so many ms something hid them. jumps: the farthest that the camera came closer or went away from one picture to the next. far: where it is in the end, and how much it swayed in the last second
  const { play, camera, hidden } = its, out = { hides: 0, jumps: 0, far: [] };
  let was = camera.position.distanceTo(its.world.controls.target);
  for (let n = 0; n < seconds * rate; n += 1) {
    const from = [...play.at];
    each?.(n / rate, 1 / rate);
    play.follows(from, 1 / rate);
    const far = camera.position.distanceTo(its.world.controls.target), [x, y] = play.at;
    if ([[0, 0, 1.5], [0, 0, 1], [0, 0, 0.5]].filter(([a, b, z]) => hidden(x + a, y + b, z)).length > 1) out.hides += 1;
    out.jumps = Math.max(out.jumps, Math.abs(far - was)); was = far; out.far.push(far);
  }
  const last = out.far.slice(-rate);
  return { hides: Math.round(out.hides / rate * 1000), jumps: Math.round(out.jumps * 100) / 100, far: Math.round(last.at(-1) * 10) / 10, sways: Math.round((Math.max(...last) - Math.min(...last)) * 10) / 10 };
}
const beside = (x, y, z, wide, long, high) => [-x, x].map((east) => box(east, y, z, wide, long, high)); // the camera turns to the side that is nearer to it
const fights = (rate, where) => { const its = stage(where); goes(its, 1, rate); its.play.acts = true; return goes(its, 5, rate); };
const cases = {
  beam: (rate) => fights(rate, { tiles: beside(2.6, -1.5, 2.9, 0.4, 3, 0.4) }), // under the ceiling
  low: (rate) => fights(rate, { tiles: beside(1.7, -1, 2.3, 0.4, 2, 0.4) }), // and close to them
  pillar: (rate) => fights(rate, { tiles: beside(3, -1.75, 2, 0.5, 0.5, 4) }),
  lamp: (rate) => fights(rate, { things: beside(2.6, -1.5, 2.9, 1, 1, 0.9).map((mesh, n) => ({ key: `placeable/${n}`, mesh })) }), // a thing that somebody has hung there
  people: (rate) => fights(rate, { things: beside(1.5, -0.9, 1, 0.6, 0.6, 3).map((mesh, n) => ({ key: `creature/${n}`, mesh })) }),
  counter: (rate) => { const its = stage({ things: [{ key: 'placeable/0', mesh: box(0, -0.8, 0.5, 3, 0.6, 1) }] }); return goes(its, 2, rate); }, // so low that one looks over it
  passes: (rate) => { const its = stage({ tiles: [-4, -2, 0, 2, 4, 6, 8, 10].map((y) => box(0, y, 2.9, 6, 0.25, 0.3)) }); return goes(its, 4, rate, (now, step) => { its.play.at = [0, its.play.at[1] + 2 * step, 0]; }); }, // beams across, one behind the other
};
const drags = (held) => { // they walk to the east and turn the picture with the mouse meanwhile: how far the camera turned by itself, in degrees
  const its = stage({}), angle = () => { const { x, z } = its.camera.position.clone().sub(its.world.controls.target); return THREE.MathUtils.radToDeg(Math.atan2(x, z)); }, was = angle();
  Object.assign(its.play, { drags: held, turn: 0 });
  goes(its, 1, 60, (now, step) => { its.play.at = [its.play.at[0] + 2 * step, 0, 0]; });
  return Math.round(Math.abs(angle() - was));
};
const built = () => { // while they stand there an agent builds something: the new scene comes with the lens for a whole area, and the controls push the camera out to its least distance
  const its = stage({}), { camera, world: { controls } } = its, away = () => camera.position.distanceTo(controls.target);
  goes(its, 1, 60);
  const was = away();
  Object.assign(controls, { minDistance: 20 }); camera.fov = 32;
  camera.position.sub(controls.target).setLength(20).add(controls.target);
  its.play.follows([...its.play.at], 1 / 60);
  return { jumps: Math.round(Math.abs(away() - was) * 100) / 100, lens: [controls.minDistance, camera.fov] };
};
const out = {};
for (const [name, run] of Object.entries(cases)) out[name] = Object.fromEntries([60, 8].map((rate) => [rate, run(rate)])); // so many pictures in a second, also on a slow computer
out.built = built();
out.turns = { held: drags(true), free: drags(false) };
process.stdout.write(JSON.stringify(out));
