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
  await shot('colors');
  return out;
});
