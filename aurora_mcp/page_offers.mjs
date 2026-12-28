// The small card that asks once whether the user wants what a library can do besides, the switch for it, and several pictures of which they take one, in a real browser. See test_page.py
import { drive } from './phone_browser.mjs';

const [url, what] = process.argv.slice(5);

drive(async ({ call, run, until, shot, go }) => {
  const size = (width, height) => call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  /** What a click in the middle of it would hit */
  const hits = (id) => run(`const box = $('${id}').getBoundingClientRect(); const at = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2); return Boolean(at && at.closest('#${id}'))`);
  const fits = () => run('return document.documentElement.scrollWidth <= innerWidth');
  const toggle = () => run("const one = document.querySelector('#switches button'); return [one.getAttribute('aria-checked'), one.textContent]");
  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await size(1280, 800);
  await go(url);
  await until(what === 'change' ? 'document.documentElement.dataset.ready' : "document.documentElement.dataset.ready && document.querySelector('#switches button')");
  const out = {};
  if (what === 'offer') {
    /** Nothing of the card lies over the middle of the picture, and what is below it can still be pressed */
    const beside = async () => ({ all: await hits('all'), yes: await hits('yes'), middle: await run("return !document.elementFromPoint(innerWidth / 2, innerHeight / 2).closest('#ask')"), fits: await fits() });
    await until("!$('ask').hidden");
    out.lines = await run("return [...document.querySelectorAll('#about section:not([hidden])')].map((one) => getComputedStyle(one).borderTopWidth)[0]");
    Object.assign(out, { large: await beside(), before: await toggle(), answers: await run("return [...document.querySelectorAll('.answers button')].map((one) => one.textContent)") });
    await shot('offer');
    await run("for (let n = 0; n < 3; n += 1) $('switches').append($('switches').firstChild.cloneNode(true)); dispatchEvent(new Event('resize'))"); // four of them, in a window as wide as the frame of our own toolset
    await size(984, 700);
    await until("$('about').style.getPropertyValue('--down')");
    out.under = await run("const [row, its] = [$('switches'), $('about')].map((one) => one.getBoundingClientRect()); return [row.right > its.left, row.bottom <= its.top]");
    await run("while ($('switches').childElementCount > 1) $('switches').lastChild.remove(); dispatchEvent(new Event('resize'))");
    out.room = await run("return $('about').style.getPropertyValue('--down')");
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
  } else if (what === 'change') {
    await until("document.querySelectorAll('#read .take').length === 7 && [...document.querySelectorAll('#read img')].every((one) => one.complete && one.naturalWidth)");
    /** What the page says at once is read in the same step as the click. No agent paints here, so each step begins as if it had answered the one before */
    const after = (does) => run(`$('read').classList.remove('painting'); ${does}; return { words: $('words').value, hint: $('words').placeholder, notice: $('notice').textContent, painting: $('read').classList.contains('painting'), focus: document.activeElement === $('words') }`);
    const change = (n) => `document.querySelector('#read [data-change="${n}"]').click()`;
    const enter = "$('say').requestSubmit()";
    out.buttons = await run("return [...document.querySelectorAll('#read .take')].map((one) => one.textContent)");
    out.whole = await run("const box = $('read').getBoundingClientRect(); return [...document.querySelectorAll('#read .take')].every((one) => one.getBoundingClientRect().bottom <= box.bottom)");
    out.hint = await run("return $('words').placeholder");
    await shot('change');
    out.enter = await after(`$('words').value = 'a bigger head'; ${enter}`);
    out.first = await after(change(2)); // written first, then pressed
    await until("getComputedStyle($('notice')).opacity === '1'");
    await shot('change_painting');
    out.asked = await after(change(3)); // pressed first ..
    out.then = await after(`$('words').value = 'the runes in red'; ${enter}`); // .. then written
    out.others = await after("$('words').value = 'with a curved blade'; [...document.querySelectorAll('#read .take')].at(-1).click()");
    out.taken = await after("document.querySelector('#read .take').click()");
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
  await until('!document.documentElement.dataset.saying'); // what was clicked last has gone out
  return out;
});
