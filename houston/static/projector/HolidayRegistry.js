/**
 * The colours of the sky on each holiday, how its star dust moves, and the shape of its
 * welcome.
 *
 * ThemeRegistry owns the light, the star dust and the belt. holidays/index.js builds the
 * little moon, the weather and the visitors.
 */

const NONE = Object.freeze({
  sky: null,
  particleMotion: 'drift',
  arrivalShape: 'dot',
});

/**
 * @typedef {object} HolidaySky
 * @property {number} base the dark between the stars
 * @property {number} deep the breath of colour along the Milky Way
 * @property {number} warm the old stars in the middle of the Milky Way
 * @property {number} cool the young stars around them
 * @property {number} tintA the first wide veil
 * @property {number} tintB the second wide veil
 * @property {number[]} season how strong the two veils are
 */

/** @param {{ sky: HolidaySky, particleMotion?: string, arrivalShape: string }} fields */
function holiday({ sky, particleMotion = 'drift', arrivalShape }) {
  return Object.freeze({ sky: Object.freeze(sky), particleMotion, arrivalShape });
}

export const HOLIDAY_SCENES = Object.freeze({
  default: NONE,
  'night-sky': NONE,
  'new-year': holiday({
    sky: { base: 0x0b1234, deep: 0x263a7c, warm: 0xffe2a6, cool: 0x7f9cff, tintA: 0x6a4fd0, tintB: 0xb98a3a, season: [0.09, 0.05] },
    particleMotion: 'rise',
    arrivalShape: 'star',
  }),
  valentine: holiday({
    sky: { base: 0x2c0e30, deep: 0x7a2a62, warm: 0xffb0cc, cool: 0xc07aff, tintA: 0xff5c94, tintB: 0x8a4fd0, season: [0.11, 0.09] },
    arrivalShape: 'heart',
  }),
  'family-day': holiday({
    sky: { base: 0x151a44, deep: 0x3d4a9c, warm: 0xffc4dc, cool: 0x8fb4ff, tintA: 0xff8fb8, tintB: 0x5fa0ff, season: [0.09, 0.1] },
    arrivalShape: 'heart',
  }),
  'saint-patrick': holiday({
    sky: { base: 0x08331f, deep: 0x1f8a4c, warm: 0xf4f5a8, cool: 0x86f0a4, tintA: 0x4fd070, tintB: 0x2fa87c, season: [0.11, 0.1] },
    arrivalShape: 'clover',
  }),
  easter: holiday({
    sky: { base: 0x1b4a72, deep: 0x3a8fc4, warm: 0xffb4d2, cool: 0x86dcff, tintA: 0xff9ec6, tintB: 0x6fd8e4, season: [0.15, 0.13] },
    arrivalShape: 'egg',
  }),
  'fete-nationale': holiday({
    sky: { base: 0x081748, deep: 0x2052b4, warm: 0xdce8ff, cool: 0x6f9cff, tintA: 0x2f72d8, tintB: 0x9cc4ff, season: [0.12, 0.06] },
    particleMotion: 'rise',
    arrivalShape: 'fleur',
  }),
  'canada-day': holiday({
    sky: { base: 0x1c0c2a, deep: 0x6e2242, warm: 0xffd0c8, cool: 0xb09cff, tintA: 0xd8303c, tintB: 0x5a4fc0, season: [0.1, 0.08] },
    arrivalShape: 'leaf',
  }),
  thanksgiving: holiday({
    sky: { base: 0x1b1434, deep: 0x4f2e54, warm: 0xffb27a, cool: 0xc98aa0, tintA: 0xe0702e, tintB: 0x8a3f6a, season: [0.09, 0.09] },
    particleMotion: 'fall',
    arrivalShape: 'leaf',
  }),
  halloween: holiday({
    sky: { base: 0x150b34, deep: 0x362272, warm: 0xffb27a, cool: 0x8a6cff, tintA: 0x7a3fd0, tintB: 0xc9502e, season: [0.1, 0.05] },
    particleMotion: 'swirl',
    arrivalShape: 'diamond',
  }),
  'remembrance-day': holiday({
    sky: { base: 0x060c1e, deep: 0x1c2e52, warm: 0xb8b0b8, cool: 0x6a7fa8, tintA: 0x7a1f2e, tintB: 0x2a3a6a, season: [0.05, 0.05] },
    particleMotion: 'still',
    arrivalShape: 'dot',
  }),
  christmas: holiday({
    sky: { base: 0x07112e, deep: 0x123066, warm: 0xbfd6ff, cool: 0x5f8cff, tintA: 0x1d7f86, tintB: 0x3f3fb0, season: [0.07, 0.07] },
    particleMotion: 'fall',
    arrivalShape: 'snow',
  }),
  birthday: holiday({
    sky: { base: 0x141a52, deep: 0x3d46b8, warm: 0xffd8a0, cool: 0x8fa8ff, tintA: 0xff6fa8, tintB: 0x4fc0ff, season: [0.1, 0.1] },
    particleMotion: 'rise',
    arrivalShape: 'star',
  }),
});

export function holidaySceneFor(theme) {
  return HOLIDAY_SCENES[theme] || NONE;
}

export function holidaySkyFor(theme) {
  return holidaySceneFor(theme).sky;
}
