// Somebody finds all that they can do in one list, copies the hall with it, cuts out a chest and puts it into the other hall. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, mouse, begin } = atHand({ call, run, shot }, 'with_list');
  const out = {};
  const held = async (key, code) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key, modifiers: 2, windowsVirtualKeyCode: code }); };
  const listed = () => run("return [...document.querySelectorAll('#ask .pick button')].map((one) => [one.querySelector('b').innerText, one.querySelector('span').innerText])");
  const open = async () => { await held('k', 75); await until("$('ask').open && document.querySelector('#ask .pick')"); };
  const type = async (words) => { await run(`document.activeElement.value = ${JSON.stringify(words)}; document.activeElement.dispatchEvent(new Event('input'))`); await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', windowsVirtualKeyCode: 13 }); await call('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter' }); };
  const chests = () => run("return import('./page/small.js').then(({ read }) => read('module')).then(({ areas }) => areas.map(({ code, things }) => [code, things.filter(([kind]) => kind === 'placeable').length]))");
  const tags = () => run("return import('./page/small.js').then(({ read }) => read('module')).then(({ areas }) => areas.map(({ things }) => things.filter(([kind]) => kind === 'placeable').map((one) => JSON.stringify(one))))");
  const row = (key) => `document.querySelector('#tree [data-key="${key}"]')`;
  /** The first one of that kind in the hall is chosen. A click on a row that is open already would fold it */
  const reach = async (kind) => {
    for (const [key, next] of [['area:hall', `in:hall/${kind}`], [`in:hall/${kind}`, `thing:hall/${kind}/0`]]) if (!await run(`return Boolean(${row(next)})`)) { await run(`${row(key)}.click()`); await until(row(next)); await calm(); }
    await run(`${row(`thing:hall/${kind}/0`)}.click()`);
  };
  await begin(process.argv[5]);
  await open();
  out.first = await listed();
  await shot('with_list_1');
  await run("document.activeElement.value = 'chest nobody has'; document.activeElement.dispatchEvent(new Event('input'))");
  out.none = await listed();
  await run("document.activeElement.value = 'copy'; document.activeElement.dispatchEvent(new Event('input'))");
  out.copy = await listed();
  await type('copy'); // the hall is chosen, so another hall is made
  await until("$('ask').open && document.querySelector('#ask input[name=name]')");
  await run("document.querySelector('#ask input[name=name]').value = 'North Hall'");
  await worked(() => run("document.querySelector('#ask .answers .first').click()"));
  out.areas = await chests();
  const other = out.areas.map(([code]) => code).find((code) => code !== 'hall');

  await reach('placeable');
  await until("document.querySelector('#does').checkVisibility()");
  await calm();
  out.was = await tags();
  await open();
  out.chosen = await listed();
  await shot('with_list_2');
  await type('cut');
  await until("$('notice').innerText.includes('Ctrl+V moves')");
  out.said = await run("return $('notice').innerText");
  out.still = await chests(); // until it is put somewhere it stays
  await run(`document.querySelector('#tree [data-key="area:${other}"]').click()`);
  await until(`document.documentElement?.dataset.shown === 'area:${other}'`);
  await calm();
  await held('v', 86);
  await until("document.documentElement?.dataset.inhand === 'thing:many'");
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  const spot = [Math.round(left + wide * 0.45), Math.round(top + high * 0.55)];
  await mouse('mouseMoved', spot);
  await sleep(200);
  await shot('with_list_3');
  await worked(async () => { await mouse('mousePressed', spot); await mouse('mouseReleased', spot); });
  out.moved = [await chests(), await run("return $('undo').title"), await run("return document.documentElement.dataset.held ?? ''")];
  out.now = await tags();
  await held('v', 86); // it is there once: nothing is left to paste
  await sleep(200);
  out.twice = await run("return document.documentElement.dataset.held ?? ''");
  await worked(() => run("$('undo').click()"));
  out.back = await tags();
  await press('Escape');

  const doors = () => run("return import('./page/small.js').then(async ({ read }) => (await read('settings', 'thing:hall/door/0')).tabs.flatMap(({ fields }) => fields).find((one) => (one.name ?? one.label) === 'Facing').now)");
  await reach('door');
  await until("$('does').dataset.kind === 'door'");
  await calm();
  out.door = [await run("return [...$('does').children].filter((one) => one.checkVisibility()).map((one) => one.innerText)"), await doors()];
  await worked(() => run("document.querySelector('[data-does=around]').click()"));
  out.door.push(await doors());
  return out;
});
