import * as THREE from 'three';

const SEGMENTS = 256;
const VERTEX = `
  attribute float angle; varying float vAngle; varying float vSide; attribute float side; uniform float uWidth;
  void main() {
    vAngle = angle; vSide = side;
    vec4 view = modelViewMatrix * vec4(position, 1.0);
    vec3 along = normalize(mat3(modelViewMatrix) * normal);
    // A ribbon that faces the viewer and never gets thinner than the screen can show.
    vec2 seen = along.xy * -view.z + view.xy * along.z;
    vec2 across = normalize(vec2(-seen.y, seen.x) + 1e-5);
    view.xy += across * side * uWidth * -view.z / 34.0;
    gl_Position = projectionMatrix * view;
  }
`;
const FRAGMENT = `
  varying float vAngle; varying float vSide; uniform vec3 uColor; uniform float uHead; uniform float uTail; uniform float uGuide; uniform float uGap; uniform float uShown;
  void main() {
    float behind = mod(uHead - vAngle, 6.2831853);
    // It starts a little behind the planet, so it never crosses the drawing.
    float tail = pow(max(0.0, 1.0 - behind / uTail), 2.2) * smoothstep(uGap, uGap * 1.9, behind);
    float clear = smoothstep(uGap, uGap * 1.6, min(behind, 6.2831853 - behind));
    float soft = 1.0 - vSide * vSide;
    float light = (uGuide * clear + tail * 0.55) * soft * uShown;
    gl_FragColor = vec4(uColor * light, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

/** The path of a planet: a faint circle, bright just behind the planet that drew it. */
export function createOrbitTrail(a, inclination, color, opacity = 0.3) {
  const positions = [];
  const tangents = [];
  const angles = [];
  const sides = [];
  const index = [];
  for (let k = 0; k <= SEGMENTS; k += 1) {
    const angle = (k / SEGMENTS) * Math.PI * 2;
    const [x, y] = [a * Math.cos(angle), a * Math.sin(angle)];
    const [tx, ty] = [-Math.sin(angle), Math.cos(angle)];
    for (const side of [-1, 1]) {
      positions.push(x, y * Math.sin(inclination), y * Math.cos(inclination));
      tangents.push(tx, ty * Math.sin(inclination), ty * Math.cos(inclination));
      angles.push(angle);
      sides.push(side);
    }
    if (k < SEGMENTS) index.push(2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 1, 2 * k + 3, 2 * k + 2);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(tangents, 3));
  geometry.setAttribute('angle', new THREE.Float32BufferAttribute(angles, 1));
  geometry.setAttribute('side', new THREE.Float32BufferAttribute(sides, 1));
  geometry.setIndex(index);
  geometry.userData.kidsGalaxyOrbitGuide = true;
  geometry.userData.kidsGalaxyRingWobble = false;
  geometry.userData.kidsGalaxyCircularGuide = true;
  geometry.userData.radius = a;
  const trail = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: new THREE.Color(color) }, uHead: { value: 0 }, uTail: { value: 1.25 },
      uGuide: { value: opacity * 0.07 }, uWidth: { value: 0.038 }, uGap: { value: 1.12 / a }, uShown: { value: 1 },
    },
    vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
  }));
  trail.renderOrder = -2;
  trail.userData.follow = (angle) => { trail.material.uniforms.uHead.value = angle; };
  trail.userData.tint = (value) => {
    const own = new THREE.Color(value);
    const { h, s } = own.getHSL({ h: 0, s: 0, l: 0 });
    trail.material.uniforms.uColor.value.setHSL(h, Math.min(0.85, s), 0.66);
  };
  return trail;
}
