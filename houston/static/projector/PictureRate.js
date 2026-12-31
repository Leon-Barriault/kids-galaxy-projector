/**
 * Keep the wall moving evenly on any computer.
 *
 * Twenty planets are on the wall all day, and a warm laptop draws them half as
 * fast as a cold one. When too many pictures come late, the wall is drawn with a
 * few pixels less, one step at a time. From the back of a room a slightly softer
 * planet cannot be seen; a planet that jerks can. The words are not drawn here
 * and stay sharp.
 *
 * Arithmetic only: the caller says when a picture was shown and how to change the
 * sharpness. check_picture_rate.mjs runs it against a model of a graphics card.
 */

/** Share of the full width and height that is drawn. */
export const SHARPNESS = Object.freeze([1, 0.85, 0.72, 0.6]);
const SOFTEST = SHARPNESS.length - 1;

/** At 60 pictures a second one takes 16.7 ms. Past this, at least one was missed. */
const LATE_MS = 25;
/** The wall was hidden or loading: this says nothing about the graphics card. */
const PAUSE_MS = 500;
const TOO_MANY_LATE = 0.05;
const WINDOW_MS = 5000;
/** How many bad windows in a row it takes. An arriving planet spoils one. */
const PATIENCE = 2;
/** What fewer pixels have to save to be worth it. */
const WORTH_IT = 0.93;
const FIRST_REST_MS = 10 * 60_000;
const LONGEST_REST_MS = 80 * 60_000;
/** Once more pixels turn out to be fine, the next step up comes soon. */
const NEXT_STEP_UP_MS = 60_000;

export class PictureRate {
  /** @param {{ setSharpness: (sharpness: number) => void }} options */
  constructor({ setSharpness }) {
    this.setSharpness = setSharpness;
    this.level = 0;
    this.last = null;
    this.bad = 0;
    /** While a change is being tried: where it began and how slow it was there. */
    this.trial = null;
    this.settling = false;
    this.rest = FIRST_REST_MS;
    this.softerFrom = 0;
    this.sharperFrom = 0;
    this.startWindow(0);
  }

  startWindow(now) {
    this.from = now;
    this.count = 0;
    this.late = 0;
    this.sum = 0;
  }

  /** Call once for every picture, before it is drawn. */
  tick(now) {
    const took = this.last === null ? PAUSE_MS : now - this.last;
    this.last = now;
    if (took >= PAUSE_MS) {
      this.startWindow(now);
      return;
    }
    this.count += 1;
    this.sum += took;
    if (took > LATE_MS) this.late += 1;
    if (now - this.from < WINDOW_MS) return;
    const [late, mean] = [this.late / this.count, this.sum / this.count];
    this.startWindow(now);
    // The first window after a change still holds the change itself.
    if (this.settling) this.settling = false;
    else this.judge(late > TOO_MANY_LATE, mean, now);
  }

  judge(slow, mean, now) {
    if (this.trial?.sharper) this.judgeSharper(slow, now);
    else if (this.trial) this.judgeSofter(slow, mean, now);
    else {
      this.bad = slow ? this.bad + 1 : 0;
      if (this.bad >= PATIENCE && this.level < SOFTEST && now >= this.softerFrom) {
        this.trial = { from: this.level, mean };
        this.goTo(this.level + 1);
      } else if (!slow && this.level > 0 && now >= this.sharperFrom) {
        this.trial = { sharper: true };
        this.goTo(this.level - 1);
      }
    }
  }

  /**
   * A picture is shown at the next beat of the screen, so a small saving can show
   * nothing at all. Keep going down until the pictures come in time, and only
   * then decide whether it was worth it.
   */
  judgeSofter(slow, mean, now) {
    if (slow && this.level < SOFTEST) {
      this.goTo(this.level + 1);
      return;
    }
    const { from, mean: before } = this.trial;
    this.trial = null;
    this.sharperFrom = now + this.rest;
    if (!slow || mean <= before * WORTH_IT) return;
    // The screen or another program is the slow one. Bring the pixels back.
    this.goTo(from);
    this.softerFrom = now + this.rest;
    this.rest = Math.min(LONGEST_REST_MS, this.rest * 2);
  }

  judgeSharper(slow, now) {
    this.trial = null;
    if (slow) {
      this.goTo(this.level + 1);
      this.rest = Math.min(LONGEST_REST_MS, this.rest * 2);
      this.sharperFrom = now + this.rest;
    } else {
      this.rest = FIRST_REST_MS;
      this.sharperFrom = now + NEXT_STEP_UP_MS;
    }
  }

  goTo(level) {
    this.level = level;
    this.bad = 0;
    this.settling = true;
    this.setSharpness(SHARPNESS[level]);
  }
}
