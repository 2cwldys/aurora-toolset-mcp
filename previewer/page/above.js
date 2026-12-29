// An area straight from above, north at the top: a map to keep. For the window of our own toolset, and for an agent that is asked for one (Album.map). No library.
import * as THREE from 'three';

const TILE = 96, MOST = 4096; // pixels for a tile, and of the longer side

/** tiles: [how many from west to east, from south to north]. aside: what the window draws besides and doesn't belong on a map. fine: draws it so many times as large first. behind: the color where nothing is -> a canvas */
export function above(world, [wide, high], { aside = [], fine = 1, behind } = {}) {
  const { renderer, scene } = world, each = Math.min(TILE, Math.floor(MOST / Math.max(wide, high))), size = [wide * each, high * each];
  const eye = new THREE.OrthographicCamera(-wide * 5, wide * 5, high * 5, -high * 5, 1, 1000);
  eye.position.set(wide * 5, 500, -high * 5);
  eye.up.set(0, 0, -1);
  eye.lookAt(wide * 5, 0, -high * 5);
  const hidden = [...aside, ...(world.heaven?.domes.values() ?? [])].filter((one) => one?.visible), { fog, background } = scene;
  for (const one of hidden) one.visible = false;
  scene.fog = null;
  if (behind) scene.background = new THREE.Color(behind);
  const page = Object.assign(document.createElement('canvas'), { width: size[0], height: size[1] });
  try {
    renderer.setPixelRatio(1);
    renderer.setSize(size[0] * fine, size[1] * fine, false);
    renderer.render(scene, eye);
    page.getContext('2d', { willReadFrequently: true }).drawImage(world.canvas, 0, 0, ...size);
  } finally {
    for (const one of hidden) one.visible = true;
    Object.assign(scene, { fog, background });
    world.fit();
  }
  return page;
}
