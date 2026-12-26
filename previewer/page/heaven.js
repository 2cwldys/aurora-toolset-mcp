// The sky over an area: the models that the game puts around everybody, one for each time of the day. One sees their pictures as they are: no light falls onto a sky, and no fog is before it.
import * as THREE from 'three';
import { Model } from './model.js';

const SKY = {
  // Always around the eye, and behind everything else. Who looks steeply down has the area before them like a plan, and nothing around it: at 28 degrees down it begins to fade, at 38 it is gone
  vertexShader: `
    varying vec2 at; varying float seen;
    void main() {
      at = uv;
      seen = smoothstep(-0.62, -0.47, -viewMatrix[1].z);
      gl_Position = (projectionMatrix * vec4(mat3(viewMatrix) * (modelMatrix * vec4(position, 1.0)).xyz, 1.0)).xyww;
    }`,
  fragmentShader: `
    uniform sampler2D map; uniform vec3 tint; varying vec2 at; varying float seen;
    void main() {
      #ifdef PICTURE
        gl_FragColor = vec4(texture2D(map, at).rgb, seen);
      #else
        gl_FragColor = vec4(tint, seen);
      #endif
    }`,
};

async function dome(file) {
  const { root } = await Model.of(file);
  root.traverse((node) => {
    if (!node.isMesh) return;
    const { map, color } = node.material;
    node.material = new THREE.ShaderMaterial({ ...SKY, defines: map ? { PICTURE: '' } : {}, uniforms: { map: { value: map }, tint: { value: color } }, transparent: true, depthWrite: false });
    node.material.allowOverride = false; // without colors, too, the sky is a sky
    Object.assign(node, { renderOrder: -10, castShadow: false, receiveShadow: false, frustumCulled: false });
  });
  return root;
}

export class Heaven {
  /** lights: those of a scene, each with the model of its sky, if it has one. A sky that can't be loaded is none */
  static async of(lights = {}) {
    const files = [...new Set(Object.values(lights).map((light) => light.dome).filter(Boolean))];
    const made = await Promise.all(files.map((file) => dome(file).catch(() => null)));
    return new Heaven(lights, new Map(files.map((file, n) => [file, made[n]]).filter(([, one]) => one)));
  }

  constructor(lights, domes) {
    Object.assign(this, { lights, domes });
  }

  /** The sky of this light, and no other */
  at(light) {
    for (const [file, one] of this.domes) one.visible = file === this.lights[light]?.dome;
  }

  /** Its pictures are the largest of all: the graphics card shall not keep them */
  gone() {
    for (const one of this.domes.values()) {
      one.removeFromParent();
      one.traverse(({ material }) => { material?.uniforms.map.value?.dispose(); material?.dispose(); });
    }
  }
}
