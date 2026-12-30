/** The crew: the astronauts that fly round the planets. */
import { toyFriend } from './FriendShapes.js';
import { goldenVisor } from './GoldenVisor.js';
import { put } from './holidays/ToyKit.js';
import { spaceSuit } from './SpaceSuit.js';

const [WHITE, ORANGE] = [0xb4b9c4, 0xd4581a];
const [LEFT, RIGHT] = [[-0.265, 0.37, 0], [0.265, 0.37, 0]];
const [LEFT_HIP, RIGHT_HIP] = [[-0.105, -0.2, 0], [0.105, -0.2, 0]];

/** @type {readonly { look: { tint: number, trim: number }, pose: any, lean: number[] }[]} */
export const CREW = Object.freeze([
  {
    // Waves to the children.
    look: { tint: WHITE, trim: 0xd8343f },
    lean: [0, 0, 0.04],
    pose: {
      waves: true,
      onRope: true,
      arms: [[LEFT, [-0.47, 0.2, 0.1], [-0.5, 0.12, 0.38]], [RIGHT, [0.5, 0.3, 0.1], [0.6, 0.6, 0.16]]],
      legs: [[LEFT_HIP, [-0.15, -0.52, 0.15], [-0.17, -0.82, -0.03]], [RIGHT_HIP, [0.17, -0.5, 0.2], [0.2, -0.76, -0.04]]],
      toes: [0.55, 0.75],
    },
  },
  {
    // Drifts as people do in space, with bent arms and knees.
    look: { tint: WHITE, trim: 0x2f6fd6 },
    lean: [-0.14, 0, -0.1],
    pose: {
      onRope: true,
      arms: [[LEFT, [-0.5, 0.25, 0.12], [-0.54, 0.4, 0.37]], [RIGHT, [0.52, 0.24, 0.08], [0.6, 0.26, 0.36]]],
      legs: [[LEFT_HIP, [-0.17, -0.44, 0.25], [-0.2, -0.74, 0.12]], [RIGHT_HIP, [0.16, -0.49, 0.19], [0.19, -0.79, 0]]],
      toes: [0.6, 0.7],
    },
  },
  {
    // Flies on the small jets of the backpack.
    look: { tint: ORANGE, trim: 0xb4b9c4 },
    lean: [0.42, 0, -0.16],
    pose: {
      arms: [[LEFT, [-0.47, 0.13, 0], [-0.56, -0.14, 0.06]], [RIGHT, [0.43, 0.6, 0.1], [0.46, 0.88, 0.2]]],
      legs: [[LEFT_HIP, [-0.13, -0.54, 0.02], [-0.15, -0.84, -0.14]], [RIGHT_HIP, [0.14, -0.5, 0.13], [0.16, -0.79, -0.08]]],
      toes: [0.95, 0.85],
    },
  },
]);

/** `?astronaut=2` shows the second one beside every planet. */
function wished() {
  if (typeof window === 'undefined' || !window.location) return 0;
  return Number(new URLSearchParams(window.location.search).get('astronaut')) || 0;
}

/** @param {number} member @param {any} renderer */
export function crewMember(member, renderer) {
  const { look, pose, lean } = CREW[member];
  const friend = toyFriend(`astronaut ${member + 1}`, () => put(spaceSuit(look, pose), { turn: lean }), { size: 0.4 }, renderer);
  const visor = goldenVisor();
  visor.rotation.set(lean[0], lean[1], lean[2]);
  visor.scale.setScalar(0.4);
  friend.add(visor);
  return friend;
}

/**
 * The astronaut of a planet: the same one after every start.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function createAstronaut(entity) {
  const place = (wished() || (entity.animator.hashId(`${entity.id}-crew`) % CREW.length) + 1) - 1;
  return crewMember(place % CREW.length, entity.scene.renderer);
}
