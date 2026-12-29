// The preview page lists whole voices: each is played by what it is said for, and one of them is taken. See test_page.py
import { drive } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, until, shot, go }) => {
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until("document.querySelectorAll('#sounds li').length === 2");
  const press = (row, word) => run(`const all = [...document.querySelectorAll('#sounds li')][${row}].querySelectorAll('button'); [...all].find((one) => one.textContent === ${JSON.stringify(word)}).click()`);
  // Every file that is played is remembered: whether a computer has a loudspeaker is all the same then
  await run("globalThis.heard = []; const old = Audio.prototype.play; HTMLMediaElement.prototype.play = function play() { heard.push(new URL(this.src).pathname.split('/').pop()); return old.call(this); }");
  const out = { rows: await run("return [...document.querySelectorAll('#sounds li')].map((row) => [row.querySelector('strong').textContent, [...row.querySelectorAll('.says button')].map((one) => one.textContent)])") };
  for (const word of ['Attack', 'Attack', 'Attack', 'Hello']) await press(0, word);
  out.heard = await run('return heard');
  await shot('voices');
  await press(1, 'Take it');
  await until("document.getElementById('notice').textContent.includes('Taken')");
  return out;
});
