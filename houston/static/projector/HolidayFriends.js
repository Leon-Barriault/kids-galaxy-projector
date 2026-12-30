/**
 * Who flies in the place of a friend on a holiday.
 *
 * A child chose an astronaut or a satellite. On some holidays somebody else takes its
 * place, on the same way round the planet. When the holiday is over, the friend is back.
 */
import { toyFriend } from './FriendShapes.js';
import { pumpkin } from './holidays/AutumnToys.js';
import { cupid, wingedHeart } from './holidays/Cupid.js';
import { flyingLeprechaun } from './holidays/Leprechaun.js';
import { potOfGold } from './holidays/PartyToys.js';
import { flyingSanta } from './holidays/Santa.js';
import { egg, EGGS, rabbitOnACarrot } from './holidays/SpringToys.js';
import { gift } from './holidays/WinterToys.js';
import { witch } from './holidays/Witch.js';
import { enableShadows } from './PlanetShadows.js';

const GIFTS = Object.freeze([
  { paper: 0xd8343f, ribbon: 0xffd34d }, { paper: 0x2f8f5b, ribbon: 0xffffff }, { paper: 0x3a6fd8, ribbon: 0xffe08a }, { paper: 0x8d52c9, ribbon: 0x9af0ff },
]);

/** Always the same toy. */
const one = (name, toy, where, afar) => ({
  name,
  create: ({ renderer }) => toyFriend(name, toy, where, renderer, afar),
});

/** Not every child finds the same one. */
const oneOf = (name, looks, toy, where, afar) => ({
  name,
  create: ({ renderer, seed }) => {
    const look = seed % looks.length;
    return toyFriend(`${name} ${look + 1}`, () => toy(looks[look]), where, renderer, afar);
  },
});

/** @type {Record<string, Record<string, { name: string, create: (planet: { renderer: any, seed: number }) => any }>>} */
export const HOLIDAY_FRIENDS = Object.freeze({
  valentine: {
    astronaut: one('cupid', cupid, { at: [0, -0.3, 0], size: 0.27 }),
    satellite: one('winged-heart', wingedHeart, { size: 0.36 }, 0.5),
  },
  'saint-patrick': {
    astronaut: one('leprechaun', flyingLeprechaun, { at: [0, -0.3, 0], size: 0.25 }),
    satellite: one('pot-of-gold', () => potOfGold({ spilled: false }), { at: [0, -0.26, 0], size: 0.4 }),
  },
  easter: {
    astronaut: one('bunny', rabbitOnACarrot, { at: [0.05, -0.15, 0], size: 0.24 }),
    satellite: oneOf('egg', EGGS, (paint) => egg({ ...paint, radius: 0.23, across: 48 }), { at: [0, -0.29, 0] }, 0.7),
  },
  halloween: {
    astronaut: one('witch', witch, { at: [0, -0.2, 0], size: 0.23 }),
    satellite: one('pumpkin', () => pumpkin({ radius: 0.32, face: 'happy' }), { at: [0, -0.22, 0] }),
  },
  christmas: {
    astronaut: one('santa', flyingSanta, { at: [0, -0.29, 0], size: 0.23 }),
    satellite: oneOf('gift', GIFTS, (paper) => gift({ ...paper, wide: 0.5, high: 0.42 }), { at: [0, -0.26, 0] }),
  },
});

/** Bring the friends that belong to the holiday, or the ones the child chose. */
export function dressFriends(entity, theme) {
  entity.companions.forEach((record, index) => {
    const { name, create } = HOLIDAY_FRIENDS[theme]?.[record.type] ?? { name: '', create: null };
    const before = record.object;
    if ((before.userData.kidsGalaxyHolidayFriend ?? '') === name) return;
    const next = create
      ? create({ renderer: entity.scene.renderer, seed: entity.animator.hashId(`${entity.id}-friend-${index}`) })
      : entity.createCompanion(record.type);
    next.userData.kidsGalaxyHolidayFriend = name;
    next.visible = before.visible;
    enableShadows(next);
    entity.disposeObject(before);
    entity.scene.add(next);
    record.object = next;
  });
}
