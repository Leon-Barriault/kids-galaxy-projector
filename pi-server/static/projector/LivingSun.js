import * as THREE from 'three';

const NOISE3 = `
  float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float noise(vec3 x) {
    vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
  }
  float fbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++) { s += a * noise(p); p = p * 2.07 + 3.7; a *= 0.5; } return s; }
`;

const SURFACE_VERTEX = `
  varying vec3 vNormalW; varying vec3 vLocal; varying vec3 vView;
  void main() { vLocal = normalize(position); vec4 w = modelMatrix * vec4(position, 1.0); vNormalW = normalize(mat3(modelMatrix) * normal); vView = normalize(cameraPosition - w.xyz); gl_Position = projectionMatrix * viewMatrix * w; }
`;
const SURFACE_FRAGMENT = `
  varying vec3 vNormalW; varying vec3 vLocal; varying vec3 vView; uniform float uTime;
  ${NOISE3}
  void main() {
    float facing = clamp(dot(normalize(vNormalW), normalize(vView)), 0.0, 1.0);
    vec3 p = vLocal * 3.4;
    vec3 flow = vec3(fbm(p + uTime * 0.05), fbm(p + 5.2 - uTime * 0.04), fbm(p + 9.7)) - 0.5;
    float cells = fbm(p * 3.2 + flow * 3.0 + uTime * 0.03);
    float spots = smoothstep(0.60, 0.72, fbm(p * 0.9 + flow + 21.0));
    float heat = 0.55 + cells * 0.75 - spots * 0.42;
    vec3 ember = vec3(0.86, 0.13, 0.01), gold = vec3(1.0, 0.42, 0.05), white = vec3(1.0, 0.80, 0.42);
    vec3 colour = mix(ember, gold, smoothstep(0.38, 0.78, heat)); colour = mix(colour, white, smoothstep(0.80, 1.12, heat));
    // A star is darker and redder at its edge.
    float limb = pow(facing, 0.46);
    colour = mix(ember * 0.8, colour, limb);
    gl_FragColor = vec4(colour * (0.42 + 0.72 * limb * heat), 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;
const CORONA_VERTEX = `
  varying vec2 vAt; uniform float uSize;
  void main() { vAt = position.xy; vec4 c = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); c.xy += position.xy * uSize; gl_Position = projectionMatrix * c; }
`;
const CORONA_FRAGMENT = `
  varying vec2 vAt; uniform float uTime; uniform float uCore;
  ${NOISE3}
  void main() {
    float r = length(vAt); if (r > 1.0) discard;
    float out1 = max(0.0, (r - uCore) / (1.0 - uCore)); vec2 way = vAt / max(r, 1e-4);
    float rays = fbm(vec3(way * 3.1, uTime * 0.03)) * 0.6 + fbm(vec3(way * 9.0, r * 1.4 - uTime * 0.05)) * 0.4;
    float inner = exp(-out1 * 16.0) * 0.55, outer = exp(-out1 * (3.6 + 3.8 * (1.0 - rays))) * 0.15;
    float light = (inner + outer * (0.45 + rays)) * pow(1.0 - r, 1.2);
    vec3 colour = mix(vec3(1.0, 0.40, 0.10), vec3(1.0, 0.80, 0.46), exp(-out1 * 5.0));
    gl_FragColor = vec4(colour * light, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

/** A star with a moving surface and a soft corona instead of a disc with rings. */
export function createLivingSun(radius = 2.5) {
  const group = new THREE.Group();
  const surface = new THREE.Mesh(new THREE.SphereGeometry(radius, 64, 48), new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 } }, vertexShader: SURFACE_VERTEX, fragmentShader: SURFACE_FRAGMENT,
  }));
  const size = radius * 6.4;
  const corona = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uSize: { value: size }, uCore: { value: (radius * 0.94) / size } },
    vertexShader: CORONA_VERTEX, fragmentShader: CORONA_FRAGMENT, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  }));
  corona.frustumCulled = false;
  corona.renderOrder = -1;
  group.add(surface, corona);
  group.userData.update = (t) => { surface.material.uniforms.uTime.value = t; corona.material.uniforms.uTime.value = t; };
  return { group, surface, corona };
}
