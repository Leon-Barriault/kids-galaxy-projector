/**
 * Visitors that cross the sky now and then: Santa's sleigh, a balloon, a ghost.
 *
 * A path is given in shares of the wall, so it begins and ends outside of the picture on
 * every projector: -1 is the edge on the left, 1 the edge on the right and the top.
 */
import * as THREE from 'three';

import { join } from './ToyKit.js';
import { reindeer, reins, sleigh } from './SleighToys.js';

const at = new THREE.Vector3();
const next = new THREE.Vector3();

/** One visitor on its way, and the time until it comes again. */
export class Passage {
  /**
   * @param {{ visitor: any, path: number[][], deep: number, seconds: number, rest: number,
   *   first?: number, tilt?: number, live?: (time: number) => void }} plan
   */
  constructor({ visitor, path, deep, seconds, rest, first = 8, tilt = 0.5, live = () => {} }) {
    this.visitor = visitor;
    this.path = path;
    this.deep = deep;
    this.seconds = seconds;
    this.rest = rest;
    this.first = first;
    this.tilt = tilt;
    this.live = live;
    visitor.visible = false;
  }

  /** @param {any} target @param {number} share @param {number[]} edge half the width and height of the view, one unit away */
  placeAt(target, share, edge) {
    const [from, over, to] = this.path;
    const rest = 1 - share;
    const bend = (axis) => rest * rest * from[axis] + 2 * rest * share * over[axis] + share * share * to[axis];
    return target.set(bend(0) * edge[0] * this.deep, bend(1) * edge[1] * this.deep, -this.deep);
  }

  update(time, edge) {
    const round = this.seconds + this.rest;
    const now = (time - this.first) % round;
    this.visitor.visible = time >= this.first && now < this.seconds;
    if (!this.visitor.visible) return;
    const share = now / this.seconds;
    this.placeAt(at, share, edge);
    this.placeAt(next, share + 0.01, edge);
    this.visitor.position.copy(at);
    this.visitor.rotation.z = Math.atan2(next.y - at.y, Math.abs(next.x - at.x)) * this.tilt * Math.sign(next.x - at.x);
    this.live(time);
  }
}

/** Golden dust that stays in the air behind the sleigh. */
function starDust(clock, random) {
  const many = 190;
  const place = new Float32Array(many * 3);
  const chance = new Float32Array(many * 3);
  for (let grain = 0; grain < many; grain += 1) {
    const age = random() ** 1.5;
    place.set([-2.2 - age * 17, -0.35 + (random() - 0.5) * (0.5 + age * 3.4) - age * 1.4, (random() - 0.5) * 1.6], grain * 3);
    chance.set([age, random(), random()], grain * 3);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(place, 3));
  geometry.setAttribute('chance', new THREE.BufferAttribute(chance, 3));
  const dust = new THREE.Points(geometry, new THREE.ShaderMaterial({
    uniforms: { uTime: clock.uTime, uPixels: { value: 1 } },
    vertexShader: `
      attribute vec3 chance;
      uniform float uTime;
      uniform float uPixels;
      varying float vLight;
      void main() {
        vec3 at = position;
        at.y += sin(uTime * (0.8 + chance.y) + chance.z * 6.2832) * 0.16;
        vec4 seen = modelViewMatrix * vec4(at, 1.0);
        float twinkle = 0.45 + 0.55 * sin(uTime * (2.0 + 2.5 * chance.y) + chance.z * 6.2832);
        vLight = (1.0 - chance.x) * twinkle;
        gl_PointSize = max(2.0, (0.16 + 0.42 * chance.y * chance.y) * uPixels / -seen.z);
        gl_Position = projectionMatrix * seen;
      }`,
    fragmentShader: `
      varying float vLight;
      void main() {
        float reach = length(gl_PointCoord * 2.0 - 1.0);
        if (reach > 1.0) discard;
        gl_FragColor = vec4(vec3(1.0, 0.74, 0.28) * vLight * (exp(-reach * reach * 7.0) + 0.25 * pow(1.0 - reach, 2.0)), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  }));
  dust.onBeforeRender = (renderer, scene, camera) => {
    dust.material.uniforms.uPixels.value = renderer.domElement.height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
  };
  return dust;
}

/** Santa crosses the wall behind his reindeer. The first one lights the way. */
export function santaPasses({ clock, material, random }) {
  const visitor = new THREE.Group();
  const spots = [[3.9, 0.12, 0.62], [3.9, 0.12, -0.62], [6.5, 0.34, 0.62], [6.5, 0.34, -0.62], [9.1, 0.6, 0]];
  visitor.add(new THREE.Mesh(join([sleigh(), reins(spots.map(([x, y, z]) => [x + 0.5, y + 0.36, z]))]), material));
  const team = new THREE.InstancedMesh(join(reindeer()), material, 4);
  const leader = new THREE.Mesh(join(reindeer({ nose: 0xff3b2e })), material);
  visitor.add(team, leader, starDust(clock, random));
  const step = new THREE.Matrix4();
  const lean = new THREE.Quaternion();
  const tilt = new THREE.Euler();
  const place = new THREE.Vector3();
  const size = new THREE.Vector3(1, 1, 1);
  visitor.traverse((thing) => { thing.frustumCulled = false; });
  // Seen a little from below and from the front, as something that flies.
  visitor.rotation.set(0.06, -0.24, 0);
  visitor.scale.setScalar(1.45);
  const live = (time) => {
    spots.forEach(([x, y, z], index) => {
      const leap = time * 2.6 - index * 0.7;
      place.set(x, y + Math.sin(leap) * 0.16, z);
      lean.setFromEuler(tilt.set(0, 0, Math.cos(leap) * 0.09));
      if (index === 4) {
        leader.position.copy(place);
        leader.quaternion.copy(lean);
      } else team.setMatrixAt(index, step.compose(place, lean, size));
    });
    team.instanceMatrix.needsUpdate = true;
  };
  return new Passage({ visitor, path: [[-1.35, 0.55], [0, 0.92], [1.45, 0.66]], deep: 62, seconds: 30, rest: 80, first: 5, live });
}

/** A balloon that takes its time. */
export function balloonPasses({ material }, parts) {
  const visitor = new THREE.Group();
  const balloon = new THREE.Mesh(join(parts), material);
  balloon.frustumCulled = false;
  balloon.scale.setScalar(1.75);
  visitor.add(balloon);
  return new Passage({
    visitor,
    path: [[-1.25, 0.2], [-0.35, 0.72], [1.3, 0.86]],
    deep: 66,
    seconds: 60,
    rest: 110,
    first: 4,
    tilt: 0,
    live: (time) => {
      balloon.rotation.y = Math.sin(time * 0.1) * 0.9;
      balloon.position.y = Math.sin(time * 0.5) * 0.5;
      balloon.rotation.z = Math.sin(time * 0.4) * 0.05;
    },
  });
}

/** Toy balloons that got away. They rise at one side of the wall. */
export function balloonsRise({ material }, parts, { side = -0.86, first = 40 } = {}) {
  const visitor = new THREE.Group();
  const bunch = new THREE.Mesh(join(parts), material);
  bunch.frustumCulled = false;
  bunch.scale.setScalar(1.3);
  visitor.add(bunch);
  return new Passage({
    visitor,
    path: [[side, -1.5], [side * 0.9, 0], [side * 1.04, 1.3]],
    deep: 58,
    seconds: 34,
    rest: 136,
    first,
    tilt: 0,
    live: (time) => {
      bunch.rotation.y = time * 0.25;
      bunch.position.x = Math.sin(time * 0.6) * 0.6;
    },
  });
}

/** A friendly ghost that has all the time in the world. */
export function ghostPasses({ material }, parts, { first = 26, from = 1 } = {}) {
  const visitor = new THREE.Group();
  const ghost = new THREE.Mesh(join(parts), material);
  ghost.frustumCulled = false;
  ghost.scale.setScalar(1.9);
  visitor.add(ghost);
  return new Passage({
    visitor,
    path: [[1.25 * from, 0.3], [0.2 * from, 0.92], [-1.25 * from, 0.5]],
    deep: 62,
    seconds: 32,
    rest: 78,
    first,
    tilt: 0.2,
    live: (time) => {
      ghost.position.y = Math.sin(time * 0.9) * 0.8;
      ghost.rotation.set(0, -0.5 * from + Math.sin(time * 0.35) * 0.4, Math.sin(time * 0.7) * 0.1);
    },
  });
}
