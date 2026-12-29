/**
 * Holiday character that sits on top of the existing seasonal look.
 *
 * ThemeRegistry still owns light, particles, belt mixes and arrival colours.
 * This registry names the extra sky veils, floating decorations, ambient motion
 * and arrival shapes that make each holiday readable on the wall even when the
 * asteroid belt and fly-bys are off.
 */

const NONE = Object.freeze({
  signature: '',
  kinds: Object.freeze([]),
  decorations: Object.freeze([]),
  sky: null,
  particleMotion: 'drift',
  arrivalShape: 'dot',
});

function recipe(fields) {
  return Object.freeze({
    ...fields,
    kinds: Object.freeze(fields.kinds),
    decorations: Object.freeze(fields.decorations.map((entry) => Object.freeze(entry))),
    sky: fields.sky ? Object.freeze(fields.sky) : null,
  });
}

export const HOLIDAY_SCENES = Object.freeze({
  default: NONE,
  'night-sky': NONE,
  easter: recipe({
    signature: 'egg',
    kinds: ['egg', 'bunny', 'chick', 'flower', 'petal'],
    decorations: [
      { kind: 'egg', count: 14, scale: 1.7, motion: 'float', band: 'halo' },
      { kind: 'bunny', count: 5, scale: 2.3, motion: 'hop', band: 'near' },
      { kind: 'chick', count: 6, scale: 1.9, motion: 'bob', band: 'near' },
      { kind: 'flower', count: 10, scale: 1.35, motion: 'sway', band: 'halo' },
      { kind: 'petal', count: 28, scale: 0.85, motion: 'drift', band: 'sky' },
    ],
    sky: {
      tintA: 0xb7efc8,
      tintB: 0xffe7a3,
      tintC: 0xffc1dc,
      tintD: 0xd4c4f5,
      tintE: 0xa8dcff,
      season: [0.15, 0.13],
      pastel: true,
    },
    particleMotion: 'drift',
    arrivalShape: 'egg',
  }),
  halloween: recipe({
    signature: 'pumpkin',
    kinds: ['pumpkin', 'jack-o-lantern', 'bat', 'ghost'],
    decorations: [
      { kind: 'pumpkin', count: 10, scale: 1.7, motion: 'float', band: 'halo' },
      { kind: 'jack-o-lantern', count: 6, scale: 1.85, motion: 'bob', band: 'near' },
      { kind: 'bat', count: 8, scale: 2.0, motion: 'swoop', band: 'sky' },
      { kind: 'ghost', count: 5, scale: 1.8, motion: 'drift', band: 'halo' },
    ],
    sky: { tintA: 0xff8a2b, tintB: 0xa66cff, season: [0.15, 0.12] },
    particleMotion: 'swirl',
    arrivalShape: 'diamond',
  }),
  christmas: recipe({
    signature: 'ornament',
    kinds: ['ornament', 'snowflake', 'gift', 'candy'],
    decorations: [
      { kind: 'ornament', count: 12, scale: 1.55, motion: 'sway', band: 'halo' },
      { kind: 'snowflake', count: 22, scale: 1.15, motion: 'fall', band: 'sky' },
      { kind: 'gift', count: 6, scale: 1.45, motion: 'float', band: 'near' },
      { kind: 'candy', count: 8, scale: 1.25, motion: 'float', band: 'halo' },
    ],
    sky: { tintA: 0x63df84, tintB: 0xff4f4f, season: [0.13, 0.1] },
    particleMotion: 'fall',
    arrivalShape: 'snow',
  }),
  'new-year': recipe({
    signature: 'gold-orb',
    kinds: ['gold-orb', 'silver-orb', 'spark'],
    decorations: [
      { kind: 'gold-orb', count: 10, scale: 1.45, motion: 'float', band: 'halo' },
      { kind: 'silver-orb', count: 10, scale: 1.4, motion: 'float', band: 'halo' },
      { kind: 'spark', count: 18, scale: 0.95, motion: 'rise', band: 'sky' },
    ],
    sky: { tintA: 0xffd76a, tintB: 0xfff1b0, season: [0.2, 0.14] },
    particleMotion: 'rise',
    arrivalShape: 'star',
  }),
  'remembrance-day': recipe({
    signature: 'poppy',
    kinds: ['poppy'],
    decorations: [
      { kind: 'poppy', count: 12, scale: 2.15, motion: 'drift', band: 'halo' },
    ],
    sky: { tintA: 0xb51f2e, tintB: 0x8d1724, season: [0.07, 0.05] },
    particleMotion: 'still',
    arrivalShape: 'dot',
  }),
  'fete-nationale': recipe({
    signature: 'fleur-de-lis',
    kinds: ['fleur-de-lis', 'ribbon'],
    decorations: [
      { kind: 'fleur-de-lis', count: 12, scale: 2.2, motion: 'sway', band: 'halo' },
      { kind: 'ribbon', count: 10, scale: 1.25, motion: 'drift', band: 'sky' },
    ],
    sky: { tintA: 0x2f72d8, tintB: 0xffffff, season: [0.15, 0.1] },
    particleMotion: 'swirl',
    arrivalShape: 'fleur',
  }),
  'canada-day': recipe({
    signature: 'maple-leaf',
    kinds: ['maple-leaf', 'ribbon'],
    decorations: [
      { kind: 'maple-leaf', count: 16, scale: 1.6, motion: 'drift', band: 'halo' },
      { kind: 'ribbon', count: 8, scale: 1.2, motion: 'sway', band: 'sky' },
    ],
    sky: { tintA: 0xff3131, tintB: 0xffffff, season: [0.15, 0.1] },
    particleMotion: 'drift',
    arrivalShape: 'leaf',
  }),
  thanksgiving: recipe({
    signature: 'maple-leaf',
    kinds: ['maple-leaf', 'pumpkin', 'wheat'],
    decorations: [
      { kind: 'maple-leaf', count: 14, scale: 1.55, motion: 'fall', band: 'sky' },
      { kind: 'pumpkin', count: 8, scale: 1.65, motion: 'float', band: 'halo' },
      { kind: 'wheat', count: 8, scale: 1.7, motion: 'sway', band: 'near' },
    ],
    sky: { tintA: 0xe87924, tintB: 0xd9a441, season: [0.15, 0.12] },
    particleMotion: 'fall',
    arrivalShape: 'leaf',
  }),
  'family-day': recipe({
    signature: 'heart',
    kinds: ['heart', 'snowflake'],
    decorations: [
      { kind: 'heart', count: 12, scale: 1.5, motion: 'float', band: 'halo' },
      { kind: 'snowflake', count: 16, scale: 1.05, motion: 'fall', band: 'sky' },
    ],
    sky: { tintA: 0xffabc8, tintB: 0xaedcff, season: [0.16, 0.12] },
    particleMotion: 'drift',
    arrivalShape: 'heart',
  }),
});

export function holidaySceneFor(theme) {
  return HOLIDAY_SCENES[theme] || NONE;
}

export function holidaySkyFor(theme) {
  return holidaySceneFor(theme).sky;
}
