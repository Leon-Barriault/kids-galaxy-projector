import { clockTime, h } from './dom.js';

/** A QR code that works for a while, and the time it has left. */
export class TimedSquare {
  /**
   * @param {{ words: import('./messages.js').Words, name: string, left: string,
   *   minted: { qr_png_base64: string, ttl_seconds: number } }} parts
   *   `name` and `left` are words: what the code is for, and the sentence with the time.
   */
  constructor({ words, name, left, minted }) {
    this.words = words;
    this.name = name;
    this.left = left;
    this.picture = `data:image/png;base64,${minted.qr_png_base64}`;
    this.ends = Date.now() + minted.ttl_seconds * 1000;
    this.countdown = h('p', { class: 'countdown' });
  }

  get isOver() {
    return Date.now() >= this.ends;
  }

  draw() {
    this.tick();
    return h('img', { class: 'square', src: this.picture, alt: this.words.say(this.name) });
  }

  tick() {
    const sentence = this.words.say(this.left, { time: clockTime((this.ends - Date.now()) / 1000) });
    if (this.countdown.textContent !== sentence) this.countdown.textContent = sentence;
  }
}
