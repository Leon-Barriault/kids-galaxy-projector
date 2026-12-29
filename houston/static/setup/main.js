/** The setup page of the room computer. This file only connects its parts. */
import { h } from '../manager/dom.js';
import { Words } from '../manager/messages.js';
import { OneScreenNotice } from '../manager/OneScreenNotice.js';
import { RoomServer } from '../manager/RoomServer.js';
import { SecondScreen } from '../manager/SecondScreen.js';
import { SetupScreen } from './SetupScreen.js';

const LOOK_EVERY_MS = 2_000;

const words = new Words();
const server = new RoomServer(words);
const page = document.getElementById('page');
const offline = h('p', { class: 'offline', role: 'status' });

function languageButton() {
  const label = words.say('switchLanguage');
  return h(
    'button',
    { type: 'button', class: 'quiet language', 'aria-label': label, title: label, onclick: speakTheOther },
    'EN / FR',
  );
}

const setup = new SetupScreen({ words, server, languageButton, onLanguage: translate });
const notice = new OneScreenNotice({
  words,
  languageButton,
  onNoProjector: () => {
    secondScreen.useThisScreen();
    arrange();
  },
});
const secondScreen = new SecondScreen(arrange);

function speakTheOther() {
  words.toggle();
  translate();
  /** @type {HTMLElement | null} */ (document.querySelector('.language'))?.focus();
}

function translate() {
  document.documentElement.lang = words.language;
  document.title = words.say('setupWizardTitle');
  if (offline.textContent) offline.textContent = words.say('noAnswer');
  setup.translate();
  notice.translate();
}

/** A code on the wall could be scanned by anybody in the room. */
function arrange() {
  page.replaceChildren(offline, (secondScreen.mayBeShared ? notice : setup).element);
}

async function look() {
  try {
    const status = await server.setupWizard();
    const spoken = words.language;
    setup.update(status);
    offline.textContent = '';
    if (words.language !== spoken) translate();
  } catch {
    offline.textContent = words.say('noAnswer');
  }
}

async function start() {
  await look();
  translate();
  arrange();
}

void start();
setInterval(() => {
  if (!document.hidden) void look();
}, LOOK_EVERY_MS);
