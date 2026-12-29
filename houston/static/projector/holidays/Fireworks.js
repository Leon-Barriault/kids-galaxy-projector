/**
 * Fireworks for the great feasts.
 *
 * Slow and silent: a rocket climbs, opens, and its sparks sink and go out. A few of them
 * make a show, and then the sky rests. Always high above the galaxy, and never a flash, so
 * nobody has to look away.
 */
import * as THREE from 'three';

const SPARKS = 200;
/** Every spark is drawn a few times: where it is, and where it just was. */
const TRAIL = 6;
const RISE = 1.6;
const LIFE = 4.6;

const VERTEX = `
  attribute vec3 way;
  attribute vec2 chance;
  attribute float behind;
  uniform float uAge;
  uniform float uReach;
  uniform float uPixels;
  uniform vec3 uFrom;
  uniform vec3 uTo;
  uniform vec3 uFirst;
  uniform vec3 uSecond;
  varying vec3 vColour;
  void main() {
    float age = uAge - behind * 0.075;
    vec3 at;
    float light;
    if (uAge < 0.0) {
      // The rocket: the first sparks climb together and leave a thin tail.
      float up = clamp(1.0 + (uAge - chance.x * 0.34) / ${RISE.toFixed(2)}, 0.0, 1.0);
      at = mix(uFrom, uTo, 1.0 - (1.0 - up) * (1.0 - up));
      light = chance.y < 0.2 && up > 0.0 ? 0.5 * (1.0 - chance.x) * smoothstep(0.0, 0.3, -uAge) : 0.0;
      vColour = vec3(1.0, 0.72, 0.36);
    } else {
      float open = 1.0 - exp(-max(age, 0.0) * 2.1);
      at = uTo + way * uReach * open * (0.9 + 0.14 * chance.x);
      at.y -= 0.42 * age * age;
      float left = clamp(1.0 - age / (${LIFE.toFixed(2)} * (0.72 + 0.28 * chance.x)), 0.0, 1.0);
      float twinkle = 0.72 + 0.28 * sin(age * (7.0 + 5.0 * chance.y) + chance.x * 40.0);
      // It opens softly. A sudden light would be a flash.
      light = age < 0.0 ? 0.0 : left * left * twinkle * smoothstep(0.0, 0.32, age) * exp(-behind * 0.55);
      vColour = mix(uFirst, uSecond, smoothstep(0.25, 0.75, chance.y));
    }
    vColour *= light * 1.5;
    vec4 seen = modelViewMatrix * vec4(at, 1.0);
    gl_PointSize = light <= 0.002 ? 0.0 : max(2.0, (0.42 - behind * 0.045) * uPixels / -seen.z);
    gl_Position = projectionMatrix * seen;
  }
`;

const FRAGMENT = `
  varying vec3 vColour;
  void main() {
    float reach = length(gl_PointCoord * 2.0 - 1.0);
    if (reach > 1.0) discard;
    gl_FragColor = vec4(vColour * (exp(-reach * reach * 6.0) + 0.18 * (1.0 - reach)), 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

/** Sparks that fly the same way as the outline of a leaf, a lily or a heart. */
function alongOutline(shape, spark, random) {
  const spot = shape.getPointAt((spark / SPARKS + random() * 0.004) % 1);
  return [spot.x * 1.7, spot.y * 1.7, (random() - 0.5) * 0.1];
}

function roundAbout(random) {
  const [height, angle] = [random() * 2 - 1, random() * Math.PI * 2];
  const flat = Math.sqrt(1 - height * height);
  return [Math.cos(angle) * flat, height, Math.sin(angle) * flat];
}

function burstShape(outline, random) {
  const many = SPARKS * TRAIL;
  const way = new Float32Array(many * 3);
  const chance = new Float32Array(many * 2);
  const behind = new Float32Array(many);
  for (let spark = 0; spark < SPARKS; spark += 1) {
    const direction = outline ? alongOutline(outline, spark, random) : roundAbout(random);
    const [first, second] = [random(), random()];
    for (let step = 0; step < TRAIL; step += 1) {
      const to = spark * TRAIL + step;
      way.set(direction, to * 3);
      chance.set([first, second], to * 2);
      behind[to] = step;
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(way, 3));
  geometry.setAttribute('way', new THREE.BufferAttribute(way, 3));
  geometry.setAttribute('chance', new THREE.BufferAttribute(chance, 2));
  geometry.setAttribute('behind', new THREE.BufferAttribute(behind, 1));
  return geometry;
}

/** Where they open, in shares of the wall. The words "joined the sky" are in the middle. */
const PLACES = [[-0.62, 0.56], [0.52, 0.58], [-0.26, 0.64], [0.8, 0.5], [-0.82, 0.6], [0.22, 0.62]];

export class Fireworks {
  /** @param {{ random: () => number, tints: number[][], outline?: any, every?: number, show?: number, rest?: number, deep?: number }} wish */
  constructor({ random, tints, outline = null, every = 2.3, show = 8, rest = 55, deep = 74 }) {
    this.tints = tints.map((pair) => pair.map((tint) => new THREE.Color(tint)));
    this.every = every;
    this.show = show;
    this.rest = rest;
    this.deep = deep;
    this.visitor = new THREE.Group();
    this.rockets = [null, outline, null, outline].map((shape) => {
      const rocket = new THREE.Points(burstShape(shape, random), new THREE.ShaderMaterial({
        uniforms: {
          uAge: { value: -RISE },
          uReach: { value: shape ? 7.4 : 8 },
          uPixels: { value: 1 },
          uFrom: { value: new THREE.Vector3() },
          uTo: { value: new THREE.Vector3() },
          uFirst: { value: new THREE.Color() },
          uSecond: { value: new THREE.Color() },
        },
        vertexShader: VERTEX,
        fragmentShader: FRAGMENT,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }));
      rocket.frustumCulled = false;
      rocket.visible = false;
      rocket.onBeforeRender = (renderer, scene, camera) => {
        rocket.material.uniforms.uPixels.value = renderer.domElement.height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
      };
      this.visitor.add(rocket);
      return { rocket, shot: -1 };
    });
  }

  update(time, edge) {
    const round = this.show * this.every + this.rest;
    const evening = Math.floor(time / round);
    const now = time - evening * round;
    this.rockets.forEach((entry, index) => {
      // The same few rockets are lit again and again.
      const again = this.every * this.rockets.length;
      const turn = Math.floor((now - index * this.every) / again);
      const shot = index + turn * this.rockets.length;
      const age = now - shot * this.every - RISE;
      entry.rocket.visible = turn >= 0 && shot < this.show && age < LIFE;
      if (!entry.rocket.visible) return;
      if (entry.shot !== evening * this.show + shot) {
        entry.shot = evening * this.show + shot;
        this.aim(entry, edge);
      }
      entry.rocket.material.uniforms.uAge.value = age;
    });
  }

  aim({ rocket, shot }, edge) {
    const { uniforms } = rocket.material;
    const [x, y] = PLACES[shot % PLACES.length];
    const [first, second] = this.tints[shot % this.tints.length];
    uniforms.uTo.value.set(x * edge[0] * this.deep, y * edge[1] * this.deep, -this.deep);
    uniforms.uFrom.value.set((x * 0.86 + 0.06) * edge[0] * this.deep, 0.08 * edge[1] * this.deep, -this.deep);
    uniforms.uFirst.value.copy(first);
    uniforms.uSecond.value.copy(second);
  }
}
