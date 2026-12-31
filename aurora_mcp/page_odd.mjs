// What is wrong with a movement: it is marked in the list, told while it plays, and a click shows the moment. In a real browser, see test_page.py
import { drive } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, until, shot, go }) => {
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await go(url);
  await until("document.documentElement.dataset.ready && document.querySelector('#moves [data-move]')");
  const told = () => run("return document.getElementById('odd').hidden ? [] : [...document.querySelectorAll('#odd button')].map((one) => one.innerText)");
  const play = (name) => run(`document.querySelector('#moves [data-move="${name}"]').click()`);
  const out = { marked: await run("return [...document.querySelectorAll('#moves .odd')].map((one) => one.dataset.move)") };
  await play('open');
  out.good = await told();
  await play('default');
  out.told = await told();
  await run("document.querySelector('#odd button').click()");
  out.there = await run('return stage.models[0].now.action.time');
  out.pause = await run("return document.getElementById('pause').getAttribute('aria-label')");
  out.wide = await run("const its = document.querySelector('#odd button'); return its.scrollWidth - its.clientWidth");
  await shot('odd');
  return out;
});
