/**
 * Calm-sky speed, reduced motion, and the clean-wall HUD toggle.
 */
import { effectiveFriendSpeed, effectivePlanetSpeed, wallPrefersCalmMotion } from './MotionPolicy.js';
import { applyCleanWall } from './WallPresentation.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

console.log('\n1. calm sky and reduced motion slow the wall');
check(
  'normal speed stays at the manager value when calm sky is off',
  effectivePlanetSpeed({ planet_speed: 1.5, calm_mode: false }, false) === 1.5,
);
check('a moon circles its planet in the calm sky too', effectiveFriendSpeed({ calm_mode: true }, false) === 0.8);
check('friends are never slower than the planets', effectiveFriendSpeed({ planet_speed: 1.5, calm_mode: false }, false) === 1.5);
check('friends stay quiet on Remembrance Day', effectiveFriendSpeed({ calm_mode: true, theme: 'remembrance-day' }, false) === 0.25);
check('friends respect a computer that asks for less motion', effectiveFriendSpeed({ calm_mode: false }, true) === 0.25);
check('calm mode caps speed at 0.25', effectivePlanetSpeed({ planet_speed: 1.5, calm_mode: true }, false) === 0.25);
check(
  'missing calm_mode uses the calm-sky default',
  effectivePlanetSpeed({ planet_speed: 1.5 }, false) === 0.25,
);
check(
  'prefers-reduced-motion caps speed even when calm mode is off',
  effectivePlanetSpeed({ planet_speed: 1.2, calm_mode: false }, true) === 0.25,
);
check('calm mode is reported for camera damping', wallPrefersCalmMotion({ calm_mode: true }, false) === true);
check('missing calm_mode is treated as calm', wallPrefersCalmMotion({}, false) === true);
check('reduced motion is reported even without calm mode', wallPrefersCalmMotion({ calm_mode: false }, true) === true);

console.log('\n2. clean wall hides HUD nodes');
const hidden = [];
const root = {
  body: {
    classList: {
      toggle(name, enabled) {
        hidden.push([name, enabled]);
      },
    },
  },
  querySelector(selector) {
    return {
      selector,
      hidden: false,
    };
  },
};
applyCleanWall(true, root);
check('clean wall marks the page', hidden.some(([name, enabled]) => name === 'clean-wall' && enabled === true));

if (failures) {
  console.log(`\n${failures} wall presentation check(s) failed`);
  process.exit(1);
}
console.log('\nWall presentation checks passed');
