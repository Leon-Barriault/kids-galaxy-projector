/**
 * The wall stays right for a whole day without anyone touching it.
 *
 * Names disappear when the manager clears them, a theme changes at midnight, a
 * dropped event is caught later, and the screen does not go to sleep.
 */
import { PlanetLoader, RECHECK_INTERVAL_MS, RETRY_PICTURE_MS } from './PlanetLoader.js';
import { ScreenWakeLock } from './ScreenWakeLock.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};
const settled = () => new Promise((resolve) => setImmediate(resolve));

let clock = 100;
const planet = (id, name, file = name, timestamp = (clock += 1)) => ({
  id,
  name,
  timestamp,
  url: `/uploads/${id}_${file}.png`,
  drawing_manifest_url: `/uploads/${id}_${file}.drawing.json`,
});
let sky = [planet('a', 'Léo'), planet('b', 'Zoé')].reverse();
let galleryRequests = 0;
/** Set to a list to hold every answer back until the check lets it go. */
let answersOnTheirWay = null;
globalThis.fetch = (url) => {
  if (!String(url).startsWith('/api/planets')) return new Promise(() => {});
  galleryRequests += 1;
  const planets = sky;
  const answer = { ok: true, headers: { get: () => null }, json: async () => ({ planets }) };
  if (!answersOnTheirWay) return Promise.resolve(answer);
  return new Promise((resolve) => answersOnTheirWay.push(() => resolve(answer)));
};

const intervals = new Map();
globalThis.setInterval = (callback, ms) => {
  const handle = Symbol(ms);
  intervals.set(handle, { callback, ms });
  return handle;
};
globalThis.clearInterval = (handle) => intervals.delete(handle);
const running = () => Array.from(intervals.values(), ({ ms }) => ms);

const stream = {};
globalThis.EventSource = class {
  addEventListener(type, handler) {
    stream[type] = handler;
  }
  removeEventListener() {}
  close() {}
};

const shown = [];
let celebrations = 0;
let missingPictures = 0;
let behaviorRefreshes = 0;
const loader = new PlanetLoader({
  scene: {},
  animator: {},
  celebration: {
    displayName: (payload) => payload.name || 'New planet',
    setPlanetName: (name) => shown.push(name),
    resetWaiting: () => shown.push('waiting'),
    textureLoadFailed: () => (missingPictures += 1, shown.push('on its way')),
    show: () => (celebrations += 1),
  },
  gallerySize: 20,
  behaviorController: { refresh: async () => (behaviorRefreshes += 1), handleEvent() {} },
});

console.log('\n1. names leave the wall when the manager clears them');
await loader.bootstrap();
check('the newest planet is named', shown.at(-1) === 'Zoé', shown.at(-1));
stream.heartbeat();
await settled();
sky = sky.map(({ id, timestamp }) => planet(id, '', 'Planet', timestamp));
stream.planet({ data: JSON.stringify({ has_planet: false, names_cleared: true }) });
await settled();
check('the name is gone', shown.at(-1) === 'New planet', shown.at(-1));
check('both planets are still in the sky', Array.from(loader.kidPlanets.keys()).join() === 'a,b');
check('nothing is celebrated again', celebrations === 0);
loader.setPlanetRendering('front-view');
check(
  'a later rebuild asks for the drawings under their new address',
  Array.from(loader.kidPlanets.values()).every(({ sourcePayload }) =>
    sourcePayload.drawing_manifest_url.includes('_Planet.'),
  ),
);

console.log('\n2. a healthy wall still looks again now and then');
check('it looks again every few minutes', running().join() === String(RECHECK_INTERVAL_MS), running().join());
check('which is often enough for a theme at midnight', RECHECK_INTERVAL_MS <= 5 * 60 * 1000);
const [before, refreshesBefore] = [galleryRequests, behaviorRefreshes];
sky = [planet('c', 'Missed'), ...sky];
intervals.values().next().value.callback();
await settled();
check('it asks for the planets', galleryRequests === before + 1);
check('it asks for the theme', behaviorRefreshes === refreshesBefore + 1);
check('a planet whose event was lost arrives', loader.kidPlanets.has('c'));
check('and is welcomed like any other', celebrations === 1, `${celebrations}`);
stream.planet({ data: JSON.stringify({ has_planet: false, id: 'b', removed: true }) });
sky = [sky[0], sky[2], planet('old', 'Yesterday', 'Yesterday', 5)];
intervals.values().next().value.callback();
await settled();
check('an older planet takes the place of a removed one', loader.kidPlanets.has('old'));
check('but it is not announced as new', celebrations === 1, `${celebrations}`);

console.log('\n3. a planet takes its name with it');
sky = [planet('e', 'Vega'), planet('d', 'Nova'), sky[1]].sort((left, right) => right.timestamp - left.timestamp);
intervals.values().next().value.callback();
await settled();
stream.planet({ data: JSON.stringify({ has_planet: false, id: sky[1].id, removed: true }) });
check('the newest planet keeps its name when another one leaves', loader.kidPlanets.has(sky[0].id));
const [left, newest] = [shown.length, sky[0]];
stream.planet({ data: JSON.stringify({ has_planet: false, id: newest.id, removed: true }) });
check(
  'when the newest one leaves, the wall names the next',
  shown.length > left && shown.at(-1) === 'New planet',
  shown.at(-1),
);
Array.from(loader.kidPlanets.keys()).forEach((id) =>
  stream.planet({ data: JSON.stringify({ has_planet: false, id, removed: true }) }),
);
check('without planets it waits for one', shown.at(-1) === 'waiting', shown.at(-1));

console.log('\n4. an old answer does not undo what just happened');
sky = [planet('g', 'Mia'), planet('h', 'Tom')].reverse();
intervals.values().next().value.callback();
await settled();
answersOnTheirWay = [];
intervals.values().next().value.callback();
const launched = planet('i', 'Lou');
sky = [launched, sky[1]];
stream.planet({ data: JSON.stringify({ ...launched, has_planet: true }) });
stream.planet({ data: JSON.stringify({ has_planet: false, id: 'h', removed: true }) });
while (answersOnTheirWay.length) {
  answersOnTheirWay.shift()();
  await settled();
}
answersOnTheirWay = null;
check('a planet launched while the wall was asking stays', loader.kidPlanets.has('i'));
check('a planet removed while the wall was asking stays away', !loader.kidPlanets.has('h'));
check('the wall names the planet that was just launched', loader.kidPlanets.has('g') && shown.at(-1) === 'Lou', shown.at(-1));

console.log('\n5. a picture that does not come');
const pictures = new Map();
loader.textureLoader = { load: (url, _arrived, _progress, failed) => pictures.set(url, failed) };
for (const id of ['g', 'i']) loader.loadTexture({ id }, loader.kidPlanets.get(id), id);
stream.planet({ data: JSON.stringify({ has_planet: false, id: 'g', removed: true }) });
pictures.get('g')();
check('nobody misses the picture of a planet that has left', missingPictures === 0);
const waiting = [];
globalThis.setTimeout = (callback, ms) => waiting.push({ callback, ms });
const look = async () => {
  intervals.values().next().value.callback();
  await settled();
};
sky = [launched, planet('j', 'Noa', 'Noa', 7)];
await look();
const [named, welcomed] = [shown.length, celebrations];
pictures.get('i')();
check('the wall says that a planet is still on its way', missingPictures === 1);
const said = shown.slice(named).join();
check('under the name of a planet that is there', said === 'Noa,on its way', said);
check('it will ask again in ten seconds', waiting.length === 1 && waiting[0].ms === RETRY_PICTURE_MS);
check('which is ten seconds', RETRY_PICTURE_MS === 10_000);
await look();
check('and not before, however often it looks', !loader.kidPlanets.has('i'));
loader.loadTexture({ id: 'j' }, loader.kidPlanets.get('j'), 'j');
pictures.get('j')();
check('two missing pictures wait for the same moment', waiting.length === 1);
waiting.shift().callback();
await settled();
check('then both are asked for again', loader.kidPlanets.has('i') && loader.kidPlanets.has('j'));
check('their return is not news', celebrations === welcomed, `${celebrations}`);
const arrived = {};
loader.textureLoader = { load: (url, done, _progress, failed) => (arrived[url] = { done, failed }) };
for (const id of ['i', 'j']) loader.loadTexture({ id }, loader.kidPlanets.get(id), id);
arrived.j.failed();
check('a picture that is broken for good waits ten seconds again', waiting.length === 1 && !loader.kidPlanets.has('j'));
loader.kidPlanets.get('i').applyTexture = () => {};
arrived.i.done({});
check('a planet that came after all gets its name back', shown.at(-1) === 'Lou', shown.at(-1));

const answer = globalThis.fetch;
globalThis.fetch = (url) => (String(url).endsWith('.drawing.json') ? Promise.resolve({ ok: false }) : answer(url));
waiting.shift().callback();
await settled();
await settled();
check('a drawing that does not come is asked for again too', waiting.length === 1 && !loader.kidPlanets.has('j'));
globalThis.fetch = answer;

const full = Array.from({ length: 20 }, (_, index) => planet(`p${index}`, `Planet ${index}`));
sky = full.toReversed();
waiting.shift().callback();
await settled();
loader.loadTexture({ id: 'p0' }, loader.kidPlanets.get('p0'), 'p0');
arrived.p0.failed();
waiting.shift().callback();
await settled();
check('a full wall gets its oldest planet back', loader.kidPlanets.size === 20 && loader.kidPlanets.has('p0'));
stream.planet({ data: JSON.stringify({ ...planet('p20', 'Planet 20'), has_planet: true }) });
check('and it is still the first to leave', !loader.kidPlanets.has('p0') && loader.kidPlanets.has('p1'));

console.log('\n6. without a stream it goes back to asking all the time');
stream.error();
check('only the quick question is left', running().length === 1 && running()[0] < 10000, running().join());

console.log('\n7. the screen stays on');
{
  const page = new EventTarget();
  page.visibilityState = 'visible';
  const locks = [];
  const browser = {
    wakeLock: {
      request: async (kind) => {
        const lock = Object.assign(new EventTarget(), { kind });
        locks.push(lock);
        return lock;
      },
    },
  };
  const wakeLock = new ScreenWakeLock({ navigator: browser, document: page });
  wakeLock.start();
  await settled();
  check('the wall asks for the screen', locks.length === 1 && locks[0].kind === 'screen');
  page.dispatchEvent(new Event('visibilitychange'));
  await settled();
  check('it does not ask twice', locks.length === 1);
  locks[0].dispatchEvent(new Event('release'));
  page.visibilityState = 'hidden';
  page.dispatchEvent(new Event('visibilitychange'));
  await settled();
  check('a hidden wall lets the screen rest', locks.length === 1);
  page.visibilityState = 'visible';
  page.dispatchEvent(new Event('visibilitychange'));
  await settled();
  check('it asks again when it comes back', locks.length === 2);

  let refused = 0;
  const empty = { wakeLock: { request: async () => (refused += 1, Promise.reject(new Error('battery'))) } };
  new ScreenWakeLock({ navigator: empty, document: page }).start();
  new ScreenWakeLock({ navigator: {}, document: page }).start();
  await settled();
  check('a browser that says no does not stop the wall', refused === 1);
}

if (failures) {
  console.log(`\n${failures} check(s) on the unattended wall failed`);
  process.exit(1);
}
console.log('\nUnattended wall checks passed');
process.exit(0);
