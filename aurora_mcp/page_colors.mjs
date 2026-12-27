// Text in color on the page, in a real browser: a title, a card and a question, and what is no color stays text. See test_page.py
import { drive } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, until, shot }) => {
  const size = (width, height) => call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await size(1280, 800);
  await call('Page.navigate', { url });
  await until("document.documentElement.dataset.ready && !$('ask').hidden");
  const pieces = (where) => run(`return [...document.querySelectorAll('${where} .colored')].map((one) => [one.textContent, getComputedStyle(one).color])`);
  const out = { title: await run("return $('title').textContent"), tab: await run('return document.title'), titled: await pieces('#title'), asked: await run("return $('asktext').textContent"), asks: await pieces('#asktext') };
  await run("document.querySelector('.answers button').click()");
  await until("$('ask').hidden");
  out.read = await run("return [...document.querySelectorAll('.colored')].filter((one) => !one.closest('#title, #ask')).map((one) => one.textContent)");
  out.text = await run("return [...document.querySelectorAll('.colored')].filter((one) => !one.closest('#title, #ask')).length ? [...document.querySelectorAll('#read p')].map((one) => one.textContent) : []");
  // Names that are painted into a picture, by a pen that only writes down what it is told. Four things stand low in it, at one place
  out.painted = await run(`const [{ Album }, THREE] = await Promise.all([import(new URL('page/album.js', document.baseURI)), import('three')]);
    const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, -10, 10), rows = [], pen = { measureText: (text) => ({ width: text.length * 12 }), strokeText() {}, fillText: (text, x, y) => rows.push([text, pen.fillStyle, Math.round(y)]) };
    Album.prototype.names.call({ world: { camera }, scene: { tags: ['<#b880fe>Lampkeeper</>', 'The <#70a4fe>Missing</> Scale', 'Hawkflight', 'Hollowcrest'].map((name) => [0, 0, -0.9, name]) } }, pen, [1080, 864], 'still');
    return rows`);
  await shot('colors');
  return out;
});
