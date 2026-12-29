/**
 * How long the little moon is on the wall.
 *
 * It greets and leaves again: it rises, stays for half a minute and sinks below the edge,
 * so the sky belongs to the planets for the rest of the day. All times are in seconds.
 */
const RISE = 2.6;
const STAY = 27;
const SINK = 4;

const smooth = (share) => share * share * (3 - 2 * share);
/** From a height back to the share of the way that leads to it. */
const wayTo = (height) => 0.5 - Math.sin(Math.asin(1 - 2 * height) / 3);

export class Greeting {
  /** @param {() => boolean} still whoever asks for less motion sees it stand there and go */
  constructor(still = () => false) {
    this.still = still;
    this.age = Infinity;
  }

  /** @param {{ atOnce?: boolean }} [how] at once: it is there on the first picture */
  begin({ atOnce = false } = {}) {
    // Called again while it is there, it goes on from the height it has.
    this.age = atOnce ? RISE : RISE * wayTo(this.lift);
  }

  advance(seconds) {
    this.age += seconds;
  }

  get isOver() {
    return this.age >= RISE + STAY + SINK;
  }

  /** 0 is below the edge of the wall, 1 is in its place. */
  get lift() {
    if (this.isOver) return 0;
    if (this.still()) return 1;
    if (this.age < RISE) return smooth(this.age / RISE);
    return 1 - smooth(Math.max(0, (this.age - RISE - STAY) / SINK));
  }
}
