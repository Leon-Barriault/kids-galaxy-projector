/**
 * At Christmas, firs with snow and lights grow round the mountains of a planet.
 *
 * All trees of a planet are one shape, drawn in one go. The mountains that the child chose
 * stay as they are.
 */
import * as THREE from 'three';

import { toyInSpace } from './FriendShapes.js';
import { join, put, seeded, UP, withDetail } from './holidays/ToyKit.js';
import { firTree } from './holidays/WinterToys.js';

/** The middle of the ground, and how small a tree is there: it is built four high. */
const [GROUND, SIZE] = [1.03, 0.09];
const TURN = Math.PI * 2;

/** The trees stand round the foot of a mountain, each one upright on the planet. */
function treesRound({ direction, width, depth, seed }) {
  const random = seeded(seed % 100_000);
  const aside = new THREE.Vector3(direction.y, direction.z, direction.x).cross(direction).normalize();
  const ahead = new THREE.Vector3().crossVectors(direction, aside);
  const many = 2 + Math.floor(random() * 2);
  return Array.from({ length: many }, (_, index) => {
    const angle = ((index + random() * 0.7) / many) * TURN;
    const foot = new THREE.Vector3().copy(direction)
      .addScaledVector(aside, Math.cos(angle) * (width * 0.5 + 0.05))
      .addScaledVector(ahead, Math.sin(angle) * (depth * 0.5 + 0.05))
      .normalize();
    const size = SIZE * (0.7 + random() * 0.6);
    return put(firTree({ lights: 8, lamp: 0.05, star: true, snow: 0.3, seed: index + 1 }), new THREE.Matrix4().compose(
      foot.clone().multiplyScalar(GROUND),
      new THREE.Quaternion().setFromUnitVectors(UP, foot),
      new THREE.Vector3(size * 1.3, size, size * 1.3),
    ));
  }).flat();
}

/** @param {import('./PlanetEntity.js').PlanetEntity} entity a planet with mountains */
export function christmasGrove(entity) {
  const shape = withDetail(0.5, () => join(entity.mountainDefinitions().flatMap(treesRound)));
  const grove = toyInSpace(shape, entity.scene.renderer);
  grove.userData.kidsGalaxyChristmasGrove = true;
  return grove;
}
