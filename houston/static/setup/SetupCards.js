import { h, icon } from '../manager/dom.js';
import { provinceList } from '../manager/Provinces.js';
import { kindButtons } from '../manager/TabletCode.js';

const COMMAND = 'bash scripts/enroll_tablet.sh --role manager';
const ZONES = {
  'America/St_Johns': 'zoneNewfoundland',
  'America/Halifax': 'zoneAtlantic',
  'America/Toronto': 'zoneEastern',
  'America/Winnipeg': 'zoneCentral',
  'America/Regina': 'zoneSaskatchewan',
  'America/Edmonton': 'zoneMountain',
  'America/Vancouver': 'zonePacific',
  'America/Whitehorse': 'zoneYukon',
};
const FIREWALL = {
  private_ready: 'setupFirewallReady',
  public_network: 'setupFirewallPublic',
  rule_missing: 'setupFirewallMissing',
  not_windows: 'setupFirewallLinux',
};

/**
 * What a card needs: the words, the answers as they are shown, and what the buttons do.
 *
 * @typedef {{
 *   words: import('../manager/messages.js').Words,
 *   status: any,
 *   nameField: HTMLInputElement,
 *   codeField: HTMLInputElement,
 *   hasCode: boolean,
 *   change: (name: string, value: unknown) => void,
 *   speak: (language: 'en' | 'fr') => void,
 *   link: (role: 'kid' | 'manager') => void,
 *   go: (step: string) => void,
 * }} Desk
 */

/** @type {Record<string, (desk: Desk) => (HTMLElement | false)[]>} */
export const CARDS = { language, network, manager, kids, ready };

/** @param {Desk} desk */
function language({ words, status, nameField, change, speak }) {
  const speaks = (code, label) =>
    h(
      'button',
      { type: 'button', 'aria-pressed': String(words.language === code), onclick: () => speak(code) },
      label,
    );
  return [
    h('div', { class: 'choice', role: 'group' }, speaks('en', 'English'), speaks('fr', 'Français')),
    ...labelled(words, 'setup-system-name', 'setupSystemName', 'setupSystemNameWhy', nameField),
    ...labelled(words, 'setup-timezone', 'setupTimezone', 'setupTimezoneWhy', zones(words, status, change)),
    ...labelled(words, 'setup-region', 'region', 'setupRegionWhy', provinces(words, status, change)),
    h(
      'label',
      { class: 'setup-check' },
      h('input', {
        id: 'setup-calm',
        type: 'checkbox',
        checked: Boolean(status.calm_sky),
        'aria-describedby': 'setup-calm-why',
        onchange: (event) => change('calm_sky', event.target.checked),
      }),
      words.say('setupCalmSky'),
    ),
    h('p', { class: 'hint', id: 'setup-calm-why' }, words.say('setupCalmSkyWhy')),
  ];
}

function zones(words, status, change) {
  const choices = (status.timezones ?? [status.timezone]).map((zone) =>
    h('option', { value: zone, selected: zone === status.timezone }, ZONES[zone] ? words.say(ZONES[zone]) : zone),
  );
  const provinceOf = status.region_of_timezone;
  const choose = (zone) => {
    // The province goes along with the time zone, unless another one was chosen by hand.
    if (status.region === provinceOf[status.timezone]) change('region', provinceOf[zone]);
    change('timezone', zone);
  };
  return h('select', { id: 'setup-timezone', onchange: (event) => choose(event.target.value) }, ...choices);
}

function provinces(words, status, change) {
  return provinceList(words, {
    id: 'setup-region',
    chosen: status.region,
    choose: (region) => change('region', region),
  });
}

/** @param {Desk} desk */
function network({ words, status, change }) {
  return [
    h('p', {}, words.say('setupNetworkWhy')),
    h('ul', { class: 'facts' }, ...networkFacts(words, status)),
    h('h3', {}, words.say('setupWhichWifi')),
    h(
      'div',
      { class: 'kinds' },
      wifi(words, status, change, 'room_mtls', 'setupRoomWifi', 'setupRoomWifiWhy'),
      wifi(words, status, change, 'home_wifi', 'setupHomeWifi', 'setupHomeWifiWhy'),
    ),
    h('p', { class: 'hint' }, words.say('setupBothSafe')),
  ];
}

function networkFacts(words, status) {
  const address = status.lan_ipv4
    ? fact(true, words.say('setupLanAddress', { address: status.lan_ipv4 }))
    : fact(false, words.say('setupLanMissing'));
  const announced = status.mdns_advertising
    ? fact(true, words.say('setupMdnsOn', { name: status.system_name }))
    : fact(false, words.say('setupMdnsOff', { address: status.tablet_url }));
  return [address, status.lan_ipv4 && announced, firewall(words, status), cards(words, status)];
}

function firewall(words, status) {
  const sentence = words.say(FIREWALL[status.firewall_status] ?? 'setupFirewallUnknown');
  if (status.firewall_status !== 'public_network') {
    return fact(status.firewall_status !== 'rule_missing', sentence);
  }
  return fact(
    false,
    sentence,
    ' ',
    h('a', { class: 'inline', href: 'ms-settings:network-status' }, words.say('setupOpenNetworkSettings')),
  );
}

function cards(words, status) {
  const state = status.certificate_status;
  if (state === 'not_needed') return fact(true, words.say('setupCertNotNeeded'));
  if (state === 'valid') {
    return fact(true, words.say('setupCertValid', { date: longDate(status.certificate_expires_at, words.language) }));
  }
  if (state === 'expired') return fact(false, words.say('setupCertExpired'));
  return fact(false, words.say(status.platform === 'windows' ? 'setupCertMissingWindows' : 'setupCertMissing'));
}

function wifi(words, status, change, mode, title, why) {
  return h(
    'button',
    {
      type: 'button',
      class: 'kind',
      'aria-pressed': String(status.network_mode === mode),
      onclick: () => change('network_mode', mode),
    },
    h('span', { class: 'words' }, h('strong', {}, words.say(title)), ' ', h('span', {}, words.say(why))),
  );
}

/** @param {Desk} desk */
function manager(desk) {
  const { words, status } = desk;
  return [
    h('p', {}, words.say('setupManagerWhy')),
    h('ul', { class: 'facts' }, managerFact(words, status)),
    !status.manager_linked && linkButton(desk, 'manager', 'setupLinkManager'),
    h('p', { class: 'hint' }, words.say('setupTypeAddress', { address: status.tablet_url })),
  ];
}

function managerFact(words, status) {
  if (!status.manager_linked) return fact(false, words.say('setupManagerNone'));
  return fact(true, words.say(status.manager_tablets_live ? 'setupManagerLive' : 'setupManagerLinked'));
}

/** @param {Desk} desk */
function kids(desk) {
  const { words, status } = desk;
  const live = status.kid_tablets_live;
  const count = live ? words.say(live === 1 ? 'setupOneKidLive' : 'setupKidsLive', { count: live }) : words.say('setupKidsNone');
  return [
    h('p', {}, words.say('setupKidsWhy')),
    h('ul', { class: 'facts' }, fact(live > 0, count)),
    ...(status.manager_linked ? moreTablets(desk) : firstTablets(desk)),
    ...wall(words, status, 'later'),
  ];
}

/** @param {Desk} desk */
function firstTablets(desk) {
  return [linkButton(desk, 'kid', 'setupLinkKid'), h('p', { class: 'hint' }, desk.words.say('setupNeedManager'))];
}

/** Whoever installs the room may link tablets here until a manager tablet can do it. */
function linkButton({ words, link }, role, name) {
  return h('button', { type: 'button', class: 'main', onclick: () => link(role) }, words.say(name));
}

/**
 * With a manager tablet in the room, its adult decides who may join. This page then
 * needs the code that Windows or Ubuntu shows to an administrator.
 *
 * @param {Desk} desk
 */
function moreTablets(desk) {
  const { words, status } = desk;
  if (status.unlocked) return desk.hasCode ? [linkButton(desk, 'kid', 'setupLinkKid')] : askForCode(desk);
  const windows = status.platform === 'windows';
  return [
    h('p', {}, words.say('setupMoreTablets')),
    h('a', { class: 'later', href: '/manager' }, words.say('openManagerPage')),
    h('p', { class: 'hint' }, words.say(windows ? 'setupOrStartMenu' : 'setupOrCommand')),
    !windows && h('code', {}, COMMAND),
  ];
}

/** @param {Desk} desk */
function askForCode({ words, status, codeField, link }) {
  const ask = status.platform === 'windows' ? 'setupTypeCodeWindows' : 'setupTypeCode';
  return [
    h('label', { for: codeField.id }, words.say(ask)),
    codeField,
    kindButtons(words, ['kid', 'manager'], link),
  ];
}

/** @param {Desk} desk */
function ready(desk) {
  const { words, status, go } = desk;
  const inOrder = status.problems.length === 0;
  const lookAtNetwork = h(
    'button',
    { type: 'button', class: 'inline', onclick: () => go('network') },
    words.say('setupLookThere'),
  );
  // Somebody opened pairing for this computer and comes here with the code.
  const waiting = status.unlocked && status.manager_linked && !desk.hasCode;
  return [
    ...(waiting ? askForCode(desk) : []),
    h(
      'ul',
      { class: 'facts' },
      fact(true, words.say('setupHealthOk')),
      inOrder
        ? fact(true, words.say('setupNetworkOk', { name: status.system_name }))
        : fact(false, words.say('setupNetworkLook'), ' ', lookAtNetwork),
      cards(words, status),
      managerFact(words, status),
      fact(status.wall_connected, words.say(status.wall_connected ? 'wallConnected' : 'wallNotConnected')),
    ),
    ...wall(words, status, status.wall_connected ? 'later' : 'main'),
    h('a', { class: 'later', href: '/manager' }, words.say('openManagerPage')),
    status.platform === 'windows' && h('p', { class: 'hint' }, words.say('setupStartMenu')),
  ];
}

/** The wall opens beside this page: the adult still needs both. */
function wall(words, status, look) {
  return [
    h('a', { class: look, href: '/', target: '_blank', rel: 'noopener' }, words.say('setupOpenWall')),
    !status.wall_connected && h('p', { class: 'hint' }, words.say('setupOpenWallWhy')),
  ];
}

/** One thing that was checked. The sentence itself says what is wrong; the sign only helps to find it. */
function fact(inOrder, ...sentence) {
  return h('li', { class: inOrder ? 'in-order' : 'to-check' }, icon(inOrder ? 'check' : 'look'), h('span', {}, ...sentence));
}

function labelled(words, id, name, why, field) {
  field.setAttribute('aria-describedby', `${id}-why`);
  return [
    h('label', { for: id }, words.say(name)),
    field,
    h('p', { class: 'hint', id: `${id}-why` }, words.say(why)),
  ];
}

/** @param {string} day such as 2029-04-02 */
function longDate(day, language) {
  if (!day) return '';
  const look = new Intl.DateTimeFormat(language === 'fr' ? 'fr-CA' : 'en-CA', { dateStyle: 'long', timeZone: 'UTC' });
  return look.format(new Date(`${day}T12:00:00Z`));
}
