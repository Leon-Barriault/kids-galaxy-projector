import { holidaySceneFor } from './HolidayRegistry.js';
import { arrivalEffectForTheme, normalizeTheme } from './ThemeRegistry.js';
import { formatProjectorMessage, projectorCopy } from './messages.js';
import { fitPlanetName } from './WallPresentation.js';

const FIREWORK_THEMES = new Set(['canada-day', 'fete-nationale', 'new-year']);

/** A clover, drawn from its middle: three leaves, and a notch in each. */
const CLOVER_OUTLINE = `polygon(${Array.from({ length: 54 }, (_, step) => {
  const angle = (step / 54) * Math.PI * 2;
  const leaf = Math.abs(Math.cos(angle * 1.5));
  const reach = 8 + 42 * leaf ** 0.55 - 110 * Math.max(0, leaf - 0.93);
  return `${(50 + Math.sin(angle) * reach).toFixed(1)}% ${(50 - Math.cos(angle) * reach).toFixed(1)}%`;
}).join(', ')})`;

/** Owns the projector's DOM feedback for arrivals, localization and empty state. */
export class CelebrationEffect {
  constructor({ captionEl, kickerEl, planetNameEl, statusEl, celebrationEl, sparklesEl, badgeLabelEl }) {
    this.captionEl = captionEl;
    this.kickerEl = kickerEl;
    this.planetNameEl = planetNameEl;
    this.statusEl = statusEl;
    this.celebrationEl = celebrationEl;
    this.sparklesEl = sparklesEl;
    this.badgeLabelEl = badgeLabelEl;
    this.timer = null;
    this.language = 'en';
    this.theme = 'default';
    /** The newest planet, or null while the wall waits for one. */
    this.lastName = null;
    /** How long it is named after its arrival, in seconds. 0 is for as long as it is the newest. */
    this.nameSeconds = 0;
    this.namedAt = 0;
    this.nameTimer = null;
    /** The planet the camera visits, if it does. */
    this.visit = null;
    /** The planet that was welcomed last. */
    this.announced = null;
    this.textureFailed = false;
    this.recovering = false;
    this.setLanguage(this.language);
    // A name is measured to fit, so measure it again in the real letters and
    // when the wall changes size.
    document.fonts?.ready.then(() => fitPlanetName(this.planetNameEl));
    window.addEventListener('resize', () => fitPlanetName(this.planetNameEl));
  }

  copy() {
    return projectorCopy(this.language);
  }

  joinedSky(name) {
    return formatProjectorMessage(this.language, 'joinedSky', { name });
  }

  arrivalEffect() {
    return arrivalEffectForTheme(this.theme);
  }

  setTheme(theme) {
    this.theme = normalizeTheme(theme);
    if (this.arrivalEffect().celebrate) return;
    this.clearCelebration();
  }

  clearTimer() {
    if (this.timer === null) return;
    clearTimeout(this.timer);
    this.timer = null;
  }

  clearCelebration() {
    this.clearTimer();
    this.celebrationEl?.classList.remove('show');
    this.sparklesEl?.replaceChildren();
    this.planetNameEl?.classList.remove('celebrate');
  }

  setLanguage(language) {
    this.language = language === 'fr' ? 'fr' : 'en';
    document.documentElement.lang = this.language === 'fr' ? 'fr-CA' : 'en';
    const copy = this.copy();
    if (copy.title) document.title = copy.title;
    if (this.badgeLabelEl) this.badgeLabelEl.textContent = copy.badge;
    this.writeCaption();

    if (this.celebrationEl?.classList.contains('show')) {
      const msg = this.celebrationEl.querySelector('.msg');
      if (msg) msg.textContent = this.joinedSky(this.announced);
    }
  }

  /** @param {number} seconds the choice of the manager */
  setNameSeconds(seconds) {
    const wanted = seconds > 0 ? seconds : 0;
    if (wanted === this.nameSeconds) return;
    this.nameSeconds = wanted;
    this.writeCaption();
  }

  /** The newest planet is news from now on. */
  tellNews() {
    this.namedAt = performance.now();
    this.writeCaption();
  }

  /**
   * How long the newest planet will still be named, in milliseconds. What people need
   * to know, such as how to send the first planet, stays.
   */
  get nameTimeLeft() {
    const mustStay = this.lastName === null || this.recovering || this.textureFailed;
    if (mustStay || !this.nameSeconds) return Infinity;
    return Math.max(0, this.namedAt + this.nameSeconds * 1000 - performance.now());
  }

  /**
   * The planet that is visited, the newest one, or that the wall waits for one, and
   * one sentence. A visit without a name and old news leave the words out.
   */
  writeCaption() {
    clearTimeout(this.nameTimer);
    const timeLeft = this.visit ? Infinity : this.nameTimeLeft;
    const withoutWords = this.visit?.name === '' || timeLeft === 0;
    this.captionEl?.classList.toggle('without-caption', withoutWords);
    if (withoutWords) return;
    if (timeLeft < Infinity) this.nameTimer = setTimeout(() => this.writeCaption(), timeLeft + 1);
    const copy = this.copy();
    const name = this.visit?.name ?? this.lastName;
    if (this.kickerEl) {
      this.kickerEl.textContent = this.visit ? copy.visiting : name === null ? '' : copy.newest;
    }
    if (this.planetNameEl) {
      this.planetNameEl.textContent = name ?? copy.waiting;
      fitPlanetName(this.planetNameEl);
    }
    if (this.statusEl) this.statusEl.textContent = this.sentence(copy);
  }

  sentence(copy) {
    if (this.recovering) return copy.recovering;
    if (this.textureFailed) return copy.textureFailed;
    return this.lastName === null ? copy.drawHint : copy.orbitHint;
  }

  displayName(payload) {
    return payload.name || payload.display_name || this.copy().newPlanet;
  }

  setPlanetName(name, celebrate = false) {
    const isFirst = this.lastName === null;
    this.lastName = name;
    this.textureFailed = false;
    if (isFirst) this.tellNews();
    else this.writeCaption();
    if (!this.planetNameEl) return;
    this.planetNameEl.classList.add('visible');
    if (!celebrate) return;

    this.planetNameEl.classList.remove('celebrate');
    void this.planetNameEl.offsetWidth;
    this.planetNameEl.classList.add('celebrate');
  }

  resetWaiting() {
    this.lastName = null;
    this.textureFailed = false;
    this.writeCaption();
    this.planetNameEl?.classList.add('visible');
    this.planetNameEl?.classList.remove('celebrate');
  }

  textureLoadFailed() {
    this.textureFailed = true;
    this.writeCaption();
  }

  showRecovering() {
    this.recovering = true;
    this.writeCaption();
  }

  restoreStatus() {
    this.recovering = false;
    this.writeCaption();
  }

  sparkleShape(el, index) {
    const shape = this.arrivalEffect().shape || holidaySceneFor(this.theme).arrivalShape;
    el.dataset.shape = shape;
    if (shape === 'leaf' || this.theme === 'thanksgiving') {
      el.style.width = `${6 + Math.random() * 6}px`;
      el.style.height = `${11 + Math.random() * 8}px`;
      el.style.borderRadius = '70% 20% 70% 20%';
      el.style.transform = `rotate(${index * 37}deg)`;
      return;
    }
    if (shape === 'egg') {
      el.style.width = `${7 + Math.random() * 5}px`;
      el.style.height = `${11 + Math.random() * 7}px`;
      el.style.borderRadius = '50% 50% 46% 46%';
      return;
    }
    if (shape === 'heart') {
      el.style.width = `${9 + Math.random() * 6}px`;
      el.style.height = `${8 + Math.random() * 5}px`;
      el.style.borderRadius = '50% 50% 50% 50% / 60% 60% 40% 40%';
      el.style.transform = 'rotate(-45deg)';
      return;
    }
    if (shape === 'clover') {
      const size = 15 + Math.random() * 11;
      el.style.width = `${size}px`;
      el.style.height = `${size}px`;
      el.style.clipPath = CLOVER_OUTLINE;
      el.style.transform = `rotate(${index * 41}deg)`;
      return;
    }
    if (shape === 'star' || shape === 'fleur') {
      const size = 8 + Math.random() * 8;
      el.style.width = `${size}px`;
      el.style.height = `${size}px`;
      el.style.borderRadius = '2px';
      el.style.transform = `rotate(${index * 24}deg)`;
      return;
    }
    if (shape === 'snow' || this.theme === 'christmas') {
      const size = 5 + Math.random() * 8;
      el.style.width = `${size}px`;
      el.style.height = `${size}px`;
      el.style.borderRadius = '50%';
      return;
    }
    if (shape === 'diamond' || this.theme === 'halloween') {
      const size = 7 + Math.random() * 9;
      el.style.width = `${size}px`;
      el.style.height = `${size}px`;
      el.style.borderRadius = index % 3 === 0 ? '2px' : '50%';
      el.style.transform = index % 3 === 0 ? 'rotate(45deg)' : '';
      return;
    }
    const size = 8 + Math.random() * 10;
    el.style.width = `${size}px`;
    el.style.height = `${size}px`;
    el.style.borderRadius = '50%';
  }

  burstSparkles(count, colors, originX = 0.5, originY = 0.35) {
    if (!this.sparklesEl || !colors?.length) return;
    const cx = window.innerWidth * originX;
    const cy = window.innerHeight * originY;

    for (let i = 0; i < count; i += 1) {
      const el = document.createElement('div');
      el.className = 'sparkle';
      el.dataset.theme = this.theme;
      const color = colors[i % colors.length];
      el.style.background = color;
      el.style.color = color;
      el.style.left = `${cx}px`;
      el.style.top = `${cy}px`;
      const angle = (Math.PI * 2 * i) / count + Math.random() * 0.3;
      const dist = 80 + Math.random() * 180;
      el.style.setProperty('--dx', `${Math.cos(angle) * dist}px`);
      el.style.setProperty('--dy', `${Math.sin(angle) * dist - 40}px`);
      this.sparkleShape(el, i);
      this.sparklesEl.appendChild(el);
      setTimeout(() => el.remove(), 1900);
    }
  }

  /** Welcome a new planet seen from afar. */
  show(payload) {
    const name = this.displayName(payload);
    const effect = this.arrivalEffect();
    this.setPlanetName(name, effect.celebrate);
    this.tellNews();
    if (!effect.celebrate) return;

    this.burst(effect, FIREWORK_THEMES.has(this.theme) ? [[0.43, 0.34], [0.58, 0.3]] : [[0.5, 0.35]]);
    this.announce(name, { near: false });
    this.timer = setTimeout(() => {
      this.celebrationEl?.classList.remove('show');
      this.timer = null;
    }, 2800);
  }

  /** Welcome a new planet while the camera is near it: it fills the right half. */
  welcomeNear(payload) {
    const effect = this.arrivalEffect();
    if (!effect.celebrate) {
      this.finishVisit({ isNews: true });
      return;
    }
    this.burst(effect, [[0.6, 0.3], [0.8, 0.3]]);
    this.announce(this.displayName(payload), { near: true });
  }

  /**
   * The camera is on its way to a planet. A planet without a name, and a new one
   * that is not painted yet, have the wall to themselves.
   */
  startVisit(name) {
    this.clearCelebration();
    this.visit = { name: name || '' };
    this.writeCaption();
  }

  /**
   * The camera turns back. The newest planet is named again if its time is not over;
   * after its own visit, it starts now.
   */
  finishVisit({ isNews = false } = {}) {
    this.visit = null;
    this.celebrationEl?.classList.remove('show');
    if (isNews) this.tellNews();
    else this.writeCaption();
  }

  announce(name, { near }) {
    this.clearTimer();
    this.announced = name;
    const msg = this.celebrationEl?.querySelector('.msg');
    if (!msg) return;
    msg.textContent = this.joinedSky(name);
    this.celebrationEl.classList.toggle('near', near);
    this.celebrationEl.classList.add('show');
  }

  burst({ count, colors }, places) {
    const share = Math.ceil(count / places.length);
    places.forEach(([x, y]) => this.burstSparkles(share, colors, x, y));
  }
}
