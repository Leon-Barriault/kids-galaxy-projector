// The time the link has left, and a kind word for an iPad that says it is a Mac.
const main = document.getElementById('open');
const show = (name) => {
  main.hidden = true;
  document.getElementById(name).hidden = false;
};

if (main) {
  const closing = document.getElementById('closing');
  const closesAt = Date.now() + Number(main.dataset.seconds) * 1000;
  const look = () => {
    const left = (closesAt - Date.now()) / 1000;
    if (left <= 0) return show('closed');
    const minutes = Math.ceil(left / 60);
    closing.textContent = left > 60 ? main.dataset.minutes.replace('{minutes}', String(minutes)) : main.dataset.lastMinute;
    return setTimeout(look, 1000);
  };
  if (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1) show('apple');
  else look();
}
