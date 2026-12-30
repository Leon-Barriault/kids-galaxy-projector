import * as THREE from 'three';

import { HolidayScene } from './HolidayScene.js';
import { holidaySceneFor } from './HolidayRegistry.js';
import { LivingSun } from './LivingSun.js';
import { wallPrefersCalmMotion } from './MotionPolicy.js';
import { OrbitLines } from './OrbitLines.js';
import { applyPiRenderBudget } from './ProjectorQuality.js';
import { SkyBackdrop } from './SkyBackdrop.js';
import { softSprite } from './SoftSprite.js';
import { refilterStudio } from './StudioEnvironment.js';
import { normalizeTheme, themeDefinition } from './ThemeRegistry.js';

/** Where the soft light on the viewer's side stands, seen from the camera. */
const VIEWER_LIGHT_FROM = Object.freeze([-22, 30, 40]);
/** Holiday particles fill the space around the orbits and stay off the viewer. */
const PARTICLE_SPACE = 0.35;
/** Only the middle of a soft light is bright, so it is drawn larger than a dot. */
const SOFT_PARTICLE = 3;

/** Owns Three.js scene construction, ambient bodies, lights, and rendering. */
export class GalaxyScene {
  constructor(container, animator) {
    if (!container) throw new Error('Missing #canvas-container');

    this.animator = animator;
    this.scene = new THREE.Scene();
    const defaultTheme = themeDefinition('default');
    this.scene.background = new THREE.Color(defaultTheme.background);
    this.scene.fog = new THREE.FogExp2(defaultTheme.background, 0.001);
    this.seasonalParticles = null;
    this.starRotationSpeed = 0.0002;
    this.sky = null;
    this.theme = 'default';
    this.calm = true;
    this.particleMotion = 'drift';
    this.holidayScene = null;

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: 'high-performance',
    });
    applyPiRenderBudget(
      this.renderer,
      window.innerWidth,
      window.innerHeight,
      window.devicePixelRatio,
    );
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    // Khronos PBR Neutral rather than ACES Filmic. ACES is a film-emulation
    // curve: it desaturates on its way to white and drags hue with it, which is
    // right for photographic footage and wrong for a wall of flat saturated
    // poster paint. Measured across the tablet's own palette it was costing
    // about 16/255 of chroma per swatch and pulling every hue roughly 1.4
    // degrees off the colour the child actually picked - a blue arriving as a
    // pale grey-blue, a yellow arriving nearly white.
    //
    // The exposure is not a re-guess. ACES scales by exposure/0.6 internally
    // before its curve, so a like-for-like swap needs a *higher* number, not a
    // lower one, and eyeballing it would have gone the wrong way. 1.91 is the
    // value that holds mid-grey (168 -> 164 of 255) and mean picture brightness
    // (136.1 -> 136.2) across the palette and a nine-stop irradiance sweep.
    // scripts/js/derive_tone_exposure.mjs solves it from the two curves exactly
    // as vendored - `make check-render-math` re-derives it.
    // Highlight clipping drops from 9.3% of samples to none, because Neutral
    // asymptotes toward white where ACES saturates hard against it.
    this.renderer.toneMapping = THREE.NeutralToneMapping;
    this.renderer.toneMappingExposure = 1.91;
    container.appendChild(this.renderer.domElement);

    this.addLights();
    this.sky = new SkyBackdrop(this.scene, this.renderer);
    this.stars = this.sky.stars;
    this.holidayScene = new HolidayScene(this.scene, this.renderer);
    /** The view of the whole gallery, also while the camera visits a planet. */
    this.gallery = null;

    this.sunGroup = new THREE.Group();
    this.scene.add(this.sunGroup);
    this.sun = this.createSun();

    this.orbitLines = new OrbitLines(this.scene);
    this.companions = [];
    // One small rock between the sun and the first orbit gives scale. It has no
    // line of its own: that close, it would only cross the sun.
    this.addCompanion(0.13, 0xb9a08c, 2.45, 0, 0.16, 1.0);
    /** Where the camera looks from; the rings lean towards it. */
    this.viewer = null;
  }

  addLights() {
    // These lights only keep the night side readable. The sun at the centre of
    // the galaxy is the key light for highlights, crater rims and relief.
    const defaultTheme = themeDefinition('default');
    this.ambientLight = new THREE.AmbientLight(
      defaultTheme.ambient,
      defaultTheme.ambientIntensity,
    );
    this.scene.add(this.ambientLight);
    this.fillLight = new THREE.HemisphereLight(
      defaultTheme.fill,
      0x080b16,
      defaultTheme.fillIntensity,
    );
    this.scene.add(this.fillLight);
    // A photographer's reflector on the viewer's side, so a drawing stays
    // readable when its planet passes in front of the sun.
    this.viewerLight = new THREE.DirectionalLight(0xdce6ff, 1.05);
    this.scene.add(this.viewerLight, this.viewerLight.target);
  }

  createSun() {
    this.star = new LivingSun(this.renderer);
    this.sunGroup.add(this.star.group);
    // Light that fades with the square of the distance left the outer planets
    // nearly dark. This one fades gently: every orbit is lit by the sun, none is
    // burnt out and none is lost.
    this.sunLight = new THREE.PointLight(0xfff0d6, 7.4, 130, 0.42);
    this.sunGroup.add(this.sunLight);
    return this.star.surface;
  }

  addCompanion(radius, color, a, _e, inclination, periodScale) {
    const mesh = new THREE.Mesh(
      new THREE.SphereGeometry(radius, 24, 24),
      new THREE.MeshStandardMaterial({
        color,
        roughness: 0.7,
        metalness: 0.05,
      }),
    );
    this.scene.add(mesh);
    this.companions.push({
      mesh,
      a,
      e: 0,
      i: inclination,
      n: this.animator.meanMotion(a) * periodScale,
      M0: Math.random() * Math.PI * 2,
    });
  }

  applyBehavior(behavior) {
    const theme = normalizeTheme(behavior?.theme);
    const selected = themeDefinition(theme);
    this.theme = theme;
    this.scene.background.setHex(selected.background);
    this.scene.fog.color.setHex(selected.background);
    this.ambientLight.color.setHex(selected.ambient);
    this.ambientLight.intensity = selected.ambientIntensity;
    this.fillLight.color.setHex(selected.fill);
    this.fillLight.intensity = selected.fillIntensity;

    const ambientEnabled = behavior?.ambient_effects !== false;
    this.calm = wallPrefersCalmMotion(behavior);
    this.particleMotion = holidaySceneFor(theme).particleMotion;
    this.starRotationSpeed = ambientEnabled
      ? selected.starRotationSpeed
      : theme === 'remembrance-day'
        ? 0.00005
        : 0.0002;
    this.sky?.applyBehavior(behavior);
    this.stars = this.sky?.stars || this.stars;
    this.holidayScene?.applyBehavior(behavior);

    this.disposeSeasonalParticles();
    if (!ambientEnabled || !selected.particles?.length) return;

    this.seasonalParticles = this.createSeasonalParticles(
      selected.particles,
      selected.particleCount,
    );
    this.seasonalParticles.material.size = selected.particleSize * SOFT_PARTICLE;
    this.seasonalParticles.material.opacity = selected.particleOpacity;
    this.seasonalParticles.userData.kidsGalaxySeasonalTheme = theme;
    this.seasonalParticles.userData.kidsGalaxyThemeRegistry = true;
    this.scene.add(this.seasonalParticles);
  }

  createSeasonalParticles(palette, count = 420) {
    const geometry = new THREE.BufferGeometry();
    const positions = new Float32Array(count * 3);
    const colors = new Float32Array(count * 3);
    const color = new THREE.Color();

    for (let i = 0; i < count; i += 1) {
      const r = (18 + Math.random() * 45) * PARTICLE_SPACE;
      const theta = Math.random() * Math.PI * 2;
      const y = (Math.random() - 0.5) * 30 * PARTICLE_SPACE;
      positions[i * 3] = Math.cos(theta) * r;
      positions[i * 3 + 1] = y;
      positions[i * 3 + 2] = Math.sin(theta) * r;

      color.setHex(palette[i % palette.length]);
      colors[i * 3] = color.r;
      colors[i * 3 + 1] = color.g;
      colors[i * 3 + 2] = color.b;
    }

    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    return new THREE.Points(
      geometry,
      new THREE.PointsMaterial({
        size: 0.28,
        map: softSprite(),
        vertexColors: true,
        transparent: true,
        opacity: 0.78,
        sizeAttenuation: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    );
  }

  disposeSeasonalParticles() {
    if (!this.seasonalParticles) return;
    this.scene.remove(this.seasonalParticles);
    this.seasonalParticles.geometry.dispose();
    this.seasonalParticles.material.dispose();
    this.seasonalParticles = null;
  }

  add(object) {
    this.scene.add(object);
  }

  remove(object) {
    this.scene.remove(object);
  }

  update(t) {
    this.star.update(t);

    for (const companion of this.companions) {
      companion.mesh.position.copy(this.animator.positionOnOrbit(companion, t));
      companion.mesh.rotation.y += 0.01;
    }

    this.sky?.update(t);
    this.holidayScene?.update(t);
    if (this.seasonalParticles) {
      const pace = this.calm ? 0.28 : 1;
      const motion = this.particleMotion;
      if (motion === 'still') {
        this.seasonalParticles.rotation.y -= 0.0002 * pace;
      } else if (motion === 'fall') {
        this.seasonalParticles.rotation.y -= 0.0005 * pace;
        this.seasonalParticles.position.y = Math.sin(t * 0.12 * pace) * 0.35;
      } else if (motion === 'rise') {
        this.seasonalParticles.rotation.y += 0.0007 * pace;
        this.seasonalParticles.position.y = Math.sin(t * 0.1 * pace) * 0.28;
      } else if (motion === 'swirl') {
        this.seasonalParticles.rotation.y -= 0.0012 * pace;
        this.seasonalParticles.rotation.x = Math.sin(t * 0.1 * pace) * 0.05;
      } else {
        this.seasonalParticles.rotation.y -= 0.0008 * pace;
        this.seasonalParticles.rotation.x = Math.sin(t * 0.08 * pace) * 0.04;
      }
    }
  }

  /**
   * The browser lost the graphics card and has it back with an empty memory.
   * Drawings are uploaded again by themselves. What the card had painted is not.
   */
  repaint() {
    this.sky.repaint();
    this.star.repaint();
    refilterStudio(this.renderer);
  }

  render(camera) {
    this.orbitLines.update();
    this.holidayScene.standBefore(this.gallery || camera, camera);
    this.viewer = camera.position;
    this.viewerLight.position
      .set(...VIEWER_LIGHT_FROM)
      .applyQuaternion(camera.quaternion);
    this.renderer.render(this.scene, camera);
  }
}
