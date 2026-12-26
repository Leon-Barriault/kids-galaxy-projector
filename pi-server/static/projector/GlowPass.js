import * as THREE from 'three';

const QUAD_VERTEX = `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
const BRIGHT = `
  varying vec2 vUv; uniform sampler2D uImage; uniform vec2 uStep;
  void main() {
    vec3 c = vec3(0.0); for (int x = -1; x <= 1; x += 2) for (int y = -1; y <= 1; y += 2) c += min(texture2D(uImage, vUv + vec2(float(x), float(y)) * uStep).rgb, vec3(12.0));
    c *= 0.25; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(0.62, 1.5, l), 1.0);
  }`;
const BLUR = `
  varying vec2 vUv; uniform sampler2D uImage; uniform vec2 uStep;
  void main() {
    vec3 c = texture2D(uImage, vUv).rgb * 0.2270270; vec2 a = uStep * 1.3846154, b = uStep * 3.2307692;
    c += (texture2D(uImage, vUv + a).rgb + texture2D(uImage, vUv - a).rgb) * 0.3162162;
    c += (texture2D(uImage, vUv + b).rgb + texture2D(uImage, vUv - b).rgb) * 0.0702703;
    gl_FragColor = vec4(c, 1.0);
  }`;
const JOIN = `
  varying vec2 vUv; uniform sampler2D uImage; uniform sampler2D uGlow0; uniform sampler2D uGlow1; uniform sampler2D uGlow2; uniform sampler2D uGlow3; uniform float uAmount;
  void main() {
    vec3 c = texture2D(uImage, vUv).rgb;
    c += (texture2D(uGlow0, vUv).rgb * 0.34 + texture2D(uGlow1, vUv).rgb * 0.30 + texture2D(uGlow2, vUv).rgb * 0.24 + texture2D(uGlow3, vUv).rgb * 0.22) * uAmount;
    // A lens keeps a little less light in its corners.
    vec2 q = vUv - 0.5; c *= 1.0 - 0.42 * smoothstep(0.30, 0.95, dot(q, q) * 2.4);
    gl_FragColor = vec4(c, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    float grain = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453); gl_FragColor.rgb += (grain - 0.5) / 255.0;
  }`;

/** Bright things glow, the way they do through a lens. Four small blurs. */
export class GlowPass {
  constructor(renderer, amount = 0.42) {
    this.renderer = renderer;
    this.scene = new THREE.Scene();
    this.camera = new THREE.Camera();
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
    this.quad.frustumCulled = false;
    this.scene.add(this.quad);
    const make = (fragmentShader, extra = {}) => new THREE.ShaderMaterial({ uniforms: { uImage: { value: null }, uStep: { value: new THREE.Vector2() }, ...extra }, vertexShader: QUAD_VERTEX, fragmentShader, depthTest: false, depthWrite: false });
    this.bright = make(BRIGHT);
    this.blur = make(BLUR);
    this.join = make(JOIN, { uGlow0: { value: null }, uGlow1: { value: null }, uGlow2: { value: null }, uGlow3: { value: null }, uAmount: { value: amount } });
    this.size = new THREE.Vector2();
    this.levels = [];
  }

  fit() {
    const now = this.renderer.getDrawingBufferSize(new THREE.Vector2());
    if (now.equals(this.size)) return;
    this.size.copy(now);
    this.dispose();
    this.image = new THREE.WebGLRenderTarget(now.x, now.y, { type: THREE.HalfFloatType, samples: 4 });
    for (let level = 0; level < 4; level += 1) {
      const scale = 4 * 2 ** level;
      const options = { type: THREE.HalfFloatType, depthBuffer: false };
      const [w, h] = [Math.max(1, Math.round(now.x / scale)), Math.max(1, Math.round(now.y / scale))];
      this.levels.push([new THREE.WebGLRenderTarget(w, h, options), new THREE.WebGLRenderTarget(w, h, options)]);
    }
  }

  draw(material, target) {
    this.quad.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.scene, this.camera);
  }

  render(scene, camera) {
    this.fit();
    const { renderer, bright, blur, join } = this;
    const outside = renderer.getRenderTarget();
    renderer.setRenderTarget(this.image);
    renderer.render(scene, camera);
    let source = this.image.texture;
    this.levels.forEach(([a, b], level) => {
      const first = level === 0 ? bright : blur;
      first.uniforms.uImage.value = source;
      first.uniforms.uStep.value.set(1 / (a.width * 2), 1 / (a.height * 2));
      this.draw(first, a);
      for (let pass = 0; pass < 2; pass += 1) {
        blur.uniforms.uImage.value = a.texture; blur.uniforms.uStep.value.set(1 / a.width, 0); this.draw(blur, b);
        blur.uniforms.uImage.value = b.texture; blur.uniforms.uStep.value.set(0, 1 / a.height); this.draw(blur, a);
      }
      join.uniforms[`uGlow${level}`].value = a.texture;
      source = a.texture;
    });
    join.uniforms.uImage.value = this.image.texture;
    this.draw(join, outside);
  }

  dispose() {
    this.image?.dispose();
    this.levels.flat().forEach((target) => target.dispose());
    this.levels = [];
  }
}
