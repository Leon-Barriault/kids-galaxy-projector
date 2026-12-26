/**
 * Pictures the graphics card paints once and then only looks up.
 *
 * A rich sky or a burning sun costs hundreds of steps for every pixel. Painted
 * once into a picture, it costs one look-up. When the browser loses the graphics
 * card for a moment these pictures are gone with it, so they can be painted again.
 */
import * as THREE from 'three';

const VERTEX = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;

/** Value noise in three directions, and five or six octaves of it. */
export const NOISE = `
  float hash(vec3 p) {
    p = fract(p * 0.3183099 + 0.1);
    p *= 17.0;
    return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
  }
  float noise(vec3 x) {
    vec3 i = floor(x);
    vec3 f = fract(x);
    f = f * f * (3.0 - 2.0 * f);
    return mix(
      mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
      mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y),
      f.z
    );
  }
  float fbm(vec3 p) {
    float strength = 0.5;
    float sum = 0.0;
    for (int octave = 0; octave < 6; octave++) {
      sum += strength * noise(p);
      p = p * 2.03 + 7.1;
      strength *= 0.5;
    }
    return sum;
  }
  /** The direction a place on a map of the whole sphere stands for. */
  vec3 directionAt(vec2 place) {
    float longitude = (place.x - 0.5) * 6.2831853;
    float latitude = (place.y - 0.5) * 3.1415927;
    return vec3(cos(latitude) * cos(longitude), sin(latitude), cos(latitude) * sin(longitude));
  }
`;

export class PaintedOnce {
  /**
   * @param {any} renderer
   * @param {{ width: number, height: number, fragmentShader: string, uniforms?: object,
   *   type?: any, mipmaps?: boolean }} picture
   */
  constructor(renderer, { width, height, fragmentShader, uniforms = {}, type = THREE.HalfFloatType, mipmaps = false }) {
    this.renderer = renderer;
    this.target = new THREE.WebGLRenderTarget(width, height, {
      type,
      depthBuffer: false,
      generateMipmaps: mipmaps,
      minFilter: mipmaps ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter,
    });
    // These are maps of a whole sphere, and longitude goes round.
    this.target.texture.wrapS = THREE.RepeatWrapping;
    this.material = new THREE.ShaderMaterial({
      uniforms,
      vertexShader: VERTEX,
      fragmentShader,
      depthTest: false,
      depthWrite: false,
    });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.material);
    this.quad.frustumCulled = false;
    this.paint();
  }

  get texture() {
    return this.target.texture;
  }

  paint() {
    const { renderer } = this;
    const previous = renderer.getRenderTarget();
    renderer.setRenderTarget(this.target);
    renderer.render(this.quad, new THREE.Camera());
    renderer.setRenderTarget(previous);
  }

  dispose() {
    this.target.dispose();
    this.material.dispose();
    this.quad.geometry.dispose();
  }
}
