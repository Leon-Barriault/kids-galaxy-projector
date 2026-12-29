/**
 * Holiday recipes stay complete: every seasonal theme names a signature,
 * the kinds that signature needs, and a sky that is not the everyday one.
 */
import { HOLIDAY_SCENES, holidaySceneFor } from './HolidayRegistry.js';
import { THEME_NAMES } from './ThemeRegistry.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

const HOLIDAYS = [
  'halloween',
  'easter',
  'christmas',
  'remembrance-day',
  'canada-day',
  'fete-nationale',
  'thanksgiving',
  'new-year',
  'family-day',
];

console.log('\nHoliday registry');
check('every theme has a recipe', THEME_NAMES.every((theme) => theme in HOLIDAY_SCENES));
check('everyday sky has no holiday signature', holidaySceneFor('default').signature === '');
check('night sky has no holiday signature', holidaySceneFor('night-sky').signature === '');

for (const theme of HOLIDAYS) {
  const recipe = holidaySceneFor(theme);
  check(`${theme}: has a signature`, Boolean(recipe.signature));
  check(`${theme}: signature is one of its kinds`, recipe.kinds.includes(recipe.signature));
  check(`${theme}: decorations cover every kind`, recipe.kinds.every((kind) =>
    recipe.decorations.some((entry) => entry.kind === kind)));
  check(`${theme}: sky veils are named`, Boolean(recipe.sky?.tintA && recipe.sky?.tintB));
  check(`${theme}: arrival shape is named`, Boolean(recipe.arrivalShape));
}

check(
  'Easter is the richest holiday',
  holidaySceneFor('easter').decorations.length >= holidaySceneFor('christmas').decorations.length,
);
check(
  'Easter and Christmas do not share a signature',
  holidaySceneFor('easter').signature !== holidaySceneFor('christmas').signature,
);
check(
  'Easter sky is a pastel spring mix',
  holidaySceneFor('easter').sky.pastel === true
    && holidaySceneFor('easter').sky.tintC
    && holidaySceneFor('easter').sky.tintD
    && holidaySceneFor('easter').sky.tintE,
);
check(
  'other holidays keep their two-veil sky',
  ['halloween', 'christmas', 'new-year', 'family-day'].every(
    (theme) => holidaySceneFor(theme).sky.pastel !== true,
  ),
);
check(
  'Remembrance Day stays quiet',
  holidaySceneFor('remembrance-day').particleMotion === 'still'
    && holidaySceneFor('remembrance-day').kinds.length === 1,
);

if (failures) {
  console.error(`\n${failures} holiday registry check(s) failed.`);
  process.exit(1);
}
console.log('\nHoliday registry checks passed.');
