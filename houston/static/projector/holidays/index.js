/** Every holiday that dresses the wall: its little moon, its sky, its weather and its visitors. */
import * as THREE from 'three';

import { ghosts, halloweenMoon, thanksgivingMoon } from './AutumnScenes.js';
import { ghost, mapleLeafShape } from './AutumnToys.js';
import { Fireworks } from './Fireworks.js';
import { batsPass, butterflies, geesePass } from './FlockToys.js';
import { birthdayMoon, flyingCupid, POT_ON_THE_WALL, saintPatrickMoon, valentineMoon } from './PartyScenes.js';
import { airBalloon, balloons, cloverShape, heartShape, numberLine } from './PartyToys.js';
import { balloonPasses, balloonsRise, ghostPasses, santaPasses } from './Passages.js';
import { greatMoon, northernLights, Rainbow } from './SkyShows.js';
import { easterMoon, hoppingRabbit } from './SpringScenes.js';
import { eggBalloon } from './SpringToys.js';
import { canadaDayMoon, feteNationaleMoon, remembranceMoon } from './SummerScenes.js';
import { lilyOutline } from './SummerToys.js';
import { confettiShape, flutter, petalShape, snowfall } from './Weather.js';
import { christmasMoon, familyDayMoon, newYearMoon } from './WinterScenes.js';

const PARTY = [0xffc93c, 0xff4f6d, 0x4fb8ff, 0x7be36a, 0xb58cff, 0xffffff];
const flat = (shape, smooth = 5) => new THREE.ShapeGeometry(shape, smooth);
const leaves = (kit, tints) => flutter({ ...kit, shape: flat(mapleLeafShape(1)), tints, many: 40, size: 0.62 });
const confetti = (kit) => flutter({ ...kit, shape: confettiShape(), tints: PARTY, many: 70, size: 0.34, speed: 0.9, swing: 1.1 });
const petals = (kit, tints, wish = {}) => flutter({ ...kit, shape: petalShape(), tints, many: 60, size: 0.3, speed: 0.8, ...wish });

/**
 * Every scene is built from `{ clock, material, wings, random, year }`: `wings(beats)` is
 * the material of a flock.
 *
 * `shapes` and `living` are the little moon that greets. `sun` is how much of the light of
 * the galaxy reaches it: less in a scene whose own lamps should shine. The sky, the weather
 * and the passages stay all day, so they must tell which holiday it is without the moon.
 *
 * @type {Record<string, (kit: any) => { shapes: any[], sun?: number, living?: any[], sky?: any[], weather?: any[], passages?: any[] }>}
 */
export const HOLIDAY_SCENERY = Object.freeze({
  christmas: (kit) => ({
    shapes: christmasMoon(),
    sun: 0.42,
    sky: [northernLights(kit.clock)],
    weather: [snowfall({ ...kit, many: 480 })],
    passages: [santaPasses(kit)],
  }),
  'new-year': (kit) => ({
    shapes: newYearMoon(kit.year),
    sun: 0.5,
    weather: [confetti(kit)],
    passages: [new Fireworks({
      ...kit,
      tints: [[0xffc93c, 0xfff0b8], [0xffc93c, 0xffe28a], [0x5fa8ff, 0xe6f0ff], [0xff5c8a, 0xffd0a0], [0xb58cff, 0xffc93c]],
      outline: numberLine(kit.year),
    })],
  }),
  valentine: (kit) => ({
    shapes: valentineMoon(),
    living: [flyingCupid(kit)],
    sun: 0.9,
    weather: [flutter({ ...kit, shape: flat(heartShape(1)), tints: [0xff3b5c, 0xff8fb8, 0xffffff], many: 42, size: 0.46, speed: 0.7 })],
    passages: [balloonPasses(kit, airBalloon({ stripes: [0xff4f7d, 0xffffff], heart: 0xe0263f }))],
  }),
  'family-day': (kit) => ({
    shapes: familyDayMoon(),
    sun: 0.7,
    weather: [snowfall({ ...kit, many: 360 })],
    passages: [
      balloonPasses(kit, airBalloon({ stripes: [0xff8fb8, 0x8fd0ff, 0xffffff], heart: 0xff3b5c })),
      balloonsRise(kit, balloons({ hearts: true, tints: [0xff4f6d, 0xff9cc2, 0xffffff] }), { first: 90 }),
    ],
  }),
  'saint-patrick': (kit) => ({
    shapes: saintPatrickMoon(),
    sun: 0.95,
    weather: [flutter({ ...kit, shape: flat(cloverShape()), tints: [0x7df08a, 0xb4f7a0, 0x58d873], many: 58, size: 0.7, speed: 0.7 })],
    passages: [new Rainbow({ foot: POT_ON_THE_WALL })],
  }),
  easter: (kit) => ({
    shapes: easterMoon(),
    living: [hoppingRabbit(kit), ...butterflies(kit)],
    sun: 1,
    weather: [petals(kit, [0xffb7d2, 0xffd3e4, 0xffffff])],
    passages: [balloonPasses(kit, eggBalloon())],
  }),
  'fete-nationale': (kit) => ({
    shapes: feteNationaleMoon(),
    sun: 0.36,
    passages: [new Fireworks({ ...kit, tints: [[0x3f7dff, 0xffffff], [0xffffff, 0x9cc4ff]], outline: lilyOutline() })],
  }),
  'canada-day': (kit) => ({
    shapes: canadaDayMoon(),
    sun: 0.55,
    weather: [leaves(kit, [0xe0312f, 0xffffff, 0xc92430])],
    passages: [new Fireworks({ ...kit, tints: [[0xff3b36, 0xffffff], [0xffffff, 0xff5a4a]], outline: mapleLeafShape(1) })],
  }),
  thanksgiving: (kit) => ({
    shapes: thanksgivingMoon(),
    sun: 0.8,
    sky: [greatMoon({ at: [21, 13.2, -80], radius: 6, tint: 0xffc46b })],
    weather: [leaves(kit, [0xe8542a, 0xf0a52c, 0xc9302c, 0xe87a24])],
    passages: [geesePass(kit)],
  }),
  halloween: (kit) => ({
    shapes: halloweenMoon(),
    living: ghosts(kit),
    sun: 0.4,
    sky: [greatMoon({ at: [-19, 13.4, -76], radius: 5.6, tint: 0xffe2a0 })],
    passages: [batsPass(kit), ghostPasses(kit, ghost())],
  }),
  // Quiet: a few petals of the poppy, no visitor and no party.
  'remembrance-day': (kit) => ({
    shapes: remembranceMoon(),
    sun: 0.5,
    weather: [petals(kit, [0xc21a28, 0x9c1420, 0xd8202c], { many: 26, size: 0.5, speed: 0.45 })],
  }),
  birthday: (kit) => ({
    shapes: birthdayMoon(),
    sun: 0.75,
    weather: [confetti(kit)],
    passages: [
      balloonPasses(kit, airBalloon({ stripes: [0xff4f6d, 0xffc93c, 0x4fb8ff, 0x7be36a] })),
      balloonsRise(kit, balloons(), { first: 90 }),
    ],
  }),
});
