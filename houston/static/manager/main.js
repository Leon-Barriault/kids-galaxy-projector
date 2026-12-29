/** The manager page of the room computer. This file only connects its parts. */
import { h } from './dom.js';
import { Words } from './messages.js';
import { OneScreenNotice } from './OneScreenNotice.js';
import { PinScreen } from './PinScreen.js';
import { Presence } from './Presence.js';
import { Refused, RoomServer } from './RoomServer.js';
import { SecondScreen } from './SecondScreen.js';
import { Tools } from './Tools.js';

const LOOK_EVERY_MS = 4_000;

const words = new Words();
const server = new RoomServer(words);
const page = document.getElementById('page');
const offline = h('p', { class: 'offline', role: 'status' });
/** @type {PinScreen | OneScreenNotice | Tools | null} */
let screen = null;
/** @type {any} The server's last word about the PIN and the lock. */
let status = null;
let galaxy = 'Kids Galaxy';
let looking = false;
/** Counts openings and locks, so an answer from before one of them is ignored. */
let turn = 0;
/** Someone pressed Lock, or walked away. Only the PIN opens the page again. */
let stayLocked = false;

const secondScreen = new SecondScreen(arrange);
const presence = new Presence(server, lock);

function languageButton() {
  const label = words.say('switchLanguage');
  return h(
    'button',
    { type: 'button', class: 'quiet language', 'aria-label': label, title: label, onclick: speakTheOther },
    'EN / FR',
  );
}

function speakTheOther() {
  words.toggle();
  translate();
  /** @type {HTMLElement | null} */ (document.querySelector('.language'))?.focus();
}

function translate() {
  document.documentElement.lang = words.language;
  document.title = words.say('title');
  if (offline.textContent) offline.textContent = words.say('noAnswer');
  screen?.translate();
}

/** Show the one screen that fits: nothing private before the PIN, or on the wall. */
function arrange() {
  if (secondScreen.mayBeShared) {
    show(OneScreenNotice, () => {
      const onNoProjector = () => {
        secondScreen.useThisScreen();
        arrange();
      };
      return new OneScreenNotice({ words, languageButton, onNoProjector });
    });
  } else if (!status) {
    // The first look at the server decides.
  } else if (status.unlocked) {
    show(Tools, () => new Tools({ words, server, galaxy: () => galaxy, languageButton, onLock: lock }));
  } else {
    presence.stop();
    show(PinScreen, () => {
      const onWaitOver = () => void look();
      return new PinScreen({ words, server, status, languageButton, onOpened: opened, onWaitOver });
    }).update(status);
  }
}

function show(kind, build) {
  if (!(screen instanceof kind)) {
    screen?.close();
    screen = build();
    page.replaceChildren(offline, screen.element);
    if (kind === Tools) void look();
  }
  return screen;
}

function opened(next) {
  turn += 1;
  stayLocked = false;
  status = next;
  presence.start(status.locks_in_seconds);
  arrange();
}

function lock() {
  // The names go first. Telling the server can wait for the network.
  turn += 1;
  stayLocked = true;
  presence.stop();
  status = { ...status, unlocked: false };
  arrange();
  void server.lock().catch(() => {});
}

/** Ask the server what is new. Asking does not count as using the page. */
async function look() {
  presence.lockIfLate();
  if (looking) return;
  looking = true;
  const started = turn;
  try {
    let next = await server.status();
    // The server missed the lock, for example during a restart of the network.
    if (stayLocked && next.unlocked) next = await server.lock();
    offline.textContent = '';
    if (started !== turn) return;
    if (next.unlocked && !presence.open) presence.start(next.locks_in_seconds);
    words.applyRoomLanguage(next.language);
    status = next;
    translate();
    arrange();
    if (screen instanceof Tools) await screen.update();
  } catch (error) {
    // Refused means the page was locked in between. The next look shows the PIN.
    if (!(error instanceof Refused)) offline.textContent = words.say('noAnswer');
    if (!status) arrange();
  } finally {
    looking = false;
  }
}

translate();
server.galaxyName().then(
  (name) => {
    galaxy = name;
  },
  () => {},
);
void look();
setInterval(() => {
  if (!document.hidden) void look();
}, LOOK_EVERY_MS);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) void look();
});
// The Back button can bring back a page as it was left, names and all.
window.addEventListener('pagehide', () => {
  screen?.close();
  page.replaceChildren();
});
window.addEventListener('pageshow', (event) => {
  if (event.persisted) window.location.reload();
});
