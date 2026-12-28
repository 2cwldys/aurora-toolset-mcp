// Somebody makes a window for the game: a question with two answers. They change a button, put a field in, try it as a player does, and let a chest open it. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, opens, worked, begin, press } = atHand({ call, run, shot }, 'with_windows');
  const out = {}, chest = 'thing:hall/placeable/0';
  const shown = async (key) => { await until(`document.documentElement.dataset.shown === '${key}'`); await calm(); };
  const field = (label) => `document.querySelector('#right [data-label="${label}"]')`;
  const set = (label, value) => worked(() => run(`const at = ${field(label)}; if (at.type === 'checkbox') at.checked = ${JSON.stringify(value)}; else at.value = at.tagName === 'SELECT' ? ${JSON.stringify(JSON.stringify(value))} : ${JSON.stringify(value)}; at.dispatchEvent(new Event('change', { bubbles: true }))`));
  const middle = async (what) => { const [x, y] = await run(`const { left, top, width, height } = (${what}).getBoundingClientRect(); return [left + width / 2, top + height / 2]`); for (const type of ['mousePressed', 'mouseReleased']) await call('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); };
  const bar = (words) => `[...document.querySelectorAll('#read .acts button')].find((one) => one.innerText === '${words}')`;
  const parts = () => run("return [...document.querySelectorAll('#read .ownwin li')].map((one) => [one.dataset.way, ...[...one.children].map((its) => its.innerText)].join(' '))");
  await begin(process.argv[5]);

  await run("document.querySelector('#tree [data-key=\"windows\"] .add').click()");
  await until("$('ask').open");
  await run("const its = $('ask').querySelector('form').elements; its.name.value = 'Mill'; its.title.value = 'The old mill'; its.kind.value = 'question'");
  await shot('with_windows_new');
  await worked(() => run("$('ask').querySelector('.first').click()"));
  await shown('window:mill.jui');
  out.listed = await run("return document.querySelector('#tree [data-key=\"window:mill.jui\"]')?.innerText ?? ''");
  out.begins = await parts();
  out.bar = await run("return document.querySelector('#read .nui header, #read .nui .bar, #read .nui > :first-child').innerText");
  out.letters = await run("return getComputedStyle(document.querySelector('#read .nui')).fontFamily");
  await shot('with_windows_begins');

  // a click on the button in the picture of it, and other words for it
  await middle("[...document.querySelectorAll('#read .nui [data-way]')].find((one) => one.dataset.way === '2.2')");
  await shown('part:mill.jui/2.2');
  await until(field('Words'));
  out.button = await run(`return [${field('Words')}.value, ${field('Closes')}.checked]`);
  await set('Words', 'Open the door');
  await shown('part:mill.jui/2.2');

  // a field in front of the row: chosen is the text, and the new one comes behind it
  await run("document.querySelector('#read .ownwin li[data-way=\"1\"]').click()");
  await shown('part:mill.jui/1');
  await worked(() => run(`${bar('Input')}.click()`));
  await shown('part:mill.jui/2');
  await run("document.activeElement?.blur()");
  await worked(() => call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowUp', modifiers: 2 }));
  await shown('part:mill.jui/1');
  out.moved = await parts();
  await worked(() => call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowDown', modifiers: 2 }));
  await shown('part:mill.jui/2');
  out.changed = await parts();
  await shot('with_windows_changed');

  // as a player: it is filled in, and a button closes it
  await run(`${bar('Try it')}.click()`);
  await until("document.querySelector('#read .ownwin.asplayer')");
  await middle("document.querySelector('#read .nui input')");
  await call('Input.insertText', { text: 'Ada' });
  await shot('with_windows_tried');
  await middle("[...document.querySelectorAll('#read .nui button')].find((one) => one.innerText.includes('Open the door'))");
  await until("$('notice').innerText");
  out.tried = await run("return $('notice').innerText");
  await press('Escape');
  await until("!document.querySelector('#read .ownwin.asplayer')");

  // the chest opens it
  if (!(await run(`return Boolean(document.querySelector('#tree [data-key="${chest}"]'))`))) await run("document.querySelector('#tree [data-key=\"in:hall/placeable\"]').click()");
  await opens(chest, 'Advanced');
  await until(field('Opens A Window'));
  await set('Opens A Window', 'mill');
  out.undo = await run("return $('undo').title");
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
