/**
 * The wall lowers its sharpness by itself when a computer cannot keep up, and
 * only then. A model of a graphics card stands in for the real one: a picture is
 * shown at the next beat of the screen after the card has finished it.
 */
import { PictureRate, SHARPNESS } from './PictureRate.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

/**
 * Run the wall for some minutes.
 * @param {{ beat?: number, cost: (sharpness: number, minute: number) => number, minutes?: number }} room
 */
function room({ beat = 1000 / 60, cost, minutes = 10 }) {
  let [now, sharpness, changes] = [0, 1, 0];
  const lowest = { value: 1 };
  const rate = new PictureRate({
    setSharpness: (value) => {
      sharpness = value;
      lowest.value = Math.min(lowest.value, value);
      changes += 1;
    },
  });
  const shown = [];
  while (now < minutes * 60_000) {
    const took = Math.ceil(cost(sharpness, now / 60_000) / beat - 1e-9) * beat;
    now += took;
    shown.push([now, took]);
    rate.tick(now);
  }
  const late = shown.filter(([at]) => at > now - 60_000);
  const steady = late.filter(([, took]) => took <= 25).length / late.length;
  return { sharpness, changes, steady, lowest: lowest.value };
}
const words = ({ sharpness, changes, steady }) => `sharpness ${sharpness}, ${changes} changes, ${Math.round(steady * 100)} % of pictures on time`;

console.log('\n1. a computer that keeps up is left alone');
let seen = room({ cost: () => 9 });
check('nothing changes', seen.changes === 0 && seen.sharpness === 1, words(seen));
let picture = 0;
seen = room({ cost: () => ((picture += 1) % 40 === 0 ? 30 : 9) });
check('nor for a slow picture now and then', seen.changes === 0, words(seen));
seen = room({ cost: (_sharpness, minute) => (minute > 2 && minute < 2.05 ? 60 : 9) });
check('nor for three slow seconds while a planet arrives', seen.changes === 0, words(seen));

console.log('\n2. a computer that cannot keep up gets fewer pixels, and a steady picture');
seen = room({ cost: (sharpness) => 24 * sharpness ** 2 });
check('24 ms at full sharpness ends steady', seen.steady > 0.95 && seen.sharpness < 1, words(seen));
check('and no softer than it has to be', seen.sharpness === SHARPNESS[1] || 24 * SHARPNESS[SHARPNESS.indexOf(seen.sharpness) - 1] ** 2 > 16.7, words(seen));
seen = room({ cost: (sharpness) => 90 * sharpness ** 2 });
check('it never goes below the softest picture that still looks good', seen.sharpness >= Math.min(...SHARPNESS), words(seen));

console.log('\n3. fewer pixels must help, or they come back');
seen = room({ beat: 1000 / 30, cost: () => 9 });
check('a projector that shows 30 pictures a second keeps its sharpness', seen.sharpness === 1 && seen.changes <= 4, words(seen));
seen = room({ cost: () => 40 });
check('so does a computer that is slow for another reason', seen.sharpness === 1 && seen.changes <= 4, words(seen));

console.log('\n4. sharpness comes back when the computer has cooled down');
seen = room({ minutes: 60, cost: (sharpness, minute) => (minute < 10 ? 24 : 8) * sharpness ** 2 });
check('full sharpness after a warm spell', seen.sharpness === 1 && seen.lowest < 1, words(seen));
seen = room({ minutes: 240, cost: (sharpness) => 24 * sharpness ** 2 });
check('a slow computer is not tried again all day long', seen.changes < 16 && seen.steady > 0.95, words(seen));
seen = room({ minutes: 60, cost: (sharpness, minute) => (minute < 20 ? 10 : 30) * sharpness ** 2 });
check('a laptop that gets warm later on is helped then', seen.steady > 0.95 && seen.sharpness < 1, words(seen));

console.log('\n5. a wall that was not looking is not a slow wall');
const gaps = [];
const rate = new PictureRate({ setSharpness: (value) => gaps.push(value) });
for (let now = 0, step = 0; now < 120_000; step += 1) {
  now += step % 100 === 99 ? 2000 : 1000 / 60;
  rate.tick(now);
}
check('long pauses do not count', gaps.length === 0, `${gaps.length} changes`);

if (failures) {
  console.log(`\n${failures} picture rate check(s) failed`);
  process.exit(1);
}
console.log('\nPicture rate checks passed');
