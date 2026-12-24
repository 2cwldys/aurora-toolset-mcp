// The game's own way to light a surface: its picture, mixed with what it mirrors, times all light that falls on it, and that is never more than full.
// Lamps are read from two small pictures: what each lamp is like, and which eight count in which part of the ground. So there can be hundreds of them.
import * as THREE from 'three';

const MOST = 512; // lamps
const CELLS = 48; // parts of the ground, each way
const EIGHT = 8;

const spots = new Float32Array(MOST * 2 * 4);
const near = new Float32Array(CELLS * CELLS * 2 * 4).fill(-1);
const table = (data, wide, high) => {
  const made = new THREE.DataTexture(data, wide, high, THREE.RGBAFormat, THREE.FloatType);
  made.needsUpdate = true;
  return made;
};
export const shared = { time: { value: 0 }, lamps: { value: table(spots, MOST, 2) }, near: { value: table(near, CELLS, CELLS * 2) }, cells: { value: new THREE.Vector4(0, 0, 1, 0) } };

const LAMPS = `
  uniform sampler2D gameLamps; uniform sampler2D gameNear; uniform vec4 gameCells; uniform float gameTime; varying vec3 vGameSpot;
  vec3 gameLamplight(vec3 way) {
    if (gameCells.w < 0.5) return vec3(0.0);
    ivec2 cell = ivec2((vGameSpot.xz - gameCells.xy) * gameCells.z);
    if (cell.x < 0 || cell.y < 0 || cell.x >= ${CELLS} || cell.y >= ${CELLS}) return vec3(0.0);
    vec3 all = vec3(0.0);
    for (int row = 0; row < 2; row++) {
      vec4 four = texelFetch(gameNear, ivec2(cell.x, cell.y * 2 + row), 0);
      for (int n = 0; n < 4; n++) {
        if (four[n] < 0.0) return all;
        vec4 lamp = texelFetch(gameLamps, ivec2(int(four[n]), 0), 0);
        vec4 color = texelFetch(gameLamps, ivec2(int(four[n]), 1), 0);
        vec3 there = lamp.xyz - vGameSpot;
        float part = dot(there, there) / (lamp.w * lamp.w);
        if (part >= 1.0) continue;
        float strong = (1.0 - part) / (1.0 + 2.5 * part);
        all += color.rgb * strong * (color.a > 0.5 ? 1.0 : max(0.0, dot(way, normalize((viewMatrix * vec4(there, 0.0)).xyz))));
      }
    }
    return all;
  }
  void main() {`;

/** about: what Python wrote beside a material. mirror and around: pictures, or null */
export function lightAsInGame(made, { mirror = null, around = null, flows = false } = {}) {
  made.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { gameLamps: shared.lamps, gameNear: shared.near, gameCells: shared.cells, gameTime: shared.time, gameAround: { value: around }, gameMirror: { value: mirror } });
    shader.vertexShader = shader.vertexShader.replace('void main() {', 'varying vec3 vGameSpot;\nvoid main() {')
      .replace('#include <project_vertex>', `#include <project_vertex>
        vec4 gameAt = vec4(transformed, 1.0);
        #ifdef USE_INSTANCING
          gameAt = instanceMatrix * gameAt;
        #endif
        vGameSpot = (modelMatrix * gameAt).xyz;`);
    shader.fragmentShader = shader.fragmentShader.replace('void main() {', `${around ? 'uniform sampler2D gameAround; uniform sampler2D gameMirror;' : ''}${LAMPS}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        ${around ? `vec3 gameWay = normal;
        ${flows ? 'gameWay = normalize(gameWay + 0.11 * vec3(sin(vGameSpot.x * 3.1 + gameTime * 1.3) + sin(vGameSpot.z * 4.3 - gameTime * 1.1), cos(vGameSpot.z * 3.7 + gameTime * 1.2) + sin((vGameSpot.x + vGameSpot.z) * 2.3 + gameTime * 0.8), 0.0));' : ''}
        vec2 gameLook = gameWay.xy / (1.0 + abs(gameWay.z)) - 0.5 * vViewPosition.xy / (vViewPosition.z + 0.2);
        diffuseColor.rgb = mix(diffuseColor.rgb, texture2D(gameAround, 0.5 * gameLook + vec2(0.5, 0.25)).rgb, ${mirror ? 'texture2D(gameMirror, vMapUv).r' : '0.45'});` : ''}`)
      .replace('#include <lights_lambert_fragment>', '#include <lights_lambert_fragment>\nmaterial.diffuseColor = vec3(1.0);')
      .replace('vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;',
        'vec3 outgoingLight = diffuseColor.rgb * clamp(reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance + gameLamplight(normal), 0.0, 1.0);');
  };
  made.customProgramCacheKey = () => `game${around ? ' around' : ''}${mirror ? ' mirror' : ''}${flows ? ' flows' : ''}`;
  return made;
}

/** Which lamps count where. lamps: [{at, color, radius, only}], the box in which things stand */
export function laid(lamps, box) {
  const all = lamps.slice(0, MOST);
  const size = Math.max(box.max.x - box.min.x, box.max.z - box.min.z, 1) * 1.02;
  const wide = size / CELLS;
  shared.cells.value.set((box.min.x + box.max.x - size) / 2, (box.min.z + box.max.z - size) / 2, 1 / wide, all.length ? 1 : 0);
  near.fill(-1);
  const bright = all.map(({ color, radius }) => Math.max(color.r, color.g, color.b, 0.02) * radius);
  for (let z = 0; z < CELLS; z += 1) {
    for (let x = 0; x < CELLS; x += 1) {
      const [mx, mz] = [shared.cells.value.x + (x + 0.5) * wide, shared.cells.value.y + (z + 0.5) * wide];
      const found = [];
      all.forEach((lamp, n) => {
        const away = Math.max(0, Math.hypot(lamp.at.x - mx, lamp.at.z - mz) - wide * 0.71);
        if (away < lamp.radius) found.push([bright[n] * (1 - (away / lamp.radius) ** 2), n]);
      });
      found.sort((a, b) => b[0] - a[0]).slice(0, EIGHT).forEach(([, n], k) => { near[(z * 2 + (k >> 2)) * CELLS * 4 + x * 4 + (k & 3)] = n; });
    }
  }
  shared.near.value.needsUpdate = true;
  burning(all);
}

/** Their colors and places at this moment */
export function burning(lamps) {
  lamps.slice(0, MOST).forEach(({ at, color, radius, only }, n) => {
    spots.set([at.x, at.y, at.z, Math.max(0.01, radius)], n * 4);
    spots.set([color.r, color.g, color.b, only ? 1 : 0], (MOST + n) * 4);
  });
  shared.lamps.value.needsUpdate = true;
}
