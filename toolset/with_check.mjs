// Two people stand on one spot: the check says so, a click mends it, and Undo takes that back. What would lose something asks first. And whoever is put into a wall stands beside it. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, worked, opens, press, begin } = atHand({ call, run, shot }, 'with_check');
  const spot = (key) => run(`const { read } = await import('./page/small.js'); return (await read('settings', '${key}')).tabs.flatMap(({ fields }) => fields).filter(({ label }) => ['X', 'Y'].includes(label)).map(({ now }) => now)`);
  const lines = () => run("return [...document.querySelectorAll('#faults section:first-child > *')].map((one) => [one.tagName, one.className, [...one.childNodes].map((part) => part.textContent.trim()).filter(Boolean).join(' | ')])");
  const looked = async (act) => { // each look has a number of its own
    const before = await run("return document.documentElement.dataset.checked ?? ''");
    await act();
    await until(`document.documentElement.dataset.checked > '${before}'`);
  };
  const mend = () => run("[...document.querySelectorAll('#faults .mend')].find((one) => one.textContent.includes('a step aside')).querySelector('button').click()");
  const out = {};

  const both = async () => [await spot('thing:hall/creature/0'), await spot('thing:hall/creature/1')];
  const goes = async (kind, n, x) => { // X in its window of settings
    await run(`document.querySelector('[data-key="in:hall/${kind}"]').click()`);
    await opens(`thing:hall/${kind}/${n}`, 'Location');
    await until("document.querySelector('.fields [data-label=X]')");
    await run("document.querySelector('.fields [data-label=X]').focus()");
    await run(`document.activeElement.value = '${x}'`);
    await worked(() => press('Enter'));
  };

  await begin(url);
  out.together = await both();
  await looked(() => run("$('check').click()"));
  out.found = await lines();
  await shot('with_check_found');
  const shown = () => run("return [...document.querySelectorAll('#faults section:first-child > :not(h3)')].filter((one) => !one.hidden).map((one) => one.className || one.tagName)");
  const only = (words) => run(`{ const at = $('only'); at.value = '${words}'; at.dispatchEvent(new Event('input')); }`);
  out.all = await shown();
  await only('SAME spot');
  out.only = await shown();
  await run("HTMLAnchorElement.prototype.click = function () { window.saved = [this.download, decodeURIComponent(this.href.split(',')[1])]; }"); // a browser without a window saves nothing
  await run("$('written').click()");
  out.text = await run('return window.saved');
  await shot('with_check_only');
  await only('nobody says this');
  out.none = await shown();
  await only('');
  out.again = await shown();
  await looked(() => run("$('closer').click()")); // only the area that is shown, and a close look at it
  out.closer = await run("return [$('closer').getAttribute('aria-pressed'), [...document.querySelectorAll('#faults section')].map((one) => one.querySelector('h3').firstChild.textContent), [...document.querySelectorAll('#faults .numbered')].map((one) => one.innerText).join(' '), [...document.querySelectorAll('#faults section:last-child button.hint, #faults section:last-child button.fault')].length]");
  await shot('with_check_closer');
  await looked(() => run("$('closer').click()"));
  await looked(() => worked(mend));
  out.mended = { spot: await both(), found: await lines(), undo: await run("return $('undo').title") };
  await worked(() => run("$('undo').click()"));
  out.undone = { spot: await both(), stale: await run("return $('stale').textContent") };

  await run(`const real = window.fetch; window.fetch = (what, ...more) => (String(what).endsWith('check/own') ? Promise.resolve(new Response(JSON.stringify({ who: 'own', title: 'This toolset', there: true, many: 1, all: 0,
    found: [{ n: 1, words: 'Old.dlg is cut off', key: '', hint: false, head: 'What stops it from opening', mend: 'it goes out of the module', safe: false }] }))) : real(what, ...more))`);
  await looked(() => run("$('again').click()"));
  await run("document.querySelector('#faults .mends').click()");
  await until("$('ask').open");
  out.asked = await run("return $('ask').innerText");
  await shot('with_check_asked');
  await run("[...$('ask').querySelectorAll('button')].find((one) => one.innerText === 'No').click()");
  out.no = { open: await run("return $('ask').open"), spot: await both() };

  await goes('creature', 0, 0.5);
  out.walled = { told: await run("return $('notice').textContent"), spot: await spot('thing:hall/creature/0'), box: await run("return document.querySelector('.fields [data-label=X]').value") };
  await shot('with_check_walled');
  return out;
});
