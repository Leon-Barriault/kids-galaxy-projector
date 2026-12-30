/**
 * Holiday recipes stay complete: every holiday has a scene, the colours of its sky, the
 * shape of its welcome, and a name on the wall in both languages.
 */
import { HolidayName } from './HolidayName.js';
import { HOLIDAY_SCENES, holidaySceneFor } from './HolidayRegistry.js';
import { HOLIDAY_SCENERY } from './holidays/index.js';
import { holidayName } from './messages.js';
import { THEME_NAMES } from './ThemeRegistry.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

const NOT_A_HOLIDAY = ['default', 'night-sky'];
const HOLIDAYS = THEME_NAMES.filter((theme) => !NOT_A_HOLIDAY.includes(theme));
const SKY_COLOURS = ['base', 'deep', 'warm', 'cool', 'tintA', 'tintB'];

console.log('\nHoliday registry');
check('every theme has a recipe', THEME_NAMES.every((theme) => theme in HOLIDAY_SCENES));
check('twelve holidays', HOLIDAYS.length === 12, HOLIDAYS.join(', '));
check('every holiday has a scene, and nothing else has one',
  JSON.stringify([...HOLIDAYS].sort()) === JSON.stringify(Object.keys(HOLIDAY_SCENERY).sort()));
for (const theme of NOT_A_HOLIDAY) check(`${theme}: no sky of its own`, holidaySceneFor(theme).sky === null);

for (const theme of HOLIDAYS) {
  const { sky, arrivalShape } = holidaySceneFor(theme);
  check(`${theme}: every colour of the sky is named`, SKY_COLOURS.every((name) => Number.isInteger(sky[name])));
  check(`${theme}: the veils stay thin`, sky.season.length === 2 && sky.season.every((share) => share > 0 && share <= 0.2));
  check(`${theme}: arrival shape is named`, Boolean(arrivalShape));
}
const skies = HOLIDAYS.map((theme) => holidaySceneFor(theme).sky.base);
check('no two holidays have the same sky', new Set(skies).size === HOLIDAYS.length);
check('Remembrance Day stays quiet', holidaySceneFor('remembrance-day').particleMotion === 'still');

console.log('\nThe name of the holiday on the wall');
for (const language of ['en', 'fr']) {
  const names = HOLIDAYS.map((theme) => holidayName(language, theme));
  check(`every holiday has its own name in ${language}`, names.every(Boolean) && new Set(names).size === HOLIDAYS.length, names.join(', '));
}
check('other skies have no name', NOT_A_HOLIDAY.every((theme) => holidayName('en', theme) === ''));

let presses = 0;
const button = new (class extends EventTarget { hidden = true; textContent = ''; title = ''; })();
const label = new HolidayName({ button: /** @type {any} */ (button), onPress: () => { presses += 1; } });
label.applyBehavior({ theme: 'canada-day', projector_language: 'fr' });
check('shows the name in the language of the wall', !button.hidden && button.textContent === 'Fête du Canada' && button.title === 'Revoir la petite lune');
button.dispatchEvent(new Event('click'));
check('a click asks for the little moon', presses === 1);
label.applyBehavior({ theme: 'canada-day', projector_language: 'fr', ambient_effects: false });
check('no name on a wall without scenery', button.hidden);
label.applyBehavior({ theme: 'default', projector_language: 'en' });
check('no name on an everyday wall', button.hidden && button.textContent === '');

if (failures) {
  console.error(`\n${failures} holiday registry check(s) failed.`);
  process.exit(1);
}
console.log('\nHoliday registry checks passed.');
