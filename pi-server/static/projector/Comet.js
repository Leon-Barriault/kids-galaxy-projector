import * as THREE from 'three';

import { softSprite } from './SoftSprite.js';

const TAIL_LENGTH = 5.2;
const TAIL_WIDTH = 0.95;
const HEAD_SIZE = 0.95;

// A strip that starts at the head, points away from the sun and always turns its
// flat side to the viewer.
const TAIL_VERTEX = `
  varying vec2 vAt;
  uniform vec3 uAway;
  void main() {
    vAt = vec2(position.x * 2.0, position.y + 0.5);
    vec3 head = (modelMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
    vec3 across = normalize(cross(uAway, cameraPosition - head) + vec3(0.0001));
    vec3 at = head + uAway * vAt.y * ${TAIL_LENGTH.toFixed(2)} + across * vAt.x * ${TAIL_WIDTH.toFixed(2)};
    gl_Position = projectionMatrix * viewMatrix * vec4(at, 1.0);
  }
`;

// Two tails, as a real comet has: pale dust that lags behind in a gentle curve,
// and a thin straight line of blue gas.
const TAIL_FRAGMENT = `
  varying vec2 vAt;
  void main() {
    float along = vAt.y;
    float wide = mix(0.07, 0.7, pow(along, 0.85));
    float dust = exp(-pow((vAt.x - 0.24 * along * along) / wide, 2.0) * 3.0) * pow(1.0 - along, 1.8) * mix(1.0, 0.45, along);
    float gas = exp(-pow(vAt.x / mix(0.04, 0.12, along), 2.0)) * pow(1.0 - along, 1.1);
    vec3 colour = vec3(0.96, 0.90, 0.80) * dust * 0.62 + vec3(0.36, 0.62, 1.0) * gas * 0.5;
    gl_FragColor = vec4(colour, 1.0);
  }
`;

/** A small bright head with a soft tail. */
export class Comet {
  constructor() {
    this.away = new THREE.Vector3(0, 1, 0);
    this.group = new THREE.Group();
    this.group.userData.kidsGalaxyComet = true;
    const head = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: softSprite(),
        color: 0xdff2ff,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      }),
    );
    head.scale.setScalar(HEAD_SIZE);
    const tail = new THREE.Mesh(
      new THREE.PlaneGeometry(1, 1, 1, 1),
      new THREE.ShaderMaterial({
        uniforms: { uAway: { value: this.away } },
        vertexShader: TAIL_VERTEX,
        fragmentShader: TAIL_FRAGMENT,
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
      }),
    );
    tail.frustumCulled = false;
    this.group.add(head, tail);
  }

  /**
   * The wind of the sun blows the tail, not the way the comet goes: after the
   * comet has passed the sun, it flies away tail first.
   */
  moveTo(position) {
    this.group.position.copy(position);
    this.away.copy(position).normalize();
  }
}
