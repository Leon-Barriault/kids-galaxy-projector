/**
 * For the trial only: open the wall with `?rate` to see how steady it is on the
 * computer that will run it. Counts the last ten seconds of pictures.
 */
export function startPictureRate(renderer) {
  if (!new URLSearchParams(window.location.search).has('rate')) return;
  const box = document.createElement('output');
  box.style.cssText =
    'position:fixed;right:16px;top:16px;z-index:50;padding:10px 16px;border-radius:12px;background:rgba(0,0,0,.72);color:#fff;font:600 18px/1.4 Nunito,sans-serif;font-variant-numeric:tabular-nums';
  document.body.append(box);
  let last = performance.now();
  let times = [];
  const count = (now) => {
    times.push([now, now - last]);
    last = now;
    requestAnimationFrame(count);
  };
  requestAnimationFrame(count);
  setInterval(() => {
    const now = performance.now();
    times = times.filter(([at]) => now - at < 10_000);
    const gaps = times.map(([, gap]) => gap).sort((a, b) => a - b);
    if (gaps.length < 2) return;
    const slowest = gaps[Math.min(gaps.length - 1, Math.floor(gaps.length * 0.95))];
    const mean = gaps.reduce((sum, gap) => sum + gap, 0) / gaps.length;
    const { width, height } = renderer.domElement;
    box.textContent = `${Math.round(1000 / mean)} pictures a second, 95 of 100 within ${slowest.toFixed(1)} ms, ${width} × ${height}`;
  }, 1000);
}
