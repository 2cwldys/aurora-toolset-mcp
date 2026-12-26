// The small card that asks once whether the user wants what a library can do besides, the switch for it, and several pictures of which they take one, in a real browser. See test_page.py
import { drive } from './phone_browser.mjs';

const [url, what] = process.argv.slice(5);

drive(async ({ call, run, until, shot }) => {
  const size = (width, height) => call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  /** What a click in the middle of it would hit */
  const hits = (id) => run(`const box = $('${id}').getBoundingClientRect(); const at = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2); return Boolean(at && at.closest('#${id}'))`);
  const fits = () => run('return document.documentElement.scrollWidth <= innerWidth');
  const toggle = () => run("const one = document.querySelector('#switches button'); return [one.getAttribute('aria-checked'), one.textContent]");
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await size(1280, 800);
  await call('Page.navigate', { url });
  await until("document.documentElement.dataset.ready && document.querySelector('#switches button')");
  const out = {};
  if (what === 'offer') {
    /** Nothing of the card lies over the middle of the picture, and what is below it can still be pressed */
    const beside = async () => ({ all: await hits('all'), yes: await hits('yes'), middle: await run("return !document.elementFromPoint(innerWidth / 2, innerHeight / 2).closest('#ask')"), fits: await fits() });
    await until("!$('ask').hidden");
    out.lines = await run("return [...document.querySelectorAll('#about section:not([hidden])')].map((one) => getComputedStyle(one).borderTopWidth)[0]");
    Object.assign(out, { large: await beside(), before: await toggle(), answers: await run("return [...document.querySelectorAll('.answers button')].map((one) => one.textContent)") });
    await shot('offer');
    await size(390, 760);
    out.narrow = await beside();
    await shot('offer_narrow');
    await size(1280, 800);
    await run("[...document.querySelectorAll('.answers button')].at(-1).click()"); // Don't ask again
    await until("$('ask').hidden");
    out.refused = [...await toggle(), await run("return $('notice').textContent")];
    await run("document.querySelector('#switches button').click()"); // and later they want it after all
    await until("document.querySelector('#switches button').getAttribute('aria-checked') === 'true'");
    await until('true');
    await call('Page.reload', {});
    await until("document.documentElement.dataset.ready && document.querySelector('#switches button')?.getAttribute('aria-checked') === 'true'"); // a page that is opened later knows it, too
    out.later = [...await toggle(), await run("return $('ask').hidden")];
  } else {
    await until("document.querySelectorAll('#read .take').length === 4 && [...document.querySelectorAll('#read img')].every((one) => one.complete && one.naturalWidth)");
    await shot('choice');
    out.wide = await run("const [first, , third] = [...document.querySelectorAll('#read .part')].map((one) => one.getBoundingClientRect()); return third.top === first.top && third.right > $('read').getBoundingClientRect().right - 40");
    await run("document.querySelector('#read img').click()");
    out.large = await run("return $('large').open");
    await shot('choice_large');
    await run("$('large').click()");
    await run("[...document.querySelectorAll('#read .take')][1].click()");
    out.taken = await run("return [...document.querySelectorAll('#read .take')].map((one) => one.getAttribute('aria-pressed'))");
    await size(390, 760);
    out.fits = await fits();
    await shot('choice_narrow');
  }
  return out;
});
