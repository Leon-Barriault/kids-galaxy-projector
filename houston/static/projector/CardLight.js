/**
 * The light and the finish of the printed card.
 *
 * The card is a product photo of one planet on white paper. It keeps the studio
 * it was approved with, whatever the light on the wall looks like, so a card
 * printed today matches one printed before the wall changed.
 */
import * as THREE from 'three';

import { isQuietNight } from './AtmosphereRim.js';
import { bodyRadiusOf } from './BeveledPatchRelief.js';
import { studioTint } from './DesktopVisualUpgrade.js';
import { themeDefinition } from './ThemeRegistry.js';

const FINISH = Object.freeze({ roughness: 0.42, clearcoat: 0.46, envMapIntensity: 0.85 });
/** Friends and Christmas trees get their light from the studio. On the wall the sun shines on them. */
const FRIEND_FINISH = Object.freeze({ envMapIntensity: 1.4 });
const AMBIENT_FLOOR = 0.56;
const FILL_FLOOR = 0.42;
/** At the distance the publisher gives it, this is firm enough to model the relief. */
const KEY_INTENSITY = 92;

const RIM_VERTEX = `
  varying vec3 vNormal;
  varying vec3 vView;
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    vNormal = normalize(mat3(modelMatrix) * normal);
    vView = normalize(cameraPosition - world.xyz);
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

const RIM_FRAGMENT = `
  varying vec3 vNormal;
  varying vec3 vView;
  uniform vec3 uColor;
  uniform float uStrength;
  void main() {
    float fresnel = pow(1.0 - abs(dot(normalize(vNormal), normalize(vView))), 2.4);
    gl_FragColor = vec4(uColor, fresnel * uStrength);
  }
`;

/**
 * @param {string | undefined} theme the season tints the light a little
 * @returns {{ ambient: any, fill: any, key: any }} new lights, for one picture
 */
export function createCardLights(theme) {
  const season = themeDefinition(theme);
  const ambient = new THREE.AmbientLight(season.ambient, season.ambientIntensity);
  const fill = new THREE.HemisphereLight(season.fill, 0x080b16, season.fillIntensity);
  studioTint({ ambient, fill, ambientFloor: AMBIENT_FLOOR, fillFloor: FILL_FLOOR });
  return { ambient, fill, key: new THREE.PointLight(0xfff1cf, KEY_INTENSITY, 130, 2) };
}

function finishOf({ material }) {
  if (material?.userData.kidsGalaxyManifestStrokeSurface) return FINISH;
  return material?.userData.kidsGalaxyToy ? FRIEND_FINISH : {};
}

/**
 * Give a planet and its friends the finish of the card until the returned function
 * is called. The surfaces are the ones on the wall, so call it in the same breath.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function wearCardFinish({ mesh, companions }) {
  const surfaces = [mesh, ...mesh.children, ...companions.map(({ object }) => object)].map((one) => {
    const finish = finishOf(one);
    const onTheWall = Object.fromEntries(Object.keys(finish).map((name) => [name, one.material[name]]));
    Object.assign(one.material ?? {}, finish);
    return { material: one.material ?? {}, onTheWall };
  });
  return () => surfaces.forEach(({ material, onTheWall }) => Object.assign(material, onTheWall));
}

/**
 * The faint rim of the card, in the colour of the planet. It is see-through where
 * the air of the wall is not, so it leaves no dark edge on white paper.
 */
export function createCardRim(entity, theme) {
  const colour = entity.bodyColor || entity.drawingManifest?.background_color || '#8ec8ff';
  const rim = new THREE.Mesh(
    new THREE.SphereGeometry(bodyRadiusOf(entity) * 1.08, 32, 24),
    new THREE.ShaderMaterial({
      uniforms: {
        uColor: { value: new THREE.Color(colour) },
        uStrength: { value: isQuietNight(theme) ? 0.26 : 0.58 },
      },
      vertexShader: RIM_VERTEX,
      fragmentShader: RIM_FRAGMENT,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.BackSide,
    }),
  );
  rim.renderOrder = 3;
  rim.userData.kidsGalaxyCardOnly = true;
  return rim;
}
