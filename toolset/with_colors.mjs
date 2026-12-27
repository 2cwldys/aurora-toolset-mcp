// Somebody puts colors into the name and the description of a chest and into the journal, in a real browser without a window. It tells what they saw, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, worked, press, begin } = atHand({ call, run, shot }, 'with_colors');
  const click = async (what) => {
    const [x, y] = await run(`const one = document.querySelector(${JSON.stringify(what)}); one.scrollIntoView({ block: 'nearest' }); const at = one.getBoundingClientRect(); return [at.left + at.width / 2, at.top + at.height / 2]`);
    for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: 1 });
  };
  const box = (label) => `.fields [data-label="${label}"]`;
  const row = (label) => `.field:has([data-label="${label}"])`;
  /** What stands in a box, what is marked there, and the text below it with its colors */
  const looks = (label) => run(`const [one, seen] = [document.querySelector(${JSON.stringify(box(label))}), document.querySelector(${JSON.stringify(`${row(label)} .seen`)})];
    return { box: one.value, marked: one.value.slice(one.selectionStart, one.selectionEnd), there: document.activeElement === one, seen: seen.hidden ? null : [...seen.childNodes].filter((part) => part.textContent).map((part) => [part.textContent, part.style?.color ?? '']) }`);
  const steps = () => run("return $('undo').disabled ? '' : $('undo').title");
  const now = (key, label) => run(`const { read } = await import('./page/small.js'); return (await read('settings', '${key}')).tabs.flatMap(({ fields }) => fields).find((one) => one.label === '${label}').now`);
  const tab = async (name) => {
    await until(`[...document.querySelectorAll('.tabs button')].some((one) => one.innerText === '${name}')`);
    await run(`[...document.querySelectorAll('.tabs button')].find((one) => one.innerText === '${name}').click()`);
    await until("document.querySelector('.fields .colors button')");
  };
  const out = {};
  const texts = JSON.parse(process.argv[6]);

  await begin(url);
  const chest = 'thing:hall/placeable/0';
  await run("document.querySelector('[data-key=\"in:hall/placeable\"]').click()");
  await run(`document.querySelector('#tree [data-key="${chest}"]').click()`);
  await until(`document.querySelector('${row('Name')} .colors button')`);
  out.plain = await looks('Name');
  out.shown = await run(`const [{ shown }, { read }] = [await import('./page/paint.js'), await import('./page/small.js')];
    const known = Object.fromEntries((await read('choices', 'text colors')).rows); return ${JSON.stringify(texts)}.map((text) => shown(text, known))`);
  out.buttons = await run(`const all = [...document.querySelectorAll('${row('Name')} .colors > *')]; const lines = new Set(all.map((one) => { const at = one.getBoundingClientRect(); return Math.round(at.top + at.height / 2); }));
    return { names: all.map((one) => one.getAttribute('aria-label')), lines: lines.size, tag: Boolean(document.querySelector('${row('Tag')} .colors')) }`);
  await run(`const one = document.querySelector('${box('Name')}'); one.focus(); one.value = 'The iron chest'; one.setSelectionRange(4, 8)`);
  await click(`${row('Name')} .colors [data-color=blue]`);
  out.word = await looks('Name');
  await click(`${row('Name')} .colors [data-color=gold]`);
  out.again = await looks('Name');
  await shot('with_colors_name');
  await worked(() => press('Enter'));
  out.named = { undo: await steps(), tree: await run(`return document.querySelector('#tree [data-key="${chest}"] span:not(.fold)').innerText`), now: await now(chest, 'Name') };

  await tab('Description');
  await run(`const one = document.querySelector('${box('Description')}'); one.focus(); one.value = 'It hums. Do not open it!'; one.setSelectionRange(9, 24)`);
  await run(`const one = document.querySelector('${row('Description')} .colors select'); one.value = 'warning'; one.dispatchEvent(new Event('change'))`);
  out.warning = await looks('Description');
  await shot('with_colors_text');
  await worked(() => run('document.activeElement.blur()'));
  out.described = { undo: await steps(), now: await now(chest, 'Description') };

  await tab('Basic');
  await run(`const one = document.querySelector('${box('Name')}'); one.focus(); one.setSelectionRange(3, 3)`);
  await click(`${row('Name')} .colors .off`);
  out.off = await looks('Name');
  await worked(() => press('Enter'));
  out.bare = await now(chest, 'Name');

  await run("document.querySelector('#tree [data-key=\"quests\"]').click()");
  await run("document.querySelector('#tree [data-key=\"quest:RATS\"]').click()");
  await tab('Entries');
  await run("const one = document.querySelector('.entry textarea'); one.focus(); one.setSelectionRange(9, 13)");
  await click('.entry .colors [data-color=green]');
  await worked(() => run('document.activeElement.blur()'));
  out.entry = await now('quest:RATS', 'Entries');
  return out;
});
