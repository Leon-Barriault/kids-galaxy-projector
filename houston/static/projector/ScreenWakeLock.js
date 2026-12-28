/**
 * Keep the screen on while the wall is showing.
 *
 * Nobody touches the galaxy computer for hours, so Windows and Linux both think
 * it is idle and turn the picture off. The browser hands the lock back when the
 * page is hidden, so it is asked for again when the page returns.
 */
export class ScreenWakeLock {
  constructor({ navigator: browser = globalThis.navigator, document: page = globalThis.document } = {}) {
    this.browser = browser;
    this.page = page;
    this.lock = null;
    this.asking = false;
  }

  start() {
    this.page?.addEventListener('visibilitychange', () => this.ask());
    return this.ask();
  }

  async ask() {
    if (this.lock || this.asking || this.page?.visibilityState !== 'visible') return;
    if (!this.browser?.wakeLock?.request) return;
    this.asking = true;
    try {
      this.lock = await this.browser.wakeLock.request('screen');
      this.lock.addEventListener('release', () => {
        this.lock = null;
      });
    } catch (_error) {
      // Low battery, or a policy. The wall works without it.
    } finally {
      this.asking = false;
    }
  }
}
