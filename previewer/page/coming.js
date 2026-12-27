// Somebody who isn't there yet, such as those of an ambush: pale, without a shadow, and seen through the rocks and walls that hide them. So nobody takes them for people who stand there.
// And ghosts, who are there: one sees through them, as in the game.
import * as THREE from 'three';
import { again } from './model.js';

const COLD = 'vec3(0.72, 0.83, 1.0)';
const [SEEN, HIDDEN, GHOST] = [0.8, 0.42, 0.4]; // so much is there of what one sees, of what is behind something, and of a ghost: as AlphaGhost in progfx.2da
const BEHIND = { depthFunc: THREE.GreaterDepth, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc, stencilZPass: THREE.ReplaceStencilOp }; // each dot once, or an arm before the chest would be a brighter spot

/** Another material like this one: so much of it is there, and so much of its color is cold. What a movement fades stays pale, too, see Model.others */
function faint(own, seen, cold, more = {}) {
  const made = Object.assign(again(own), { transparent: true, depthWrite: false, alphaToCoverage: false, opacity: own.opacity * seen, alphaTest: own.alphaTest * seen, ...more });
  made.userData.seen = seen;
  const key = `${own.customProgramCacheKey()} cold ${cold}`;
  made.customProgramCacheKey = () => key;
  made.onBeforeCompile = (shader, renderer) => {
    own.onBeforeCompile(shader, renderer);
    shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', `outgoingLight = mix(outgoingLight, ${COLD}, ${cold.toFixed(2)});\n#include <opaque_fragment>`);
  };
  return made;
}

/** A mesh once more, which moves with it and which no click meets */
function twin(mesh, material, order) {
  const one = Object.assign(mesh.clone(false), { name: '', userData: {}, material, castShadow: false, renderOrder: order, raycast: () => {} });
  one.position.set(0, 0, 0);
  one.quaternion.identity();
  one.scale.set(1, 1, 1);
  mesh.add(one);
}

export function pale(root) {
  const bare = [];
  root.traverse((node) => { if (node.isMesh) bare.push(node); });
  for (const mesh of bare) {
    const own = mesh.material;
    mesh.material = faint(own, SEEN, 0.38);
    mesh.castShadow = false;
    if (['add', 'clear'].includes(own.userData?.kind)) continue;
    mesh.renderOrder = 3;
    twin(mesh, faint(own, HIDDEN, 1, BEHIND), 1);
    twin(mesh, faint(own, 1, 0, { colorWrite: false, depthWrite: true }), 2); // tells only what is in front, or one would see an arm through the chest
  }
}

/** A ghost: one sees what is behind them, but not their own arm through their chest */
export function ghostly(root) {
  const bare = [];
  root.traverse((node) => { if (node.isMesh) bare.push(node); });
  for (const mesh of bare) {
    const own = mesh.material;
    mesh.material = faint(own, GHOST, 0.2);
    mesh.castShadow = false;
    if (['add', 'clear'].includes(own.userData?.kind)) continue;
    mesh.renderOrder = 3;
    twin(mesh, faint(own, 1, 0, { colorWrite: false, depthWrite: true }), 2);
  }
}
