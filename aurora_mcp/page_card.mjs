// The card with a question that lies over the page after a stop, in a real browser: it can be made small, then everything behind it is seen and can be clicked, and what is pressed arrives. See test_page.py
import { drive, sleep } from './phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, now, until, shot, type }) => {
  const size = (width, height) => call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  /** What a click in the middle of it would hit */
  const hits = (id) => run(`const box = $('${id}').getBoundingClientRect(); const at = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2); return Boolean(at && at.closest('#${id}'))`);
  const seen = async () => ({ all: await hits('all'), look: await hits('lookfirst'), words: await run("return $('lookfirst').textContent"), height: await run("return Math.round($('ask').getBoundingClientRect().height)"),
    yes: await run("return getComputedStyle($('yes')).visibility") });
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await size(1280, 800);
  await call('Page.navigate', { url });
  await until("document.documentElement.dataset.ready && !$('ask').hidden");
  const early = await now('window.later.there');  // before anything makes it: a busy computer took longer than the 300 ms for the next line alone
  await run('setTimeout(() => { window.later = { there: true }; }, 300)');
  await until('window.later.there');
  const out = { early, writes: await run('return document.activeElement.name') };
  await type('smaller');
  out.large = await seen();
  await shot('card');
  await run("$('lookfirst').click()");
  out.small = await seen();
  await shot('card_small');
  await size(390, 760);
  await sleep(100);
  out.narrow = await seen();
  await shot('card_narrow');
  await size(1280, 800);
  await run("$('all').click()");
  await until("!$('hand').hidden");
  await run("$('lookfirst').click()");
  out.again = { ...await seen(), kept: await run("return $('ask').elements.words.value") };
  await run("document.querySelector('.answers button').click()");
  out.gone = { card: await run("return $('ask').hidden"), body: await run('return document.body.className') };
  return out;
});
