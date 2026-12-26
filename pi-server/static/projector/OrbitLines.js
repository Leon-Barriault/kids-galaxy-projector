import * as THREE from 'three';

import { SUN_RADIUS } from './LivingSun.js';

const TURN = Math.PI * 2;
const SEGMENTS = 256;
/** The most planets one orbit holds, see ORBITS in PlanetAnimator.js. */
const MOST_PLANETS = 5;
/** How far behind its planet a line still glows, in radians. */
const TAIL_LENGTH = 1.25;
/** Half the width of the line at the middle of the gallery, in scene units. */
const HALF_WIDTH = 0.032;
const GALLERY_DEPTH = 34;
const CIRCLE_LIGHT = 0.08;
const TAIL_LIGHT = 0.42;
const CIRCLE_COLOUR = new THREE.Color(0x8fb8ff);

// A ribbon that always faces the viewer and never gets thinner than the wall can
// show. A plain line is one pixel wide, which breaks up on a projector.
const VERTEX = `
  attribute float angle;
  attribute float side;
  uniform float uHalfWidth;
  varying float vAngle;
  varying float vSide;
  varying vec3 vWorld;
  void main() {
    vAngle = angle;
    vSide = side;
    vec4 world = modelMatrix * vec4(position, 1.0);
    vWorld = world.xyz;
    vec4 seen = viewMatrix * world;
    vec3 along = normalize(mat3(modelViewMatrix) * normal);
    vec2 onWall = along.xy * -seen.z + seen.xy * along.z;
    vec2 across = normalize(vec2(-onWall.y, onWall.x) + 1e-5);
    seen.xy += across * side * uHalfWidth * -seen.z;
    gl_Position = projectionMatrix * seen;
  }
`;

const FRAGMENT = `
  uniform int uCount;
  uniform vec4 uPlanets[${MOST_PLANETS}];
  uniform vec4 uTails[${MOST_PLANETS}];
  uniform vec3 uCircle;
  varying float vAngle;
  varying float vSide;
  varying vec3 vWorld;
  void main() {
    vec3 look = normalize(vWorld - cameraPosition);
    vec3 light = uCircle;
    float free = 1.0;
    for (int i = 0; i < ${MOST_PLANETS}; i++) {
      if (i >= uCount) break;
      float behind = mod(uTails[i].w - vAngle, ${TURN.toFixed(7)});
      light += uTails[i].rgb * pow(max(0.0, 1.0 - behind / ${TAIL_LENGTH.toFixed(2)}), 2.2);
      // As the viewer sees it, the line keeps off every planet: it would cross
      // the drawing wherever the orbit comes towards the viewer.
      vec3 toPlanet = uPlanets[i].xyz - cameraPosition;
      float beside = length(toPlanet - dot(toPlanet, look) * look);
      free *= smoothstep(uPlanets[i].w, uPlanets[i].w * 1.6, beside);
    }
    // Nor across the sun, which stands in the middle of the galaxy.
    vec3 toSun = -cameraPosition;
    free *= smoothstep(${SUN_RADIUS.toFixed(2)}, ${(SUN_RADIUS * 1.35).toFixed(2)}, length(toSun - dot(toSun, look) * look));
    gl_FragColor = vec4(light * free * (1.0 - vSide * vSide), 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

/** A colour that can be seen as a thin line on a dark sky, whatever the child chose. */
function lightOf(colour) {
  const { h, s } = new THREE.Color(colour).getHSL({ h: 0, s: 0, l: 0 });
  return new THREE.Color().setHSL(h, Math.min(0.85, s), 0.66).multiplyScalar(TAIL_LIGHT);
}

function circleGeometry(radius, inclination) {
  const [positions, directions, angles, sides, indices] = [[], [], [], [], []];
  const [rise, run] = [Math.sin(inclination), Math.cos(inclination)];
  for (let step = 0; step <= SEGMENTS; step += 1) {
    const angle = (step / SEGMENTS) * TURN;
    const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
    for (const side of [-1, 1]) {
      positions.push(radius * cos, radius * sin * rise, radius * sin * run);
      directions.push(-sin, cos * rise, cos * run);
      angles.push(angle);
      sides.push(side);
    }
    if (step === SEGMENTS) break;
    const first = step * 2;
    indices.push(first, first + 1, first + 2, first + 1, first + 3, first + 2);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(directions, 3));
  geometry.setAttribute('angle', new THREE.Float32BufferAttribute(angles, 1));
  geometry.setAttribute('side', new THREE.Float32BufferAttribute(sides, 1));
  geometry.setIndex(indices);
  // Perfect circles on purpose. Organic edge movement belongs only to the
  // physical ring attached to a ringed planet.
  geometry.userData.kidsGalaxyOrbitGuide = true;
  geometry.userData.kidsGalaxyRingWobble = false;
  geometry.userData.kidsGalaxyCircularGuide = true;
  geometry.userData.radius = radius;
  return geometry;
}

/** One shared orbit: a faint circle, bright just behind every planet on it. */
class OrbitLine {
  constructor(radius, inclination) {
    this.travellers = [];
    const empty = () => Array.from({ length: MOST_PLANETS }, () => new THREE.Vector4());
    this.mesh = new THREE.Mesh(
      circleGeometry(radius, inclination),
      new THREE.ShaderMaterial({
        uniforms: {
          uCount: { value: 0 },
          uPlanets: { value: empty() },
          uTails: { value: empty() },
          uCircle: { value: CIRCLE_COLOUR.clone().multiplyScalar(CIRCLE_LIGHT) },
          uHalfWidth: { value: HALF_WIDTH / GALLERY_DEPTH },
        },
        vertexShader: VERTEX,
        fragmentShader: FRAGMENT,
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
      }),
    );
    this.mesh.renderOrder = -2;
  }

  /** Bring the bright ends to where the planets are now. */
  update() {
    const { uCount, uPlanets, uTails } = this.mesh.material.uniforms;
    uCount.value = this.travellers.length;
    this.travellers.forEach(({ light, position, angle, clear }, index) => {
      uPlanets.value[index].set(position.x, position.y, position.z, clear);
      uTails.value[index].set(light.r, light.g, light.b, angle);
    });
  }

  dispose() {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}

/** The lines of all orbits. A line exists while at least one planet is on it. */
export class OrbitLines {
  constructor(scene) {
    this.scene = scene;
    this.lines = new Map();
  }

  /**
   * Put a planet on the line of its orbit. Move `position` and `angle` with it.
   *
   * @param {{ a: number, i: number }} orbit
   * @param {{ colour: any, position: any, clear?: number }} planet `clear`: how far
   *   the line stays off the middle of the planet, in scene units
   */
  join({ a, i }, { colour, position, clear = 1.2 }) {
    const key = `${a}/${i}`;
    let line = this.lines.get(key);
    if (!line) {
      line = new OrbitLine(a, i);
      this.lines.set(key, line);
      this.scene.add(line.mesh);
    }
    const traveller = { key, light: lightOf(colour), position, angle: 0, clear };
    line.travellers.push(traveller);
    return traveller;
  }

  leave(traveller) {
    const line = this.lines.get(traveller?.key);
    if (!line) return;
    line.travellers = line.travellers.filter((other) => other !== traveller);
    if (line.travellers.length) return;
    this.lines.delete(traveller.key);
    this.scene.remove(line.mesh);
    line.dispose();
  }

  update() {
    this.lines.forEach((line) => line.update());
  }
}
