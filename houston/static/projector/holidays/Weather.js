/**
 * Snow, leaves, petals and confetti.
 *
 * Each falls through a deep box in front of the viewer and starts again at the top. The
 * graphics card moves them, so a hundred cost no more than one.
 */
import * as THREE from 'three';

/** Half the width and height of the box, and how near and far it reaches. */
const BOX = Object.freeze({ wide: 31, high: 21, near: 17, far: 66 });

const FALL = `
  uniform float uTime;
  attribute vec3 place;
  attribute vec4 chance;
  /** Where a flake is now. It keeps its own speed and swings its own way. */
  vec3 falling() {
    float high = ${(BOX.high * 2).toFixed(1)};
    vec3 at = place;
    at.y = mod(place.y - uTime * (0.55 + 0.75 * chance.x) * SPEED, high) - high * 0.5;
    at.x += sin(uTime * (0.35 + 0.5 * chance.y) + chance.z * 6.2832) * SWING;
    return at;
  }
`;

function places(many, random) {
  const place = new Float32Array(many * 3);
  const chance = new Float32Array(many * 4);
  for (let one = 0; one < many; one += 1) {
    // More of them far away, as the view is wider there.
    const deep = BOX.near + (BOX.far - BOX.near) * Math.sqrt(random());
    place[one * 3] = (random() * 2 - 1) * BOX.wide * (0.45 + (0.75 * deep) / BOX.far);
    place[one * 3 + 1] = random() * BOX.high * 2;
    place[one * 3 + 2] = -deep;
    for (let roll = 0; roll < 4; roll += 1) chance[one * 4 + roll] = random();
  }
  return { place, chance };
}

/** @param {{ clock: any, random: () => number, many?: number, size?: number, strength?: number }} wish */
export function snowfall({ clock, random, many = 620, size = 0.17, strength = 0.85 }) {
  const { place, chance } = places(many, random);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(place, 3));
  geometry.setAttribute('place', new THREE.BufferAttribute(place, 3));
  geometry.setAttribute('chance', new THREE.BufferAttribute(chance, 4));
  const flakes = new THREE.Points(geometry, new THREE.ShaderMaterial({
    uniforms: { uTime: clock.uTime, uPixels: { value: 1 }, uSize: { value: size }, uStrength: { value: strength } },
    vertexShader: `
      #define SPEED 1.0
      #define SWING 0.9
      ${FALL}
      uniform float uPixels;
      uniform float uSize;
      varying float vLight;
      void main() {
        vec4 seen = modelViewMatrix * vec4(falling(), 1.0);
        float wide = uSize * (0.5 + chance.w) * uPixels / -seen.z;
        // A flake smaller than a point of the picture is a fainter one.
        // The camera may fly through the snow: a flake in front of it is no snowball.
        gl_PointSize = clamp(wide, 2.2, 0.02 * uPixels);
        vLight = min(1.0, wide / 2.2);
        gl_Position = projectionMatrix * seen;
      }`,
    fragmentShader: `
      varying float vLight;
      uniform float uStrength;
      void main() {
        float reach = length(gl_PointCoord * 2.0 - 1.0);
        if (reach > 1.0) discard;
        gl_FragColor = vec4(vec3(0.93, 0.96, 1.0), uStrength * vLight * smoothstep(1.0, 0.25, reach));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    transparent: true,
    depthWrite: false,
  }));
  flakes.frustumCulled = false;
  flakes.renderOrder = 6;
  flakes.onBeforeRender = (renderer, scene, camera) => {
    flakes.material.uniforms.uPixels.value = renderer.domElement.height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
  };
  return flakes;
}

/**
 * Flat things that turn while they fall: leaves, petals and confetti.
 *
 * @param {{ clock: any, random: () => number, shape: any, tints: number[], many?: number, size?: number, speed?: number, swing?: number }} wish
 */
export function flutter({ clock, random, shape, tints, many = 70, size = 1, speed = 1, swing = 1.6 }) {
  const { place, chance } = places(many, random);
  const geometry = new THREE.InstancedBufferGeometry().copy(shape);
  geometry.instanceCount = many;
  const tint = new Float32Array(many * 3);
  for (let one = 0; one < many; one += 1) new THREE.Color(tints[one % tints.length]).toArray(tint, one * 3);
  geometry.setAttribute('place', new THREE.InstancedBufferAttribute(place, 3));
  geometry.setAttribute('chance', new THREE.InstancedBufferAttribute(chance, 4));
  geometry.setAttribute('tint', new THREE.InstancedBufferAttribute(tint, 3));
  const pieces = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    uniforms: { uTime: clock.uTime, uSize: { value: size } },
    vertexShader: `
      #define SPEED ${speed.toFixed(3)}
      #define SWING ${swing.toFixed(3)}
      ${FALL}
      uniform float uSize;
      attribute vec3 tint;
      varying vec3 vTint;
      varying vec3 vFacing;
      mat3 turned(vec3 axis, float angle) {
        float s = sin(angle), c = cos(angle), o = 1.0 - c;
        return mat3(o * axis.x * axis.x + c, o * axis.x * axis.y + axis.z * s, o * axis.z * axis.x - axis.y * s,
          o * axis.x * axis.y - axis.z * s, o * axis.y * axis.y + c, o * axis.y * axis.z + axis.x * s,
          o * axis.z * axis.x + axis.y * s, o * axis.y * axis.z - axis.x * s, o * axis.z * axis.z + c);
      }
      void main() {
        vec3 axis = normalize(chance.xyz * 2.0 - 1.0 + 0.001);
        mat3 turn = turned(axis, uTime * (0.5 + chance.w) * 0.9 + chance.y * 6.2832);
        vTint = tint;
        vFacing = normalMatrix * (turn * normal);
        vec3 middle = falling();
        // The camera may fly through the leaves: none covers the wall.
        float room = smoothstep(2.0, 6.0, -(modelViewMatrix * vec4(middle, 1.0)).z);
        vec3 at = middle + turn * position * uSize * room * (0.75 + 0.5 * chance.w);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(at, 1.0);
      }`,
    fragmentShader: `
      varying vec3 vTint;
      varying vec3 vFacing;
      void main() {
        vec3 facing = normalize(vFacing) * (gl_FrontFacing ? 1.0 : -1.0);
        float lit = 0.36 + 0.5 * max(0.0, dot(facing, normalize(vec3(-0.5, 0.65, 0.58)))) + 0.2 * pow(max(0.0, facing.z), 6.0);
        gl_FragColor = vec4(vTint * lit, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    side: THREE.DoubleSide,
  }));
  pieces.frustumCulled = false;
  return pieces;
}

/** One petal, a little hollow. */
export function petalShape() {
  const outline = new THREE.Shape();
  outline.moveTo(0, -0.5);
  outline.bezierCurveTo(0.5, -0.3, 0.5, 0.35, 0.08, 0.5);
  outline.lineTo(0, 0.4);
  outline.lineTo(-0.08, 0.5);
  outline.bezierCurveTo(-0.5, 0.35, -0.5, -0.3, 0, -0.5);
  const petal = new THREE.ShapeGeometry(outline, 5);
  const places = petal.attributes.position;
  for (let point = 0; point < places.count; point += 1) places.setZ(point, places.getX(point) ** 2 * 0.7);
  petal.computeVertexNormals();
  return petal;
}

/** A small strip of paper with a curl. */
export function confettiShape() {
  const strip = new THREE.PlaneGeometry(0.62, 1, 1, 4);
  const places = strip.attributes.position;
  for (let point = 0; point < places.count; point += 1) places.setZ(point, Math.sin(places.getY(point) * 3) * 0.2);
  strip.computeVertexNormals();
  return strip;
}
